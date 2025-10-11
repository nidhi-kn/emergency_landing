from __future__ import annotations
import re
import json
from dataclasses import dataclass
import os
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import numpy as np
import pandas as pd
from . import config
from pathlib import Path

# Simple METAR parsing helpers
VIS_RE = re.compile(r"\b(\d{1,2})SM\b")  # visibility in statute miles
WIND_RE = re.compile(r"\b(\d{3}|VRB)(\d{2})(G(\d{2}))?KT\b")
CLOUD_RE = re.compile(r"\b(FEW|SCT|BKN|OVC)(\d{3})\b")  # heights in hundreds of feet
WX_PHENOMENA = ["TS", "+RA", "RA", "-RA", "+SN", "SN", "-SN", "FG", "BR", "DZ", "HZ"]


@dataclass
class MetarFeatures:
    category: str  # VFR/MVFR/IFR/LIFR/UNKNOWN
    visibility_sm: Optional[float]
    ceiling_ft: Optional[int]
    wind_dir_deg: Optional[int]
    wind_speed_kts: Optional[int]
    gust_kts: Optional[int]
    has_precip: bool
    has_thunder: bool
    raw: str


FLIGHT_CAT_SCORES = {
    "VFR": 1.0,
    "MVFR": 0.6,
    "IFR": 0.25,
    "LIFR": 0.1,
    "UNKNOWN": 0.4,
}

# Cached model
_WX_MODEL = None


def _extract_visibility_sm(raw: str) -> Optional[float]:
    m = VIS_RE.search(raw)
    if not m:
        return None
    try:
        return float(m.group(1))
    except:
        return None


def _extract_wind(raw: str) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    m = WIND_RE.search(raw)
    if not m:
        return None, None, None
    d, s, _, g = m.groups()
    try:
        dir_deg = None if d == "VRB" else int(d)
        spd = int(s)
        gust = int(g) if g else None
        return dir_deg, spd, gust
    except:
        return None, None, None


def _extract_ceiling_ft(raw: str) -> Optional[int]:
    # Ceiling: lowest BKN/OVC layer height in feet
    matches = CLOUD_RE.findall(raw)
    heights = [int(h)*100 for cov, h in matches if cov in ("BKN", "OVC")]
    if heights:
        return int(min(heights))
    return None


def _extract_wx_flags(raw: str) -> Tuple[bool, bool]:
    has_precip = any(tag in raw for tag in ["RA", "SN", "DZ"])  # rain/snow/drizzle
    has_thunder = "TS" in raw
    return has_precip, has_thunder


def categorize_flight_rules(visibility_sm: Optional[float], ceiling_ft: Optional[int]) -> str:
    # Common thresholds
    vis = visibility_sm if visibility_sm is not None else -1
    ceil = ceiling_ft if ceiling_ft is not None else -1
    if (vis >= 5.0) and (ceil >= 3000 or ceil == -1):
        return "VFR"
    if (3.0 <= vis < 5.0) or (1000 <= ceil < 3000):
        return "MVFR"
    if (1.0 <= vis < 3.0) or (500 <= ceil < 1000):
        return "IFR"
    if (vis >= 0 and vis < 1.0) or (ceil >= 0 and ceil < 500):
        return "LIFR"
    return "UNKNOWN"


def parse_metar(raw: str) -> MetarFeatures:
    visibility_sm = _extract_visibility_sm(raw)
    wind_dir_deg, wind_speed_kts, gust_kts = _extract_wind(raw)
    ceiling_ft = _extract_ceiling_ft(raw)
    has_precip, has_thunder = _extract_wx_flags(raw)
    category = categorize_flight_rules(visibility_sm, ceiling_ft)
    return MetarFeatures(
        category=category,
        visibility_sm=visibility_sm,
        ceiling_ft=ceiling_ft,
        wind_dir_deg=wind_dir_deg,
        wind_speed_kts=wind_speed_kts,
        gust_kts=gust_kts,
        has_precip=has_precip,
        has_thunder=has_thunder,
        raw=raw,
    )


def weather_score_from_metar(m: MetarFeatures, max_crosswind_kts: float) -> float:
    base = FLIGHT_CAT_SCORES.get(m.category, 0.4)
    # Penalize high wind speed beyond aircraft crosswind capability (proxy without runway heading)
    wind_penalty = 0.0
    if m.wind_speed_kts is not None:
        if m.wind_speed_kts > max_crosswind_kts:
            wind_penalty = min(0.5, (m.wind_speed_kts - max_crosswind_kts) / max(1.0, max_crosswind_kts))
    precip_penalty = 0.1 if m.has_precip else 0.0
    thunder_penalty = 0.3 if m.has_thunder else 0.0
    score = base * (1.0 - wind_penalty) - precip_penalty - thunder_penalty
    return float(np.clip(score, 0.0, 1.0))


# ----- ML model support -----
def _features_from_metar_for_model(raw: str) -> np.ndarray:
    m = parse_metar(raw)
    arr = np.array([
        m.visibility_sm if m.visibility_sm is not None else -1,
        m.ceiling_ft if m.ceiling_ft is not None else -1,
        m.wind_speed_kts if m.wind_speed_kts is not None else -1,
        m.gust_kts if m.gust_kts is not None else 0,
        int(m.has_precip),
        int(m.has_thunder),
    ], dtype=float)
    return arr.reshape(1, -1)


def load_weather_model():
    global _WX_MODEL
    if _WX_MODEL is not None:
        return _WX_MODEL
    try:
        import pickle
        if config.MODEL_PATH.exists():
            with open(config.MODEL_PATH, "rb") as f:
                _WX_MODEL = pickle.load(f)
        return _WX_MODEL
    except Exception:
        _WX_MODEL = None
        return None


def model_score_from_metar(raw: str) -> float | None:
    """Return a score in [0,1] using the trained model probabilities, or None if not available."""
    clf = load_weather_model()
    if clf is None:
        return None
    try:
        X = _features_from_metar_for_model(raw)
        # Get class probabilities if available; else map predicted label
        if hasattr(clf, "predict_proba"):
            probs = clf.predict_proba(X)[0]
            classes = clf.classes_
            score = 0.0
            for p, c in zip(probs, classes):
                score += float(p) * float(FLIGHT_CAT_SCORES.get(str(c), 0.4))
            return float(np.clip(score, 0.0, 1.0))
        else:
            pred = clf.predict(X)[0]
            return float(FLIGHT_CAT_SCORES.get(str(pred), 0.4))
    except Exception:
        return None


def best_weather_score(raw: str, max_crosswind_kts: float) -> float:
    """Use ML model if present, else rules-based score from parsed METAR."""
    ms = model_score_from_metar(raw)
    if ms is not None:
        return ms
    return weather_score_from_metar(parse_metar(raw), max_crosswind_kts)


def fetch_metars_for_ids(icao_ids: List[str]) -> Dict[str, str]:
    """Fetch latest METARs via Aviation Weather Center Data API. Returns mapping ICAO->raw METAR.
    Tries multiple API variants to maximize compatibility. Returns empty dict on failure.
    """
    if not icao_ids:
        return {}

    ids_param = ",".join([i.upper() for i in icao_ids])
    out: Dict[str, str] = {}

    def parse_geojson(data: dict) -> Dict[str, str]:
        got: Dict[str, str] = {}
        for item in data.get("features", []) if isinstance(data, dict) else []:
            props = item.get("properties", {}) if isinstance(item, dict) else {}
            station = (props.get("station") or props.get("icaoId") or props.get("rawOb") or "").upper()
            raw = props.get("rawText") or props.get("rawOb")
            if station and raw:
                got[station] = raw
        return got

    def parse_generic_json(data: dict) -> Dict[str, str]:
        # Some responses may include a list under 'metars' or 'data'
        got: Dict[str, str] = {}
        for key in ("metars", "data", "results"):
            val = data.get(key)
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        station = str(item.get("icaoId") or item.get("station") or "").upper()
                        raw = item.get("rawText") or item.get("raw")
                        if station and raw:
                            got[station] = raw
        return got

    def try_json(url: str) -> Dict[str, str]:
        try:
            resp = requests.get(url, timeout=config.HTTP_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            got = parse_geojson(data)
            if not got and isinstance(data, dict):
                got = parse_generic_json(data)
            return got
        except Exception:
            return {}

    def try_raw(url: str) -> Dict[str, str]:
        try:
            resp = requests.get(url, timeout=config.HTTP_TIMEOUT)
            resp.raise_for_status()
            text = resp.text.strip()
            got: Dict[str, str] = {}
            # Raw format may contain multiple METAR lines separated by newlines
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                # Heuristic: first token is station ICAO
                parts = line.split()
                if parts:
                    station = parts[0].upper()
                    if 3 <= len(station) <= 4:
                        got[station] = line
            return got
        except Exception:
            return {}

    # Variant -1: AVWX (requires AVWX_API_KEY)
    try:
        api_key = os.environ.get("AVWX_API_KEY", "").strip()
        if api_key:
            got: Dict[str, str] = {}
            headers = {"Authorization": f"Bearer {api_key}"}
            # AVWX is per-station; query each, but short-circuit quickly on failures
            for icao in [x.upper() for x in icao_ids]:
                try:
                    url = f"https://avwx.rest/api/metar/{icao}?format=json"
                    resp = requests.get(url, headers=headers, timeout=config.HTTP_TIMEOUT)
                    if resp.status_code != 200:
                        continue
                    data = resp.json()
                    raw = data.get("raw") or data.get("raw_text") or data.get("rawText")
                    if raw:
                        got[icao] = raw
                except Exception:
                    continue
            if got:
                return got
    except Exception:
        pass

    # Variant 0: ADDS dataserver_current (GeoJSON)
    try:
        adds_url = (
            "https://aviationweather.gov/adds/dataserver_current/httpparam"
            f"?dataSource=metars&requestType=retrieve&format=geojson&stationString={ids_param}&mostRecentForEachStation=true&hoursBeforeNow=12"
        )
        resp = requests.get(adds_url, timeout=config.HTTP_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        got = {}
        for feat in data.get("features", []):
            props = feat.get("properties", {}) if isinstance(feat, dict) else {}
            station = str(props.get("station") or props.get("icaoId") or "").upper()
            raw = props.get("rawText") or props.get("raw")
            if station and raw:
                got[station] = raw
        if got:
            return got
    except Exception:
        pass

    # Variant 1: JSON with ids and small history window
    out = try_json(f"{config.AWC_BASE}/metar?ids={ids_param}&format=JSON&hours=3")
    if out:
        return out

    # Variant 2: JSON with stationString
    out = try_json(f"{config.AWC_BASE}/metar?stationString={ids_param}&format=JSON&hours=3")
    if out:
        return out

    # Variant 3: RAW
    out = try_raw(f"{config.AWC_BASE}/metar?ids={ids_param}&format=raw&hours=3")
    if out:
        return out

    # Variant 4: NOAA TGFTP per-station files (latest METAR per station)
    try:
        got: Dict[str, str] = {}
        for icao in [x.upper() for x in icao_ids]:
            try:
                url = f"https://tgftp.nws.noaa.gov/data/observations/metar/stations/{icao}.TXT"
                resp = requests.get(url, timeout=config.HTTP_TIMEOUT)
                if resp.status_code != 200:
                    continue
                lines = [ln.strip() for ln in resp.text.splitlines() if ln.strip()]
                # NOAA files typically have timestamp on the first line and METAR on the second
                if lines:
                    # choose the last non-empty line likely containing the METAR
                    metar_line = lines[-1]
                    # sanity: starts with ICAO and contains KT
                    if icao in metar_line and "KT" in metar_line:
                        got[icao] = metar_line
                    else:
                        # still store if non-empty
                        got[icao] = metar_line
            except Exception:
                continue
        if got:
            return got
    except Exception:
        pass

    # Variant 5: Local history CSV fallback (use most recent METAR per station)
    try:
        data_dir = config.DATA_DIR
        candidates = sorted(Path(data_dir).glob("metar_history*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
        if candidates:
            import csv as _csv
            latest = candidates[0]
            got: Dict[str, str] = {}
            with open(latest, "r", encoding="utf-8", newline="") as f:
                reader = _csv.DictReader(f)
                by_station: Dict[str, dict] = {}
                for row in reader:
                    st = (row.get("station") or "").upper()
                    if not st or st not in [x.upper() for x in icao_ids]:
                        continue
                    # Keep the last occurrence (file expected in chronological order from downloader)
                    by_station[st] = row
                for st, row in by_station.items():
                    raw = (row.get("metar") or "").strip()
                    if raw:
                        got[st] = raw
            if got:
                return got
    except Exception:
        pass

    # Last resort: no data
    return {}


def metar_features_for_airports(airports_df: pd.DataFrame, max_n: int = 200) -> Dict[str, MetarFeatures]:
    # Prefer nearest stations if distance provided
    df = airports_df.copy()
    if "distance_km" in df.columns:
        df = df.sort_values("distance_km", ascending=True)
    # Use ICAO in airports.ident; filter plausible 3-4 letter codes and cap count
    idents = [i for i in df["ident"].astype(str).values if len(i) in (3,4)]
    idents = [i.upper() for i in idents]
    cap = min(max_n, getattr(config, "WEATHER_MAX_STATIONS", max_n))
    idents = idents[:cap]
    raw_map = fetch_metars_for_ids(idents)
    out: Dict[str, MetarFeatures] = {}
    # First, fill from METARs
    for ident in idents:
        raw = raw_map.get(ident)
        if raw:
            out[ident] = parse_metar(raw)

    # If some stations missing, try Open-Meteo using lat/lon
    missing: List[str] = [i for i in idents if i not in out]
    if missing:
        # Need lat/lon columns
        if {"ident","latitude_deg","longitude_deg"}.issubset(set(airports_df.columns)):
            rows = airports_df.copy()
        else:
            # we cannot fetch Open-Meteo without coords
            rows = pd.DataFrame(columns=["ident","latitude_deg","longitude_deg"])
        # Build points for missing idents
        pts: List[Tuple[str, float, float]] = []
        if not rows.empty:
            mdf = rows[rows["ident"].astype(str).str.upper().isin(missing)]
            for _, r in mdf.iterrows():
                try:
                    pts.append((str(r["ident"]).upper(), float(r["latitude_deg"]), float(r["longitude_deg"])) )
                except Exception:
                    continue
        if pts:
            om = fetch_open_meteo_for_points(pts)
            out.update({k:v for k,v in om.items() if k in missing})
    return out


# ----- Open-Meteo fallback -----
def fetch_open_meteo_for_points(points: List[Tuple[str, float, float]]) -> Dict[str, MetarFeatures]:
    """Fetch current weather via Open-Meteo for given points (ident, lat, lon).
    Maps to MetarFeatures (raw left empty so ML model isn't used).
    """
    out: Dict[str, MetarFeatures] = {}

    def fetch_one(session: requests.Session, ident: str, lat: float, lon: float) -> Tuple[str, Optional[MetarFeatures]]:
        try:
            url = (
                "https://api.open-meteo.com/v1/forecast"
                f"?latitude={lat:.5f}&longitude={lon:.5f}"
                "&current=visibility,wind_speed_10m,wind_gusts_10m,wind_direction_10m,precipitation,weather_code,cloud_cover"
                "&timezone=UTC"
            )
            resp = session.get(url, timeout=getattr(config, "WEATHER_TIMEOUT", config.HTTP_TIMEOUT))
            if resp.status_code != 200:
                return ident, None
            j = resp.json()
            cur = j.get("current", {}) if isinstance(j, dict) else {}
            vis_m = cur.get("visibility")  # meters
            wind_ms = cur.get("wind_speed_10m")
            gust_ms = cur.get("wind_gusts_10m")
            wind_dir = cur.get("wind_direction_10m")
            precip_mm = cur.get("precipitation")
            wcode = cur.get("weather_code")

            visibility_sm = float(vis_m) / 1609.34 if isinstance(vis_m, (int, float)) else None
            wind_speed_kts = int(round(float(wind_ms) * 1.94384)) if isinstance(wind_ms, (int, float)) else None
            gust_kts = int(round(float(gust_ms) * 1.94384)) if isinstance(gust_ms, (int, float)) else None
            has_precip = (float(precip_mm) > 0.0) if isinstance(precip_mm, (int, float)) else False
            # Thunderstorm WMO codes: 95, 96, 99
            has_thunder = bool(wcode in (95, 96, 99)) if wcode is not None else False
            # No reliable ceiling -> leave None; category from visibility alone
            category = categorize_flight_rules(visibility_sm, None)
            mf = MetarFeatures(
                category=category,
                visibility_sm=visibility_sm,
                ceiling_ft=None,
                wind_dir_deg=int(wind_dir) if isinstance(wind_dir, (int, float)) else None,
                wind_speed_kts=wind_speed_kts,
                gust_kts=gust_kts,
                has_precip=has_precip,
                has_thunder=has_thunder,
                raw="",
            )
            return ident, mf
        except Exception:
            return ident, None

    conc = max(1, int(getattr(config, "WEATHER_CONCURRENCY", 4)))
    with requests.Session() as session:
        with ThreadPoolExecutor(max_workers=conc) as ex:
            futures = [ex.submit(fetch_one, session, ident, lat, lon) for ident, lat, lon in points]
            for fut in as_completed(futures):
                ident, mf = fut.result()
                if mf is not None:
                    out[ident] = mf
    return out
