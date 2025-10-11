"""
One-time script to add missing columns to aircraft_specs.csv
Adds: glide_ratio, empty_weight_kg, max_weight_kg, min_runway_width_m, allowed_surfaces
"""
import pandas as pd
from pathlib import Path

# Read current specs
specs_path = Path(__file__).parent.parent / "data" / "aircraft_specs.csv"
df = pd.read_csv(specs_path)

# Add missing columns with defaults if they don't exist
if 'glide_ratio' not in df.columns:
    df['glide_ratio'] = 0
if 'empty_weight_kg' not in df.columns:
    df['empty_weight_kg'] = 0
if 'max_weight_kg' not in df.columns:
    df['max_weight_kg'] = 0
if 'min_runway_width_m' not in df.columns:
    df['min_runway_width_m'] = 0
if 'allowed_surfaces' not in df.columns:
    df['allowed_surfaces'] = ''

# Fill missing values with sensible defaults based on aircraft category
for idx, row in df.iterrows():
    if pd.isna(row['glide_ratio']) or row['glide_ratio'] == 0:
        # Jets: 17-20, Turboprops: 12-15, Small props: 8-12
        if 'B7' in row['aircraft_type'] or 'A3' in row['aircraft_type']:
            df.at[idx, 'glide_ratio'] = 18  # Wide-body
        elif 'B737' in row['aircraft_type'] or 'A32' in row['aircraft_type']:
            df.at[idx, 'glide_ratio'] = 17  # Narrow-body jet
        elif 'E1' in row['aircraft_type'] or 'CRJ' in row['aircraft_type']:
            df.at[idx, 'glide_ratio'] = 15  # Regional jet
        elif 'King Air' in row['aircraft_type'] or 'DHC' in row['aircraft_type'] or 'ATR' in row['aircraft_type']:
            df.at[idx, 'glide_ratio'] = 12  # Turboprop
        elif row['fuel_unit'] == 'liters':
            df.at[idx, 'glide_ratio'] = 10  # Small GA aircraft
        else:
            df.at[idx, 'glide_ratio'] = 15  # Default
    
    if pd.isna(row['min_runway_width_m']) or row['min_runway_width_m'] == 0:
        # Wide-body: 45m, Narrow-body: 45m, Regional: 30m, GA: 23m
        req_rwy = float(row['required_runway_m'])
        if req_rwy >= 2500:
            df.at[idx, 'min_runway_width_m'] = 45
        elif req_rwy >= 1500:
            df.at[idx, 'min_runway_width_m'] = 30
        else:
            df.at[idx, 'min_runway_width_m'] = 23
    
    if pd.isna(row['allowed_surfaces']) or row['allowed_surfaces'] == '':
        # Jets need paved, small GA can use grass
        if row['fuel_unit'] == 'liters' and float(row['required_runway_m']) < 1000:
            df.at[idx, 'allowed_surfaces'] = 'ASPHALT;CONCRETE;GRASS'
        else:
            df.at[idx, 'allowed_surfaces'] = 'ASPHALT;CONCRETE'
    
    # Estimate weights if missing (rough approximations)
    if pd.isna(row['empty_weight_kg']) or row['empty_weight_kg'] == 0:
        # OEW ≈ 40-50% of MTOW for jets, 50-60% for turboprops/props
        max_range = float(row['max_range_km'])
        kg_per_km = float(row['kg_per_km'])
        
        # Rough MTOW estimate from fuel capacity and range
        max_fuel_kg = max_range * kg_per_km
        if 'B747' in row['aircraft_type'] or 'A380' in row['aircraft_type']:
            mtow_estimate = max_fuel_kg * 2.5  # Very large
            oew_estimate = mtow_estimate * 0.45
        elif 'B777' in row['aircraft_type'] or 'B787' in row['aircraft_type'] or 'A330' in row['aircraft_type'] or 'A350' in row['aircraft_type']:
            mtow_estimate = max_fuel_kg * 2.2
            oew_estimate = mtow_estimate * 0.47
        elif 'B737' in row['aircraft_type'] or 'A32' in row['aircraft_type']:
            mtow_estimate = max_fuel_kg * 2.0
            oew_estimate = mtow_estimate * 0.52
        elif row['fuel_unit'] == 'kg':
            mtow_estimate = max_fuel_kg * 1.8
            oew_estimate = mtow_estimate * 0.55
        else:
            mtow_estimate = max_fuel_kg * 1.5
            oew_estimate = mtow_estimate * 0.60
        
        df.at[idx, 'empty_weight_kg'] = int(oew_estimate)
        df.at[idx, 'max_weight_kg'] = int(mtow_estimate)

# Save updated specs
df.to_csv(specs_path, index=False)
print(f"Updated {len(df)} aircraft with new fields")
print(f"Saved to {specs_path}")
