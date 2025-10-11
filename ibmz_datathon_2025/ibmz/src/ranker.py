from __future__ import annotations
import math
from typing import Optional, Dict
import numpy as np
import pandas as pd
from . import config
from .geo import add_distance_column
from .runway import summarize_runways, runway_compatibility
from .weather import metar_features_for_airports, weather_score_from_metar, best_weather_score


def prepare_candidates(airports_df: pd.DataFrame, runways_df: pd.DataFrame,
                       src_lat: float, src_lon: float,
                       max_range_km: float) -> pd.DataFrame:
    airports_df = add_distance_column(airports_df, src_lat, src_lon)
    # Pre-filter within 1.2x range to allow slight detours; hard cap candidates
    df = airports_df[airports_df["distance_km"] <= max_range_km * 1.2].copy()
    if len(df) > config.MAX_CANDIDATES:
        df = df.nsmallest(config.MAX_CANDIDATES, "distance_km")

    # Filter runways to only candidate airports (CRITICAL for speed)
    candidate_idents = df["ident"].unique().tolist()
    runways_filtered = runways_df[runways_df["airport_ident"].isin(candidate_idents)].copy()

    # If runways_filtered already looks summarized (has max_runway_m), skip summarization
    if {"max_runway_m","max_width_m","any_lighted"}.issubset(set(runways_filtered.columns)):
        rw = runways_filtered
    else:
        rw = summarize_runways(runways_filtered)
    df = df.merge(rw, left_on="ident", right_on="airport_ident", how="left")
    return df


def compute_scores(candidates_df: pd.DataFrame,
                   required_runway_m: float,
                   need_lights: bool,
                   max_crosswind_kts: float,
                   min_runway_width_m: float | None = None,
                   allowed_surfaces: set[str] | None = None,
                   include_weather: bool = True) -> pd.DataFrame:
    df = candidates_df.copy()

    # Distance score: 1 at 0 km, decays to 0 at max of current candidates
    maxd = df["distance_km"].max() if not df.empty else 1.0
    df["score_distance"] = 1.0 - (df["distance_km"] / max(maxd, 1e-6))
    df["score_distance"] = df["score_distance"].clip(0, 1)

    # Runway score
    df["score_runway"] = df.apply(lambda r: runway_compatibility(
        r,
        required_runway_m,
        min_width_m=min_runway_width_m,
        allowed_surfaces=allowed_surfaces,
        require_lighted=need_lights
    ), axis=1)

    # Weather score and wind components
    df["score_weather"] = 0.6  # default neutral-ish
    wx_map: Dict[str, any] = {}
    if include_weather and not df.empty:
        cols = [c for c in ["ident","latitude_deg","longitude_deg","distance_km"] if c in df.columns]
        wx_map = metar_features_for_airports(df[cols])
        def wx_score(ident: str) -> float:
            m = wx_map.get(str(ident).upper())
            if m is None:
                return 0.6
            # Use ML model if present via best_weather_score; falls back to rules
            if getattr(m, 'raw', None):
                return best_weather_score(m.raw, max_crosswind_kts)
            return weather_score_from_metar(m, max_crosswind_kts)
        df["score_weather"] = df["ident"].apply(wx_score)

    # Compute crosswind/headwind using runway headings if weather available
    def wind_components_for_row(r: pd.Series) -> tuple[float | None, float | None, float | None]:
        ident = str(r.get("ident",""))
        m = wx_map.get(ident.upper()) if wx_map else None
        headings = r.get("runway_headings")
        if m is None or headings is None or not isinstance(headings, (list, tuple)) or len(headings) == 0:
            return None, None, None
        try:
            wind_dir = m.wind_dir_deg
            wind_spd = m.gust_kts if (m.gust_kts is not None and m.gust_kts > 0) else m.wind_speed_kts
            if wind_dir is None or wind_spd is None:
                return None, None, None
            best_hdg = None
            best_x = None
            best_head = None
            for hdg in headings:
                d = abs((float(wind_dir) - float(hdg) + 180.0) % 360.0 - 180.0)  # smallest angle difference
                rad = math.radians(d)
                x = abs(float(wind_spd) * math.sin(rad))
                head = float(wind_spd) * math.cos(rad)
                if (best_x is None) or (x < best_x):
                    best_x = x
                    best_head = head
                    best_hdg = float(hdg)
            return best_hdg, best_x, best_head
        except Exception:
            return None, None, None

    comps = df.apply(wind_components_for_row, axis=1, result_type="expand")
    if isinstance(comps, pd.DataFrame) and comps.shape[1] == 3:
        comps.columns = ["best_rwy_hdg","crosswind_kts","headwind_kts"]
        df = pd.concat([df, comps], axis=1)

        # Adjust weather score if crosswind exceeds aircraft capability
        def adjust_weather(row: pd.Series) -> float:
            s = float(row.get("score_weather", 0.6))
            cx = row.get("crosswind_kts")
            if cx is None or np.isnan(cx):
                return s
            if cx <= max_crosswind_kts:
                return s
            pen = min(0.5, (float(cx) - max_crosswind_kts) / max(1.0, max_crosswind_kts))
            return float(np.clip(s * (1.0 - pen), 0.0, 1.0))
        df["score_weather"] = df.apply(adjust_weather, axis=1)

    # Final combined score
    df["final_score"] = (
        config.W_DISTANCE * df["score_distance"] +
        config.W_RUNWAY * df["score_runway"] +
        config.W_WEATHER * df["score_weather"]
    )

    # Safety % and status bucket
    df["safety_score_pct"] = (df["final_score"].clip(0,1) * 100.0)
    def status_label(s: float) -> str:
        if s >= 90:
            return "OPTIMAL"
        if s >= 80:
            return "SAFE"
        if s >= 70:
            return "CAUTION"
        return "MARGINAL"
    df["status"] = df["safety_score_pct"].apply(status_label)

    return df


def topk_airports(scored_df: pd.DataFrame, topk: int = config.TOPK_DEFAULT) -> pd.DataFrame:
    cols = [
        "ident","iata_code","name","latitude_deg","longitude_deg","distance_km","bearing_deg",
        "max_runway_m","max_width_m","any_lighted","surface_pref","best_rwy_hdg","crosswind_kts",
        "score_distance","score_runway","score_weather","final_score","safety_score_pct","status",
    ]
    existing = [c for c in cols if c in scored_df.columns]
    out = scored_df.sort_values("final_score", ascending=False).head(topk)[existing].copy()
    return out
