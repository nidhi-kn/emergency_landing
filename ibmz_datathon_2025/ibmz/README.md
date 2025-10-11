# Emergency Landing Recommender (Backend only)

This project ranks the best airports for an emergency landing given your aircraft, remaining fuel, and current position.

It combines:
- Deterministic geospatial filtering for nearest airports within fuel-limited range
- Runway compatibility checks (length, surface, lighting) vs aircraft type
- Weather suitability from live METARs (simple ML classifier trained on historical METAR categories)
- A final ranking to output the top 10 airports with coordinates and distances

No frontend; CLI only.

## Quick Start

1) Create a Python virtual environment and install requirements:

```bash
pip install -r requirements.txt
```

2) Download airport data and place in `data/`:
- Airports (CSV): OurAirports airports.csv
- Runways (CSV): OurAirports runways.csv

If direct download is blocked in your environment, manually download from:
- Airports: https://ourairports.com/data/airports.csv
- Runways: https://ourairports.com/data/runways.csv

Alternatively, HDX Global Airports dataset can be used if it contains equivalent fields.

3) Aircraft specs:
- The repo includes `data/aircraft_specs.csv` with a few example types.
- Add/edit rows to match your fleet with fields: `aircraft_type,fuel_unit,unit_to_kg,kg_per_km,max_range_km,required_runway_m,max_crosswind_kts,night_ops_ok`.

4) Train the weather model (optional; a baseline is provided and auto-trained on first run if no model file exists):

```bash
python -m src.train_weather_model --days 14 --stations-limit 500
```

5) Run the recommender:

```bash
python -m src.main \
  --aircraft-type A320 \
  --fuel-left 2500 \
  --fuel-unit kg \
  --lat 12.9716 \
  --lon 77.5946 \
  --altitude-ft 35000 \
  --heading-deg 90 \
  --topk 10
```

Output: ranked list of airports with ICAO/IATA, name, coordinates, distance, and score breakdown.

## Data Notes
- Airports/runways: expected columns are based on OurAirports schema.
- Weather: live METAR via Aviation Weather Center Data API. Historical METARs via IEM for training.
- If live weather API is unavailable, the system will fall back to a rules-only ranking (distance + runway).

## Project Structure

```
.
├─ data/
│  ├─ airports.csv           # place from OurAirports
│  ├─ runways.csv            # place from OurAirports
│  ├─ aircraft_specs.csv     # editable aircraft performance & limits
│  └─ weather_model.pkl      # created after training
├─ src/
│  ├─ __init__.py
│  ├─ config.py
│  ├─ fuel.py
│  ├─ geo.py
│  ├─ loaders.py
│  ├─ runway.py
│  ├─ weather.py
│  ├─ ranker.py
│  ├─ main.py
│  └─ train_weather_model.py
└─ requirements.txt
```

## Disclaimers
- This is NOT certified for real-world aviation use. For training and research only.
- Aircraft performance and minima vary by configuration; update specs accordingly.
- Weather model is simplified; always verify with authoritative sources.
