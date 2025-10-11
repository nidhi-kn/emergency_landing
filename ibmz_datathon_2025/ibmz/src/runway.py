from __future__ import annotations
import math
import re
import pandas as pd
from . import config

FT_TO_M = 0.3048


def summarize_runways(runways_df: pd.DataFrame) -> pd.DataFrame:
    """
    Build per-airport runway summary with maximum length/width, any-lighted flag, and preferred surface.
    Expects OurAirports runways.csv schema columns used in loaders.REQUIRED_RUNWAY_COLS.
    """
    df = runways_df.copy()
    # Convert units
    df["length_m"] = df["length_ft"].fillna(0) * FT_TO_M
    df["width_m"] = df["width_ft"].fillna(0) * FT_TO_M
    df["is_lighted"] = df["lighted"].astype(bool)

    # Derive per-end headings (simplified - skip for speed in emergency mode)
    # Just extract from ident strings quickly
    def _quick_hdg(s):
        if pd.isna(s):
            return None
        m = re.search(r"(\d{2})", str(s))
        return float((int(m.group(1)) * 10) % 360) if m else None
    
    df["_le_hdg"] = df["le_ident"].apply(_quick_hdg)
    df["_he_hdg"] = df["he_ident"].apply(_quick_hdg)
    
    # Combine into list (vectorized)
    df["_hdg_list"] = df.apply(lambda r: [h for h in [r["_le_hdg"], r["_he_hdg"]] if pd.notna(h)], axis=1)

    # Basic aggregation
    agg = df.groupby("airport_ident").agg(
        max_runway_m=("length_m", "max"),
        max_width_m=("width_m", "max"),
        any_lighted=("is_lighted", "max"),
    )

    # Pick a representative surface: the most frequent non-null surface per airport
    surf = (
        df.assign(surface=df["surface"].astype(str).str.upper())
          .groupby(["airport_ident", "surface"]).size()
          .reset_index(name="cnt")
          .sort_values(["airport_ident", "cnt"], ascending=[True, False])
          .drop_duplicates(subset=["airport_ident"]) [["airport_ident", "surface"]]
          .set_index("airport_ident")
    )

    # Aggregate headings list per airport
    hdgs = df.groupby("airport_ident")["_hdg_list"].apply(
        lambda s: sorted({float(h)%360 for lst in s for h in (lst or [])})
    )

    out = agg.join(surf, how="left")
    out = out.join(hdgs.rename("runway_headings"), how="left")
    out = out.rename(columns={"surface": "surface_pref"})
    return out.reset_index()


def runway_compatibility(row: pd.Series,
                         required_runway_m: float,
                         min_width_m: float | None = None,
                         allowed_surfaces: set[str] | None = None,
                         require_lighted: bool = False) -> float:
    """
    Score runway compatibility [0..1].
    - 1.0 if max_runway_m >= required_runway_m, width ok, and lighting if required.
    - Decreases smoothly if length is marginal.
    - Width requirement default comes from config.MIN_RUNWAY_WIDTH_M if not provided.
    """
    min_width = min_width_m if min_width_m is not None else config.MIN_RUNWAY_WIDTH_M
    max_len = float(row.get("max_runway_m", 0) or 0)
    max_w = float(row.get("max_width_m", 0) or 0)
    lighted = bool(row.get("any_lighted", False))
    surface = str(row.get("surface_pref") or "").upper()

    length_score = 0.0
    if max_len <= 0:
        length_score = 0.0
    elif max_len >= required_runway_m:
        length_score = 1.0
    else:
        # Smooth ramp between 0 and required
        length_score = max(0.0, max_len / required_runway_m)

    width_score = 1.0 if max_w >= min_width else max(0.0, max_w / max(min_width, 1e-6))

    light_score = 1.0 if (not require_lighted or lighted) else 0.2  # penalize but not zero

    # Surface score: full score if surface in allowed set, else penalize heavily
    if allowed_surfaces is None or not allowed_surfaces:
        surface_score = 1.0
    else:
        surface_score = 1.0 if surface in allowed_surfaces else 0.2

    # Combine multiplicatively to penalize any weak link
    score = (
        length_score * 0.6 +
        width_score * 0.15 +
        surface_score * 0.15 +
        light_score * 0.10
    )
    return max(0.0, min(1.0, score))
