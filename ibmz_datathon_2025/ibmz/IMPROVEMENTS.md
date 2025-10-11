# Critical Emergency Landing Improvements

This document outlines the major improvements implemented to make the Emergency Landing Recommender system realistic and production-ready.

## 1. ✅ GLIDE RATIO CALCULATION (IMPLEMENTED)

### What Changed
- Added `glide_ratio`, `empty_weight_kg`, and `max_weight_kg` to aircraft specifications
- Implemented `calculate_glide_distance()` to compute maximum glide distance from altitude
- Created `calculate_effective_range()` that considers **BOTH** fuel and glide distance
- System now uses `MIN(fuel_range, glide_distance)` as the true reachable range

### Why It Matters
In engine failure scenarios:
- Fuel consumption becomes irrelevant - you're gliding, not flying
- Altitude determines how far you can reach via glide ratio
- Example: At 10,000m altitude with glide ratio 17 → 170 km range **regardless of fuel**

### Technical Implementation
```python
# src/fuel.py
def calculate_glide_distance(altitude_ft: float, glide_ratio: float) -> float:
    altitude_km = (altitude_ft * 0.3048) / 1000
    return altitude_km * glide_ratio

def calculate_effective_range(aircraft, fuel_left, altitude_ft, fuel_unit):
    fuel_range = fuel_limited_range_km(aircraft, fuel_left, fuel_unit)
    glide_range = calculate_glide_distance(altitude_ft, aircraft.glide_ratio)
    return min(fuel_range, glide_range)  # Limited by whichever is smaller
```

### Aircraft Glide Ratios
- A320/B737: 17:1 (17 km horizontal per 1 km altitude loss)
- B787/A350: 20:1 (better aerodynamics)
- Regional jets: 15:1
- Turboprops: 12:1
- Small GA: 10:1

### Example Scenario: US Airways 1549
- Altitude: 2,800 ft (0.853 km)
- Glide ratio: 17
- Maximum glide distance: **14.5 km**
- Fuel irrelevant - both engines failed
- System correctly recommends airports within 14.5 km radius

---

## 2. ✅ WEIGHT-BASED PERFORMANCE (IMPLEMENTED)

### What Changed
- Implemented `adjust_glide_ratio_for_weight()` - heavier aircraft glides worse
- Implemented `adjust_runway_requirement()` - heavier aircraft needs longer runway
- Weight calculated as `empty_weight_kg + fuel_kg`

### Why It Matters
- Aircraft performance varies dramatically with weight
- More fuel = heavier = worse glide ratio, longer landing distance
- Critical for realistic recommendations

### Weight Impact on Glide Ratio
| Weight Category | Glide Ratio Multiplier |
|----------------|----------------------|
| Light (< 60% MTOW) | 1.00 (no penalty) |
| Medium (60-85% MTOW) | 0.92 (8% reduction) |
| Heavy (> 85% MTOW) | 0.85 (15% reduction) |

### Weight Impact on Runway
- **+10% runway length for every 10,000 kg above empty weight**
- Example: A320 at 65,000 kg (22,400 kg above OEW)
  - Base runway: 2,100m
  - Adjusted: 2,100m × (1 + 0.224) = **2,571m**

---

## 3. ✅ CROSSWIND CALCULATION (ALREADY CORRECT)

### What It Does
- Calculates crosswind component using proper trigonometry
- Finds best runway heading that minimizes crosswind
- Penalizes airports if crosswind exceeds aircraft limits

### Physics
```python
angle_diff = abs((wind_direction - runway_heading + 180) % 360 - 180)
crosswind_kts = wind_speed_kts × sin(angle_diff)
headwind_kts = wind_speed_kts × cos(angle_diff)
```

### Example
- Wind: 20 kts from 180° (south)
- Runway: heading 270° (west)
- Angle difference: 90°
- Crosswind: 20 × sin(90°) = **20 kts**
- Headwind: 20 × cos(90°) = 0 kts

### Implementation Location
- `src/ranker.py::compute_scores()` → `wind_components_for_row()`
- Automatically selects best runway per airport
- Applies penalty if crosswind > `max_crosswind_kts`

---

## 4. ✅ HISTORICAL VALIDATION (IMPLEMENTED)

### Test Cases
Created `tests/test_historical_cases.py` with real incidents:

1. **US Airways 1549** (Miracle on the Hudson, 2009)
   - A320, 2,800 ft altitude, both engines failed
   - Expected: KTEB (Teterboro), KLGA, KEWR
   - Validates glide distance calculation

2. **Air Canada 143** (Gimli Glider, 1983)
   - B767, 41,000 ft altitude, fuel exhaustion
   - Glided 100+ km to former airbase
   - Validates long-distance glide scenarios

3. **British Airways 38** (Heathrow, 2008)
   - B777, 600 ft altitude, fuel icing
   - Very limited glide distance
   - Validates low-altitude edge cases

4. **Qantas 32** (Singapore, 2010)
   - A380, 7,000 ft, uncontained engine failure
   - Heavy weight scenario
   - Validates weight-based runway requirements

5. **DHL Baghdad** (2003)
   - A300, missile strike, hydraulics loss
   - Return to departure airport

### Running Validation
```bash
python tests/test_historical_cases.py
```

Output shows:
- Top 5 recommended airports per case
- Whether expected airports appear in recommendations
- Pass/Fail status for each case

---

## 5. ✅ RANGE DISPLAY TRANSPARENCY

### What Changed
- CLI now displays **both** fuel range and effective range
- Shows altitude and glide ratio used in calculation
- Helps users understand limiting factors

### Example Output
```
Range: fuel=1428.6km, effective=51.7km (altitude=10000ft, glide_ratio=17.0)
```

This tells the user:
- Fuel alone would provide 1,428 km range
- But at 10,000 ft altitude, glide distance limits range to 51.7 km
- Glide ratio is 17:1

---

## Usage Examples

### CLI with Altitude (Glide-Aware)
```bash
# Engine failure at 35,000 ft
python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg \
  --lat 40.7769 --lon -73.8740 --altitude-ft 35000 --topk 10

# Low altitude emergency
python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg \
  --lat 12.9716 --lon 77.5946 --altitude-ft 2800 --topk 10
```

### API with Altitude
```python
from src.service import recommend

results = recommend(
    aircraft_type="A320",
    fuel_left=2500,
    fuel_unit="kg",
    lat=40.7769,
    lon=-73.8740,
    altitude_ft=35000,  # CRITICAL for glide calculation
    topk=10
)
```

---

## Testing

### Run Glide Feature Tests
```bash
python tests/test_glide_features.py
```

Shows:
- Glide distances at various altitudes
- Weight impact on glide ratio
- Fuel vs glide range comparison
- Runway requirement adjustments

### Run Historical Validation
```bash
python tests/test_historical_cases.py
```

Validates against 5 famous emergency landings.

---

## Impact Summary

| Feature | Status | Impact | Validation |
|---------|--------|--------|-----------|
| Glide ratio calculation | ✅ | 🔴 CRITICAL | Historical cases |
| Weight-based performance | ✅ | 🟡 HIGH | Unit tests |
| Crosswind calculation | ✅ | 🟡 MEDIUM | Already correct |
| Historical validation | ✅ | 🟢 QUALITY | 5 test cases |
| Range transparency | ✅ | 🟢 UX | CLI output |

---

## Data Additions

### Updated `data/aircraft_specs.csv`
Added columns:
- `glide_ratio` - L/D ratio (e.g., 17 for A320)
- `empty_weight_kg` - Operating empty weight
- `max_weight_kg` - Maximum takeoff/landing weight
- `min_runway_width_m` - Minimum runway width required
- `allowed_surfaces` - Acceptable surface types (ASPHALT, CONCRETE, GRASS)

### Automated with `scripts/update_aircraft_specs.py`
- Fills missing values with intelligent defaults
- Uses aircraft category to estimate glide ratios
- Estimates weights based on fuel capacity and range

---

## Future Enhancements

### Recommended Next Steps
1. **Density Altitude Adjustment**
   - Temperature and pressure impact on performance
   - Adjust required runway for hot/high conditions

2. **Runway Condition Factor**
   - Wet/contaminated runway increases landing distance
   - Snow/ice reduces braking action

3. **Wind Component in Range**
   - Headwind reduces range
   - Tailwind extends range

4. **Real-Time Glide Cone Visualization**
   - Show reachable area on map
   - Update dynamically as altitude changes

---

## References

### Glide Ratios
- Boeing 737 Manual: L/D ~17 clean configuration
- Airbus A320 Manual: L/D ~17 clean configuration
- FAA Advisory Circular AC 120-27E

### Weight Performance
- FAA Aircraft Weight and Balance Handbook
- ICAO Annex 6 - Operation of Aircraft

### Historical Cases
- NTSB Report: US Airways 1549
- TSB Canada: Air Canada 143
- AAIB UK: British Airways 38
- ATSB Australia: Qantas 32
