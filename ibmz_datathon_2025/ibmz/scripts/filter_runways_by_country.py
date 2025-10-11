"""
Quick script to pre-filter runways.csv by country for faster emergency response.
Usage: python scripts/filter_runways_by_country.py IN
"""
import sys
import pandas as pd
from pathlib import Path

BASE = Path(__file__).parent.parent
airports = pd.read_csv(BASE / "data/airports.csv")
runways = pd.read_csv(BASE / "data/runways.csv")

country = sys.argv[1] if len(sys.argv) > 1 else "IN"

# Get airport idents for this country
country_airports = airports[airports["iso_country"] == country]["ident"].unique()
print(f"Found {len(country_airports)} airports in {country}")

# Filter runways
country_runways = runways[runways["airport_ident"].isin(country_airports)]
print(f"Found {len(country_runways)} runways")

# Save
out = BASE / f"data/runways_{country}.csv"
country_runways.to_csv(out, index=False)
print(f"Saved to {out}")
