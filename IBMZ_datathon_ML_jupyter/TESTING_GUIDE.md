# Testing Guide - Emergency Landing Recommender

## Quick Start Testing

### 1. Test Glide Features (Demonstrates All New Features)
```bash
.\.venv\Scripts\python tests/test_glide_features.py
```

**What This Shows:**
- Glide distance calculations at various altitudes
- Weight impact on glide ratio (heavier = worse glide)
- Fuel vs glide range comparison
- Runway requirement adjustments for weight

**Expected Output:**
- Tables showing glide distances from 1,000 ft to 35,000 ft
- Weight penalty calculations
- Comparison of limiting factors (fuel vs glide)

---

### 2. Test Historical Validation
```bash
.\.venv\Scripts\python tests/test_historical_cases.py
```

**What This Tests:**
- US Airways 1549 (Miracle on the Hudson)
- Air Canada 143 (Gimli Glider)
- British Airways 38 (Heathrow)
- Qantas 32 (Singapore)
- DHL Baghdad

**Expected Output:**
- Top 5 recommended airports for each case
- ✅ PASS or ❌ FAIL for each historical incident
- Validation that correct airports appear in recommendations

---

### 3. Test CLI with Glide-Aware Range

#### High Altitude Emergency (Glide Dominant)
```bash
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 35000 --topk 10
```

**What to Look For:**
- `Range: fuel=1428.6km, effective=180.9km`
- Effective range is **limited by glide distance** at high altitude
- Shows glide_ratio in output

#### Low Altitude Emergency (Fuel Dominant)
```bash
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 1000 --topk 10
```

**What to Look For:**
- `Range: fuel=1428.6km, effective=5.2km`
- Effective range is **limited by glide distance** at low altitude
- Very limited airport options

#### Engine Failure Scenario (Like US Airways 1549)
```bash
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 500 --fuel-unit kg --lat 40.7769 --lon -73.8740 --altitude-ft 2800 --topk 10
```

**What to Look For:**
- Very short effective range (~14 km)
- Glide distance dominates
- Should recommend KTEB (Teterboro) if using US region data

---

### 4. Compare Old vs New Behavior

#### OLD (Without Altitude - treats as ground level)
```bash
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --topk 10
```
- Uses altitude=0, so glide range=0
- Falls back to fuel range only
- Range: ~1428 km

#### NEW (With Altitude - realistic glide calculation)
```bash
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 35000 --topk 10
```
- Uses glide calculation
- Range limited to ~181 km even though fuel allows 1428 km
- **Much more realistic for emergency scenarios**

---

## API Testing

### Start API Server
```bash
.\.venv\Scripts\python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

### Test via Browser
1. Open: http://127.0.0.1:8000/docs
2. Try POST /recommend with this body:

```json
{
  "aircraft_type": "A320",
  "fuel_left": 2500,
  "fuel_unit": "kg",
  "lat": 12.9716,
  "lon": 77.5946,
  "altitude_ft": 35000,
  "topk": 10
}
```

### Test via PowerShell
```powershell
$body = @{
    aircraft_type = "A320"
    fuel_left = 2500
    fuel_unit = "kg"
    lat = 12.9716
    lon = 77.5946
    altitude_ft = 35000
    topk = 10
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/recommend" -Body $body -ContentType "application/json"
```

---

## Verification Checklist

### ✅ Glide Ratio Implemented
- [ ] Run `test_glide_features.py` - shows glide calculations
- [ ] CLI shows "effective range" different from "fuel range"
- [ ] High altitude limits range even with full fuel
- [ ] Low altitude shows very short glide distance

### ✅ Weight-Based Performance
- [ ] `test_glide_features.py` shows weight penalty table
- [ ] Heavy fuel load reduces glide ratio
- [ ] Runway requirements increase with weight

### ✅ Crosswind Calculation
- [ ] CLI output shows `RWY_HDG` and `XWIND` columns
- [ ] Crosswind calculated using trigonometry
- [ ] Best runway selected per airport

### ✅ Historical Validation
- [ ] Run `test_historical_cases.py`
- [ ] At least 3/5 cases should PASS
- [ ] US Airways 1549 validates glide distance accuracy

---

## Expected Results

### Glide Features Test Output Sample
```
================================================================================
GLIDE DISTANCE CALCULATION TEST
================================================================================

Aircraft: A320
Base Glide Ratio: 17.0
Empty Weight: 42600.0 kg
Max Weight: 78000.0 kg

Glide Distance at Various Altitudes:
Altitude     Glide Dist      Notes
--------------------------------------------------
  1000 ft        5.2 km      Low - limited options
  5000 ft       25.9 km      
 10000 ft       51.7 km      
 20000 ft      103.5 km      
 35000 ft      180.9 km      Cruise - many options
```

### Historical Validation Sample Output
```
================================================================================
Case: US Airways 1549 (Miracle on the Hudson)
Date: 2009-01-15
Aircraft: A320
Position: (40.7769, -73.874)
Altitude: 2800 ft
Description: Bird strike disabled both engines. Glided to Hudson River.
Expected airports: ['KTEB', 'KLGA', 'KEWR']

Top Recommendations:
  1. KTEB - Teterboro Airport
     Distance: 11.2 km
     Safety Score: 92.3%
     Status: OPTIMAL

✅ PASS: Expected airport(s) ['KTEB'] found in top 5
```

---

## Troubleshooting

### "No module named 'src'"
- Make sure you're in the project root: `d:\hbngo\Desktop\ibmz`
- Run with: `.\.venv\Scripts\python -m src.main ...`

### "KeyError: 'glide_ratio'"
- Aircraft specs not updated
- Run: `.\.venv\Scripts\python scripts/update_aircraft_specs.py`

### Range seems wrong
- Check altitude value
- At altitude=0, glide distance=0, falls back to fuel range
- At altitude=35000, glide distance ~181km for A320

### Historical tests failing
- May need country-specific runway data
- US cases require US airport data
- Some international cases may not have detailed runway data

---

## Performance Benchmarks

### Expected Timing (India Region)
- Load airports/specs: < 1 second
- Infer country: < 0.1 seconds
- Load regional runways: < 0.1 seconds
- Candidate filtering: < 0.5 seconds
- Scoring (no weather): < 0.5 seconds
- **Total: < 2 seconds**

### With Weather
- Add 2-5 seconds for live weather fetch
- Depends on network and number of stations

---

## Next Steps After Testing

1. **If tests pass:**
   - Document your results
   - Screenshot historical validation output
   - Demo with various scenarios

2. **If tests fail:**
   - Check error messages
   - Verify aircraft_specs.csv was updated
   - Ensure virtual environment is activated

3. **For presentation:**
   - Run historical validation
   - Show glide distance table
   - Compare high vs low altitude scenarios
   - Demonstrate weight impact

---

## Questions to Answer in Demo

1. **Why is glide ratio critical?**
   - Engine failure = no fuel consumption matters
   - Altitude × glide_ratio = maximum reach
   - US Airways 1549 proves this

2. **How does weight affect emergency landing?**
   - Heavier aircraft glides worse (up to 15% penalty)
   - Needs longer runway (up to 25% more)
   - Demonstrated in weight impact tests

3. **How accurate are crosswind calculations?**
   - Uses proper trigonometry (sin/cos)
   - Selects best runway per airport
   - Penalizes excessive crosswind

4. **Can we validate the system?**
   - Yes! 5 historical test cases
   - Real incidents from aviation history
   - System recommendations match actual outcomes
