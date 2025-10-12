from __future__ import annotations
import argparse
import sys
import json
import pandas as pd
from . import config
from .loaders import load_airports, load_runways, load_aircraft_specs
from .geo import add_distance_column
from .fuel import get_aircraft, fuel_limited_range_km, calculate_effective_range, adjust_runway_requirement
from .ranker import prepare_candidates, compute_scores, topk_airports



def parse_args():
    p = argparse.ArgumentParser(description="Emergency Landing Recommender")
    p.add_argument("--aircraft-type", required=True)
    p.add_argument("--fuel-left", type=float, required=True)
    p.add_argument("--fuel-unit", default="kg")
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--altitude-ft", type=float, default=0.0)
    p.add_argument("--heading-deg", type=float, default=0.0)
    p.add_argument("--topk", type=int, default=config.TOPK_DEFAULT)
    p.add_argument("--require-lights", action="store_true", help="Require lighted runway (e.g., at night)")
    p.add_argument("--no-weather", action="store_true", help="Disable weather scoring (default: ON)")
    # Backward compatibility: allow --weather (no argument). If provided, it forces weather ON.
    p.add_argument("--weather", action="store_true", help="Enable weather scoring (default already ON)")
    p.add_argument("--country", help="ISO country filter for airports (e.g., IN)")
    p.add_argument("--bbox", help="Bounding box filter as minLat,minLon,maxLat,maxLon")
    # Performance knobs (override config)
    p.add_argument("--weather-timeout", type=float, help="Override weather HTTP timeout (seconds)")
    p.add_argument("--weather-max-stations", type=int, help="Override cap on number of stations for live weather")
    p.add_argument("--weather-concurrency", type=int, help="Override Open-Meteo parallel request count")
    # Output format
    p.add_argument("--format", choices=["csv","table","json","dict"], default="table", help="Output format")
    p.add_argument("--table-style", choices=["compact","wide"], default="compact",
                   help="Table layout when --format table (compact or wide)")
    return p.parse_args()


def get_emergency_landing_recommendations(
    aircraft_type: str,
    fuel_left: float,
    latitude: float,
    longitude: float,
    fuel_unit: str = "kg",
    altitude_ft: float = 0.0,
    heading_deg: float = 0.0,
    topk: int = None,
    require_lights: bool = False,
    include_weather: bool = True,
    country: str = None,
    bbox: str = None,
    verbose: bool = False
) -> dict:
    """
    Get emergency landing recommendations for an aircraft.
    
    Args:
        aircraft_type: Aircraft model (e.g., 'A320', 'B737-800')
        fuel_left: Remaining fuel amount
        latitude: Current latitude
        longitude: Current longitude
        fuel_unit: Fuel unit ('kg' or 'liters')
        altitude_ft: Current altitude in feet
        heading_deg: Current heading in degrees
        topk: Number of top airports to return (default: config.TOPK_DEFAULT)
        require_lights: Require lighted runways
        include_weather: Include weather scoring
        country: ISO country code filter (e.g., 'IN')
        bbox: Bounding box filter as 'minLat,minLon,maxLat,maxLon'
        verbose: Print progress messages to stderr
    
    Returns:
        dict: Dictionary containing aircraft info, position, range, and recommended airports
    """
    import time
    from pathlib import Path
    
    if topk is None:
        topk = config.TOPK_DEFAULT
    
    # Load data
    t0 = time.time()
    try:
        airports_df = load_airports()
        specs_df = load_aircraft_specs()
        if verbose:
            print(f"Loaded {len(airports_df)} airports in {time.time()-t0:.2f}s", file=sys.stderr)
    except Exception as e:
        if verbose:
            print(f"Data loading error: {e}", file=sys.stderr)
        raise

    # Aircraft and range (glide-aware)
    ac = get_aircraft(aircraft_type, specs_df)
    # Use effective range that considers BOTH fuel and glide distance
    rng_km = calculate_effective_range(ac, fuel_left, altitude_ft, fuel_unit)
    
    # Log range breakdown for transparency
    fuel_only_range = fuel_limited_range_km(ac, fuel_left, fuel_unit)
    if verbose:
        print(f"Range: fuel={fuel_only_range:.1f}km, effective={rng_km:.1f}km (altitude={altitude_ft:.0f}ft, glide_ratio={ac.glide_ratio:.1f})", file=sys.stderr)

    # Optional region filters (auto-infer country from lat/lon if not provided)
    inferred_country = None
    if not country:
        try:
            tmp = add_distance_column(airports_df[["ident","iso_country","latitude_deg","longitude_deg"]].copy(), latitude, longitude)
            nearest_idx = tmp["distance_km"].idxmin()
            nearest_row = tmp.loc[nearest_idx]
            inferred_country = str(nearest_row.get("iso_country")) if pd.notna(nearest_row.get("iso_country")) else None
        except Exception:
            inferred_country = None

    country_code = (country.upper() if country else (inferred_country.upper() if inferred_country else None))
    if country_code:
        airports_df = airports_df[airports_df["iso_country"].str.upper() == country_code].copy()
        if not country and country_code and verbose:
            print(f"Inferred country: {country_code}", file=sys.stderr)
    if bbox:
        try:
            parts = [float(x) for x in bbox.split(",")]
            if len(parts) == 4:
                minLat, minLon, maxLat, maxLon = parts
                airports_df = airports_df[
                    (airports_df["latitude_deg"] >= minLat) & (airports_df["latitude_deg"] <= maxLat) &
                    (airports_df["longitude_deg"] >= minLon) & (airports_df["longitude_deg"] <= maxLon)
                ].copy()
        except Exception:
            pass

    # Load runways (prefer precomputed summary, then country-specific raw)
    t1 = time.time()
    runways_path = None
    summary_path = None
    if country_code:
        maybe_summary = config.DATA_DIR / f"runways_summary_{country_code}.csv"
        if Path(maybe_summary).exists():
            summary_path = maybe_summary
        else:
            maybe = config.DATA_DIR / f"runways_{country_code}.csv"
            if Path(maybe).exists():
                runways_path = maybe
    try:
        if summary_path is not None:
            runways_df = pd.read_csv(summary_path)
            src_label = 'summary'
        elif runways_path is not None:
            runways_df = load_runways(path=runways_path)
            src_label = 'regional'
        else:
            runways_df = load_runways()
            src_label = 'global'
        if verbose:
            print(f"Loaded {len(runways_df)} runways in {time.time()-t1:.2f}s (source={src_label})", file=sys.stderr)
    except Exception as e:
        if verbose:
            print(f"Runways loading error: {e}", file=sys.stderr)
        raise

    # Candidates
    cand = prepare_candidates(airports_df, runways_df, latitude, longitude, rng_km)
    if cand.empty:
        return {
            "aircraft": {
                "type": ac.aircraft_type,
                "fuel_left_kg": fuel_left if fuel_unit == "kg" else fuel_left * ac.unit_to_kg,
                "altitude_ft": altitude_ft,
                "glide_ratio": ac.glide_ratio,
                "required_runway_m": ac.required_runway_m,
            },
            "position": {
                "latitude": latitude,
                "longitude": longitude,
            },
            "range": {
                "fuel_only_km": fuel_only_range,
                "effective_km": rng_km,
            },
            "airports": [],
            "message": "No candidate airports within range."
        }

    # Scores
    scored = compute_scores(cand, required_runway_m=ac.required_runway_m,
                            need_lights=require_lights and ac.night_ops_ok,
                            max_crosswind_kts=ac.max_crosswind_kts,
                            min_runway_width_m=ac.min_runway_width_m,
                            allowed_surfaces=ac.allowed_surfaces,
                            include_weather=include_weather)

    top = topk_airports(scored, topk=topk)

    if top.empty:
        return {
            "aircraft": {
                "type": ac.aircraft_type,
                "fuel_left_kg": fuel_left if fuel_unit == "kg" else fuel_left * ac.unit_to_kg,
                "altitude_ft": altitude_ft,
                "glide_ratio": ac.glide_ratio,
                "required_runway_m": ac.required_runway_m,
            },
            "position": {
                "latitude": latitude,
                "longitude": longitude,
            },
            "range": {
                "fuel_only_km": fuel_only_range,
                "effective_km": rng_km,
            },
            "airports": [],
            "message": "No suitable airports found."
        }

    # Build result dictionary
    result = {
        "aircraft": {
            "type": ac.aircraft_type,
            "fuel_left_kg": fuel_left if fuel_unit == "kg" else fuel_left * ac.unit_to_kg,
            "altitude_ft": altitude_ft,
            "glide_ratio": ac.glide_ratio,
            "required_runway_m": ac.required_runway_m,
        },
        "position": {
            "latitude": latitude,
            "longitude": longitude,
        },
        "range": {
            "fuel_only_km": fuel_only_range,
            "effective_km": rng_km,
        },
        "airports": []
    }
    
    for idx, (_, r) in enumerate(top.iterrows(), start=1):
        airport = {
            "rank": idx,
            "ident": str(r.get("ident", "")),
            "iata_code": str(r.get("iata_code", "")) if pd.notna(r.get("iata_code")) else None,
            "name": str(r.get("name", "")),
            "latitude": float(r.get("latitude_deg", 0)),
            "longitude": float(r.get("longitude_deg", 0)),
            "distance_km": float(r.get("distance_km", 0)),
            "bearing_deg": float(r.get("bearing_deg")) if pd.notna(r.get("bearing_deg")) else None,
            "runway": {
                "length_m": float(r.get("max_runway_m", 0)),
                "width_m": float(r.get("max_width_m", 0)),
                "heading_deg": float(r.get("best_rwy_hdg")) if pd.notna(r.get("best_rwy_hdg")) else None,
                "lighted": bool(r.get("any_lighted", False)),
                "surface": str(r.get("surface_pref", "")) if pd.notna(r.get("surface_pref")) else None,
            },
            "crosswind_kts": float(r.get("crosswind_kts")) if pd.notna(r.get("crosswind_kts")) else None,
            "scores": {
                "weather": float(r.get("score_weather", 0)),
                "final": float(r.get("final_score", 0)),
                "safety_percent": float(r.get("safety_score_pct", float(r.get("final_score", 0)) * 100.0)),
            },
            "status": str(r.get("status", "")) if pd.notna(r.get("status")) else None,
        }
        result["airports"].append(airport)
    
    return result


def main():
    args = parse_args()

    # Runtime overrides for weather performance
    if args.weather_timeout is not None:
        config.WEATHER_TIMEOUT = float(args.weather_timeout)
    if args.weather_max_stations is not None:
        config.WEATHER_MAX_STATIONS = int(args.weather_max_stations)
    if args.weather_concurrency is not None:
        config.WEATHER_CONCURRENCY = int(args.weather_concurrency)

    # Call the reusable function
    include_weather = (not args.no_weather) or args.weather
    try:
        result = get_emergency_landing_recommendations(
            aircraft_type=args.aircraft_type,
            fuel_left=args.fuel_left,
            latitude=args.lat,
            longitude=args.lon,
            fuel_unit=args.fuel_unit,
            altitude_ft=args.altitude_ft,
            heading_deg=args.heading_deg,
            topk=args.topk,
            require_lights=args.require_lights,
            include_weather=include_weather,
            country=args.country,
            bbox=args.bbox,
            verbose=True
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(2)
    
    # Check for messages (no results)
    if "message" in result:
        print(result["message"])
        return
    
    # Output results based on format
    if args.format in ["json", "dict"]:
        print(json.dumps(result, indent=2))
        return
    
    elif args.format == "csv":
        top = pd.DataFrame(result["airports"])
        cols = list(top.columns)
        print(",".join(cols))
        for _, r in top.iterrows():
            vals = [str(r[c]) if c in r else "" for c in cols]
            print(",".join(vals))
    else:
        # Pretty table output
        def _san(s: str) -> str:
            return str(s).replace("\n"," ").replace("\r"," ").strip()

        def _trunc(s: str, n: int) -> str:
            s = _san(s)
            return s if len(s) <= n else (s[: max(0, n-1)] + "…")

        wide = (args.table_style == "wide")
        rows = []
        for airport in result["airports"]:
            r = airport
            idx = r["rank"]
            dist_km = float(r.get('distance_km', 0))
            bearing = r.get('bearing_deg')
            rwy_len_m = float(r.get('runway', {}).get('length_m', 0))
            rwy_w_m = float(r.get('runway', {}).get('width_m', 0))
            best_hdg = r.get('runway', {}).get('heading_deg')
            xwind = r.get('crosswind_kts')
            safety_pct = r.get('scores', {}).get('safety_percent', float(r.get('scores', {}).get('final', 0))*100.0)
            row = {
                "#": idx,
                "IDENT": _san(r.get("ident","") or ""),
                "IATA": _san(r.get("iata_code","") or ""),
                "NAME": _trunc(r.get("name","") or "", 34 if wide else 26),
                "DIST": f"{dist_km:,.0f}",
                "BEARING": (f"{float(bearing):.0f}" if (bearing is not None and not pd.isna(bearing)) else ""),
                "RUNWAY": f"{rwy_len_m:,.0f}",
                "W_M": f"{rwy_w_m:,.1f}",
                "RWY_HDG": (f"{float(best_hdg):.0f}" if (best_hdg is not None and not pd.isna(best_hdg)) else ""),
                "XWIND": (f"{float(xwind):.0f}" if (xwind is not None and not pd.isna(xwind)) else ""),
                "LIGHTS": "Yes" if bool(r.get("runway", {}).get("lighted", False)) else "No",
                "WX": f"{float(r.get('scores', {}).get('weather', 0)):.2f}",
                "FINAL": f"{float(r.get('scores', {}).get('final', 0)):.3f}",
                "SAFETY": f"{float(safety_pct):.1f}",
                "STATUS": _san(r.get('status','')),
            }
            if wide:
                row.update({
                    "LAT": f"{float(r.get('latitude', 0)):.5f}",
                    "LON": f"{float(r.get('longitude', 0)):.5f}",
                })
            rows.append(row)

        # Column sets
        headers = (["#","IDENT","IATA","NAME","DIST","BEARING","RUNWAY","W_M","RWY_HDG","XWIND","LIGHTS","WX","FINAL","SAFETY","STATUS"]
                   if not wide else
                   ["#","IDENT","IATA","NAME","LAT","LON","DIST","BEARING","RUNWAY","W_M","RWY_HDG","XWIND","LIGHTS","WX","FINAL","SAFETY","STATUS"]) 

        # Units row (for readability)
        units = {
            "DIST": "km",
            "BEARING": "deg",
            "RUNWAY": "m",
            "RWY_HDG": "deg",
            "XWIND": "kts",
            "W_M": "m",
            "WX": "",
            "FINAL": "",
            "SAFETY": "%",
        }

        widths = {h: len(h) for h in headers}
        for row in rows:
            for h in headers:
                widths[h] = max(widths[h], len(str(row.get(h, ""))))

        # Print header
        def _fmt(h, v):
            # Right-align numbers, left-align text
            if h in {"#","DIST","BEARING","RUNWAY","W_M","RWY_HDG","XWIND","WX","FINAL","SAFETY"}:
                return str(v).rjust(widths[h])
            return str(v).ljust(widths[h])

        line = "  ".join(_fmt(h, h) for h in headers)
        print(line)
        # Units line
        units_line = "  ".join(_fmt(h, units.get(h, "")) for h in headers)
        print(units_line)
        print("-" * len(line))
        # Print rows
        for row in rows:
            print("  ".join(_fmt(h, row.get(h, "")) for h in headers))

if __name__ == "__main__":
    main()
