import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_PATH = DATA_DIR / "weather_model.pkl"

# Data file paths (user must place OurAirports CSVs)
AIRPORTS_CSV = DATA_DIR / "airports.csv"
RUNWAYS_CSV = DATA_DIR / "runways.csv"
AIRCRAFT_SPECS_CSV = DATA_DIR / "aircraft_specs.csv"

# External APIs
# Aviation Weather Center Data API
AWC_BASE = "https://aviationweather.gov/api/data"

# IEM METAR historical (optional for training)
IEM_METAR_BASE = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"

# Defaults
TOPK_DEFAULT = 10
MAX_CANDIDATES = 2000  # safety cap for candidate airports before filtering
MIN_RUNWAY_WIDTH_M = 18  # conservative default if missing

# Scoring weights
W_DISTANCE = 0.35
W_RUNWAY = 0.35
W_WEATHER = 0.30

# Timeouts
HTTP_TIMEOUT = 15
WEATHER_TIMEOUT = 3  # seconds, used for live weather fallbacks like Open-Meteo

# Performance knobs
WEATHER_MAX_STATIONS = 15  # cap number of airports to fetch live weather for per run
WEATHER_CONCURRENCY = 12   # parallel requests for Open-Meteo fallback

# Default behavior
WEATHER_ENABLED_DEFAULT = False  # disable weather by default for speed

# Random seed
RANDOM_STATE = 42
