from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
from .loaders import load_aircraft_specs
from . import config

@dataclass
class Aircraft:
    aircraft_type: str
    fuel_unit: str
    unit_to_kg: float
    kg_per_km: float
    max_range_km: float
    required_runway_m: float
    max_crosswind_kts: float
    night_ops_ok: bool
    min_runway_width_m: float
    allowed_surfaces: set[str]
    glide_ratio: float
    empty_weight_kg: float
    max_weight_kg: float


def get_aircraft(aircraft_type: str, specs_df: pd.DataFrame | None = None) -> Aircraft:
    specs_df = specs_df if specs_df is not None else load_aircraft_specs()
    row = specs_df[specs_df["aircraft_type"].str.lower() == aircraft_type.lower()]
    if row.empty:
        raise ValueError(f"Unknown aircraft_type '{aircraft_type}'. Add it to aircraft_specs.csv")
    r = row.iloc[0]
    # Defaults for new fields
    def _parse_allowed_surfaces(val) -> set[str]:
        if pd.isna(val):
            return {"ASP","ASPHALT","CONC","CONCRETE","BITUMEN","PAVED","PMAC"}
        s = str(val).upper().replace(";",",")
        items = [x.strip() for x in s.split(",") if x.strip()]
        return set(items) if items else {"ASP","ASPHALT","CONC","CONCRETE","BITUMEN","PAVED","PMAC"}

    min_width = float(r["min_runway_width_m"]) if "min_runway_width_m" in r else float(config.MIN_RUNWAY_WIDTH_M)
    allowed = _parse_allowed_surfaces(r.get("allowed_surfaces")) if "allowed_surfaces" in r else {"ASP","ASPHALT","CONC","CONCRETE","BITUMEN","PAVED","PMAC"}
    
    # New fields with defaults
    glide_ratio = float(r["glide_ratio"]) if "glide_ratio" in r and pd.notna(r["glide_ratio"]) and r["glide_ratio"] > 0 else 15.0
    empty_weight_kg = float(r["empty_weight_kg"]) if "empty_weight_kg" in r and pd.notna(r["empty_weight_kg"]) and r["empty_weight_kg"] > 0 else 0.0
    max_weight_kg = float(r["max_weight_kg"]) if "max_weight_kg" in r and pd.notna(r["max_weight_kg"]) and r["max_weight_kg"] > 0 else 0.0

    return Aircraft(
        aircraft_type=r["aircraft_type"],
        fuel_unit=str(r["fuel_unit"]).lower(),
        unit_to_kg=float(r["unit_to_kg"]),
        kg_per_km=float(r["kg_per_km"]),
        max_range_km=float(r["max_range_km"]),
        required_runway_m=float(r["required_runway_m"]),
        max_crosswind_kts=float(r["max_crosswind_kts"]),
        night_ops_ok=bool(r["night_ops_ok"]),
        min_runway_width_m=min_width,
        allowed_surfaces=allowed,
        glide_ratio=glide_ratio,
        empty_weight_kg=empty_weight_kg,
        max_weight_kg=max_weight_kg,
    )


def calculate_glide_distance(altitude_ft: float, glide_ratio: float) -> float:
    """
    Calculate maximum glide distance from current altitude.
    
    Args:
        altitude_ft: Current altitude in feet
        glide_ratio: Aircraft glide ratio (e.g., 17 for B737)
    
    Returns:
        float: Maximum glide distance in kilometers
    """
    if altitude_ft <= 0 or glide_ratio <= 0:
        return 0.0
    altitude_m = altitude_ft * 0.3048  # Convert feet to meters
    altitude_km = altitude_m / 1000
    glide_distance_km = altitude_km * glide_ratio
    return glide_distance_km


def adjust_glide_ratio_for_weight(base_glide_ratio: float, fuel_kg: float, 
                                   empty_weight_kg: float, max_weight_kg: float) -> float:
    """
    Heavier aircraft glides worse. Adjust glide ratio based on current weight.
    
    Args:
        base_glide_ratio: Base glide ratio from specs
        fuel_kg: Current fuel weight in kg
        empty_weight_kg: Operating empty weight
        max_weight_kg: Maximum takeoff/landing weight
    
    Returns:
        float: Adjusted glide ratio
    """
    if max_weight_kg <= 0 or empty_weight_kg <= 0:
        return base_glide_ratio
    
    current_weight = empty_weight_kg + fuel_kg
    weight_ratio = current_weight / max_weight_kg
    
    # Reduce glide ratio as weight increases
    if weight_ratio > 0.85:  # Heavy (>85% MTOW)
        return base_glide_ratio * 0.85
    elif weight_ratio > 0.60:  # Medium (60-85% MTOW)
        return base_glide_ratio * 0.92
    else:  # Light (<60% MTOW)
        return base_glide_ratio * 1.0


def adjust_runway_requirement(base_runway_m: float, fuel_kg: float, 
                               empty_weight_kg: float) -> float:
    """
    Heavier aircraft needs longer runway for landing.
    
    Args:
        base_runway_m: Base required runway length
        fuel_kg: Current fuel weight
        empty_weight_kg: Operating empty weight
    
    Returns:
        float: Adjusted required runway in meters
    """
    if empty_weight_kg <= 0:
        return base_runway_m
    
    # Add 10% to runway for every 10,000 kg above empty weight
    weight_penalty = (fuel_kg / 10000) * 0.1
    return base_runway_m * (1 + weight_penalty)


def fuel_limited_range_km(aircraft: Aircraft, fuel_left: float, fuel_unit: str | None = None,
                           reserve_factor: float = 0.15) -> float:
    """
    Estimate reachable range (km) from remaining fuel.
    - Converts provided fuel_unit to kg using aircraft.unit_to_kg (fallback to given fuel_unit).
    - Applies a reserve_factor (default 15%) safety margin not usable for diversion.
    - Caps by aircraft.max_range_km.
    
    NOTE: This calculates fuel range only. Use calculate_effective_range() for emergency scenarios
    that consider both fuel and glide distance.
    """
    unit = (fuel_unit or aircraft.fuel_unit).lower()
    unit_to_kg = aircraft.unit_to_kg
    # If caller passes kg explicitly but spec is not, assume kg if unit == 'kg'
    if unit in ("kg", "kilogram", "kilograms"):
        unit_to_kg = 1.0
    fuel_kg = float(fuel_left) * float(unit_to_kg)
    usable_kg = max(0.0, fuel_kg * (1.0 - reserve_factor))
    if aircraft.kg_per_km <= 0:
        return 0.0
    range_km = usable_kg / aircraft.kg_per_km
    return max(0.0, min(range_km, aircraft.max_range_km))


def calculate_effective_range(aircraft: Aircraft, fuel_left: float, altitude_ft: float,
                               fuel_unit: str | None = None, reserve_factor: float = 0.15) -> float:
    """
    Calculate effective range considering BOTH fuel and glide distance.
    In emergency scenarios (engine failure), you're limited by whichever is smaller.
    
    Args:
        aircraft: Aircraft object with specs
        fuel_left: Remaining fuel
        altitude_ft: Current altitude in feet
        fuel_unit: Fuel unit (defaults to aircraft.fuel_unit)
        reserve_factor: Fuel reserve (default 15%)
    
    Returns:
        float: Effective range in km (minimum of fuel range and glide range)
    """
    # Calculate fuel range
    fuel_range = fuel_limited_range_km(aircraft, fuel_left, fuel_unit, reserve_factor)
    
    # Convert fuel to kg for weight calculations
    unit = (fuel_unit or aircraft.fuel_unit).lower()
    unit_to_kg = aircraft.unit_to_kg
    if unit in ("kg", "kilogram", "kilograms"):
        unit_to_kg = 1.0
    fuel_kg = float(fuel_left) * float(unit_to_kg)
    
    # Adjust glide ratio for weight
    adjusted_glide_ratio = adjust_glide_ratio_for_weight(
        aircraft.glide_ratio, fuel_kg, aircraft.empty_weight_kg, aircraft.max_weight_kg
    )
    
    # Calculate glide range
    glide_range = calculate_glide_distance(altitude_ft, adjusted_glide_ratio)
    
    # In emergency, you're limited by whichever is smaller
    # If altitude is very low (< 1000 ft), prioritize fuel range (not gliding yet)
    if altitude_ft < 1000:
        return fuel_range
    
    return min(fuel_range, glide_range)
