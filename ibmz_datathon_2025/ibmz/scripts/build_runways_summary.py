"""
Build a precomputed runway summary for a given country code for ultra-fast runtime.
Usage:
  python scripts/build_runways_summary.py IN
This will read data/runways_IN.csv if present; otherwise fallback to filtering data/runways.csv
by airports in data/airports.csv for that country. The output will be written to
  data/runways_summary_IN.csv
with columns: airport_ident,max_runway_m,max_width_m,any_lighted,surface_pref,runway_headings
"""
import sys
from pathlib import Path
import pandas as pd

# import project modules
from src import config
from src.loaders import load_airports
from src.runway import summarize_runways


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/build_runways_summary.py <COUNTRY_CODE>")
        sys.exit(2)
    cc = sys.argv[1].upper()

    airports = load_airports()

    # Prefer pre-filtered country runways file
    runways_path = config.DATA_DIR / f"runways_{cc}.csv"
    global_runways_path = config.RUNWAYS_CSV

    if runways_path.exists():
        runways = pd.read_csv(runways_path)
    else:
        # Filter from global using airport idents for the country
        idents = airports[airports["iso_country"] == cc]["ident"].unique().tolist()
        runways = pd.read_csv(global_runways_path)
        runways = runways[runways["airport_ident"].isin(idents)].copy()

    summary = summarize_runways(runways)
    out = config.DATA_DIR / f"runways_summary_{cc}.csv"
    summary.to_csv(out, index=False)
    print(f"Wrote {len(summary)} rows to {out}")


if __name__ == "__main__":
    main()
