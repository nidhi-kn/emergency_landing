from __future__ import annotations
from typing import Any, Dict, List
import pandas as pd
from . import config
from .loaders import load_airports, load_runways, load_aircraft_specs
from .geo import add_distance_column
from .fuel import get_aircraft, fuel_limited_range_km, calculate_effective_range
from .ranker import prepare_candidates, compute_scores, topk_airports


def recommend(
    *,
    aircraft_type: str,
    fuel_left: float,
    lat: float,
    lon: float,
    altitude_ft: float = 0.0,
    fuel_unit: str = "kg",
    topk: int = config.TOPK_DEFAULT,
    require_lights: bool = False,
    country: str | None = None,
    bbox: str | None = None,
    weather: bool = True,
    weather_timeout: float | None = None,
    weather_max_stations: int | None = None,
    weather_concurrency: int | None = None,
) -> List[Dict[str, Any]]:
    """
    Single-call recommender suitable for UI / API.
    Returns a list of dict rows already sorted by priority.
    """
    # Load base data
    airports_df = load_airports()
    specs_df = load_aircraft_specs()

    # Infer or apply region filters for airports
    inferred_country = None
    if not country:
        tmp = add_distance_column(airports_df[["ident","iso_country","latitude_deg","longitude_deg"]].copy(), lat, lon)
        nearest_idx = tmp["distance_km"].idxmin()
        nearest_row = tmp.loc[nearest_idx]
        inferred_country = str(nearest_row.get("iso_country")) if pd.notna(nearest_row.get("iso_country")) else None
    country_code = (country or inferred_country)

    if country_code:
        airports_df = airports_df[airports_df["iso_country"].str.upper() == country_code.upper()].copy()

    if bbox:
        parts = [float(x) for x in bbox.split(",")]
        if len(parts) == 4:
            minLat, minLon, maxLat, maxLon = parts
            airports_df = airports_df[
                (airports_df["latitude_deg"] >= minLat) & (airports_df["latitude_deg"] <= maxLat) &
                (airports_df["longitude_deg"] >= minLon) & (airports_df["longitude_deg"] <= maxLon)
            ].copy()

    # Weather overrides
    if weather_timeout is not None:
        config.WEATHER_TIMEOUT = float(weather_timeout)
    if weather_max_stations is not None:
        config.WEATHER_MAX_STATIONS = int(weather_max_stations)
    if weather_concurrency is not None:
        config.WEATHER_CONCURRENCY = int(weather_concurrency)

    # Load runways with regional fast path
    runways_path = None
    summary_path = None
    if country_code:
        maybe_summary = config.DATA_DIR / f"runways_summary_{country_code.upper()}.csv"
        if maybe_summary.exists():
            summary_path = maybe_summary
        else:
            maybe = config.DATA_DIR / f"runways_{country_code.upper()}.csv"
            if maybe.exists():
                runways_path = maybe

    if summary_path is not None:
        runways_df = pd.read_csv(summary_path)
    elif runways_path is not None:
        runways_df = load_runways(path=runways_path)
    else:
        runways_df = load_runways()

    # Aircraft and range (glide-aware)
    ac = get_aircraft(aircraft_type, specs_df)
    # Use effective range that considers BOTH fuel and glide distance
    rng_km = calculate_effective_range(ac, fuel_left, altitude_ft, fuel_unit)

    # Candidates and scores
    cand = prepare_candidates(airports_df, runways_df, lat, lon, rng_km)
    if cand.empty:
        return []

    scored = compute_scores(
        cand,
        required_runway_m=ac.required_runway_m,
        need_lights=bool(require_lights) and ac.night_ops_ok,
        max_crosswind_kts=ac.max_crosswind_kts,
        min_runway_width_m=ac.min_runway_width_m,
        allowed_surfaces=ac.allowed_surfaces,
        include_weather=bool(weather),
    )

    top = topk_airports(scored, topk=topk)
    return [dict(row) for _, row in top.iterrows()]
