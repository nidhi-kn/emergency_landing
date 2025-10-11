from __future__ import annotations
import pandas as pd
from pathlib import Path
from . import config

REQUIRED_AIRPORT_COLS = [
    "id","ident","type","name","latitude_deg","longitude_deg","elevation_ft",
    "iso_country","iata_code","municipality"
]

REQUIRED_RUNWAY_COLS = [
    "airport_ident","length_ft","width_ft","surface","lighted","le_ident","he_ident"
]

REQUIRED_AIRCRAFT_COLS = [
    "aircraft_type","fuel_unit","unit_to_kg","kg_per_km","max_range_km",
    "required_runway_m","max_crosswind_kts","night_ops_ok"
]


def _assert_columns(df: pd.DataFrame, required: list[str], name: str):
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{name} missing required columns: {missing}")


def load_airports(path: Path | None = None) -> pd.DataFrame:
    path = path or config.AIRPORTS_CSV
    df = pd.read_csv(path)
    _assert_columns(df, REQUIRED_AIRPORT_COLS, "airports")
    # Keep only public airports and heliports/seaplane-bases excluded for simplicity
    df = df[df["type"].isin(["large_airport","medium_airport","small_airport"])].copy()
    df = df.dropna(subset=["latitude_deg","longitude_deg"]).copy()
    return df


def load_runways(path: Path | None = None, airport_filter: list[str] | None = None) -> pd.DataFrame:
    path = path or config.RUNWAYS_CSV
    df = pd.read_csv(path)
    _assert_columns(df, REQUIRED_RUNWAY_COLS, "runways")
    # Filter early if airport list provided (critical for speed)
    if airport_filter is not None:
        df = df[df["airport_ident"].isin(airport_filter)].copy()
    # Normalize booleans
    if df["lighted"].dtype != bool:
        df["lighted"] = df["lighted"].astype(int).astype(bool)
    return df


def load_aircraft_specs(path: Path | None = None) -> pd.DataFrame:
    path = path or config.AIRCRAFT_SPECS_CSV
    df = pd.read_csv(path)
    _assert_columns(df, REQUIRED_AIRCRAFT_COLS, "aircraft_specs")
    # Normalize night ops
    df["night_ops_ok"] = df["night_ops_ok"].astype(str).str.lower().isin(["1","true","yes","y"]) \
                          | df["night_ops_ok"].astype(bool)
    return df
