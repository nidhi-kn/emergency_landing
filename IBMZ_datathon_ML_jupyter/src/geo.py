from __future__ import annotations
import math
import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    rlat1, rlon1, rlat2, rlon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = math.sin(dlat/2)**2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return EARTH_RADIUS_KM * c


def pairwise_haversine_km(lat: float, lon: float, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
    # Vectorized haversine
    rlat1 = math.radians(lat)
    rlon1 = math.radians(lon)
    rlat2 = np.radians(lats)
    rlon2 = np.radians(lons)
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = np.sin(dlat/2)**2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    return EARTH_RADIUS_KM * c


def add_distance_column(df: pd.DataFrame, src_lat: float, src_lon: float,
                        lat_col: str = "latitude_deg", lon_col: str = "longitude_deg",
                        out_col: str = "distance_km") -> pd.DataFrame:
    lats = df[lat_col].values
    lons = df[lon_col].values
    dists = pairwise_haversine_km(src_lat, src_lon, lats, lons)

    # Initial bearing (forward azimuth) from source to each airport
    rlat1 = math.radians(src_lat)
    rlon1 = math.radians(src_lon)
    rlat2 = np.radians(lats)
    rlon2 = np.radians(lons)
    dlon = rlon2 - rlon1
    x = np.sin(dlon) * np.cos(rlat2)
    y = np.cos(rlat1) * np.sin(rlat2) - np.sin(rlat1) * np.cos(rlat2) * np.cos(dlon)
    brng = np.degrees(np.arctan2(x, y))
    bearing = (brng + 360.0) % 360.0

    df = df.copy()
    df[out_col] = dists
    df["bearing_deg"] = bearing
    return df
