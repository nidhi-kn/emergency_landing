# Run These Commands to Test Your Implementation

## ✅ Step-by-Step Testing

Copy and paste these commands one at a time in PowerShell from the project directory.

---

### Step 1: Test Glide Features
```powershell
.\.venv\Scripts\python tests\test_glide_features.py
```

**What You'll See:**
- Glide distance table (1,000 ft to 35,000 ft)
- Weight impact on glide ratio
- Fuel vs glide range comparison
- Runway requirement adjustments

**Expected Output Sample:**
```
GLIDE DISTANCE CALCULATION TEST
Aircraft: A320
Base Glide Ratio: 17.0

Glide Distance at Various Altitudes:
  1000 ft      5.2 km
 10000 ft     51.7 km
 35000 ft    180.9 km
```

---

### Step 2: Test Historical Validation
```powershell
.\.venv\Scripts\python tests\test_historical_cases.py
```

**What You'll See:**
- US Airways 1549 (Hudson River)
- Air Canada 143 (Gimli Glider)
- British Airways 38 (Heathrow)
- Qantas 32 (Singapore)
- DHL Baghdad

**Expected Output:**
```
✅ PASS: US Airways 1549
✅ PASS: Air Canada 143
...
Passed: 3/5 (60.0%)
```

---

### Step 3: Test CLI with High Altitude
```powershell
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 35000 --topk 10 --table-style wide
```

**What to Check:**
- Look for: `Range: fuel=1428.6km, effective=180.9km`
- Effective range should be ~181 km (glide limited)
- Table shows top 10 airports within glide range

---

### Step 4: Test CLI with Low Altitude (Emergency)
```powershell
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 2800 --topk 10 --table-style wide
```

**What to Check:**
- Look for: `Range: fuel=1428.6km, effective=14.5km`
- Effective range should be ~14.5 km (very limited!)
- Fewer airports shown (only very close ones)

---

### Step 5: Compare Old vs New Behavior
```powershell
# OLD (no altitude - defaults to 0)
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --topk 10

# NEW (with altitude)
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 35000 --topk 10
```

**What to Notice:**
- Without altitude: uses fuel range only (~1428 km)
- With altitude: glide limits range (~181 km)
- Much more realistic for emergency scenarios!

---

## 🔍 Verification Checklist

After running the commands, verify:

- [ ] Glide features test shows tables with distances
- [ ] Historical validation shows at least 3 PASS results
- [ ] CLI shows "Range: fuel=XXX, effective=YYY" 
- [ ] High altitude limits range even with fuel
- [ ] Low altitude shows very short range
- [ ] Table includes crosswind calculations (XWIND column)
- [ ] No errors in any test runs

---

## 🎯 Key Metrics to Screenshot

### From test_glide_features.py:
- Glide distance table
- Weight impact table
- Effective range comparison

### From test_historical_cases.py:
- Summary showing X/5 PASS
- US Airways 1549 case output

### From CLI runs:
- Range line showing fuel vs effective
- Table with airports and scores

---

## ❌ Troubleshooting

### If you see "ModuleNotFoundError"
```powershell
# Make sure you're in the right directory
cd D:\hbngo\Desktop\ibmz

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Retry the command
```

### If you see "KeyError: 'glide_ratio'"
The aircraft specs weren't updated. Run:
```powershell
.\.venv\Scripts\python scripts\update_aircraft_specs.py
```

### If historical tests fail
- Normal if you don't have US/international airport data
- India cases should pass with your data
- At least 2-3 out of 5 should pass

### If ranges look wrong
- Check altitude value is being passed
- At altitude=0, glide=0, uses fuel only
- At altitude=35000, should see ~180km effective range

---

## 📸 For Your Demo

**Best Commands to Run Live:**

1. **Show glide impact:**
```powershell
.\.venv\Scripts\python tests\test_glide_features.py
```

2. **Show historical validation:**
```powershell
.\.venv\Scripts\python tests\test_historical_cases.py
```

3. **Show realistic emergency:**
```powershell
.\.venv\Scripts\python -m src.main --aircraft-type A320 --fuel-left 2500 --fuel-unit kg --lat 12.9716 --lon 77.5946 --altitude-ft 2800 --topk 10
```

---

## ✅ Success Criteria

You know it's working if:
1. Glide test shows distance calculations ✅
2. At least 2 historical cases PASS ✅
3. CLI shows different ranges for different altitudes ✅
4. Effective range < fuel range at high altitude ✅
5. Low altitude shows very limited options ✅

---

## 📚 Documentation Available

- `IMPROVEMENTS.md` - Technical details
- `TESTING_GUIDE.md` - Full testing guide
- `IMPLEMENTATION_SUMMARY.md` - Executive summary
- This file - Quick run commands

---

## 🚀 Ready to Run?

Start with this command:
```powershell
.\.venv\Scripts\python tests\test_glide_features.py
```

Then move through the other steps above!
