"""
Historical Emergency Landing Validation

Tests the recommender system against famous real-world emergency landings.
Validates that the system would have recommended correct airports.
"""
from __future__ import annotations
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.service import recommend

# Historical emergency landing cases
HISTORICAL_EMERGENCIES = [
    {
        'name': 'US Airways 1549 (Miracle on the Hudson)',
        'date': '2009-01-15',
        'aircraft': 'A320',
        'position': (40.7769, -73.8740),  # Shortly after LaGuardia departure
        'altitude_ft': 2800,  # After bird strike, rapidly descending
        'fuel_kg': 15000,  # Estimated
        'actual_landing': 'Hudson River',
        'optimal_airports': ['KTEB', 'KLGA', 'KEWR'],  # Teterboro, LaGuardia, Newark
        'description': 'Bird strike disabled both engines. Glided to Hudson River.',
        'notes': 'With 2800ft altitude and glide ratio ~17, max glide ~14km. KTEB was best option.'
    },
    {
        'name': 'Air Canada 143 (Gimli Glider)',
        'date': '1983-07-23',
        'aircraft': 'B767-300F',  # Using B767 as proxy
        'position': (50.6331, -94.3717),  # Near Red Lake, Ontario
        'altitude_ft': 41000,  # Cruising altitude when fuel ran out
        'fuel_kg': 0,  # Fuel exhaustion
        'actual_landing': 'Gimli Industrial Park Airport (former RCAF)',
        'optimal_airports': ['CYWG'],  # Winnipeg
        'description': 'Fuel miscalculation led to complete fuel exhaustion. Glided 100+ km.',
        'notes': 'At 41000ft with glide ratio ~20, could reach ~250km. Demonstrated importance of glide distance.'
    },
    {
        'name': 'British Airways 38 (Heathrow)',
        'date': '2008-01-17',
        'aircraft': 'B777F',  # Using B777F as proxy for B777-200ER
        'position': (51.4700, -0.4543),  # On final approach to Heathrow
        'altitude_ft': 600,  # Very low on approach
        'fuel_kg': 10000,  # Fuel ice issue, not empty
        'actual_landing': 'EGLL (short of runway 27L)',
        'optimal_airports': ['EGLL'],  # Heathrow
        'description': 'Fuel icing caused thrust loss on final approach.',
        'notes': 'At 600ft, glide distance very limited (~3km). Made it just short of runway.'
    },
    {
        'name': 'Qantas 32 (Singapore)',
        'date': '2010-11-04',
        'aircraft': 'A380-800',
        'position': (1.4300, 103.6700),  # Near Singapore after takeoff
        'altitude_ft': 7000,  # After uncontained engine failure
        'fuel_kg': 100000,  # Heavy, just departed
        'actual_landing': 'WSSS',  # Changi Airport
        'optimal_airports': ['WSSS'],  # Singapore Changi
        'description': 'Uncontained engine failure damaged wing/systems. Returned to Changi.',
        'notes': 'Controlled emergency with power. System should prioritize large airports for heavy aircraft.'
    },
    {
        'name': 'DHL Baghdad (2003)',
        'date': '2003-11-22',
        'aircraft': 'A300',  # Using A330 as proxy
        'position': (33.2625, 44.2347),  # Near Baghdad after takeoff
        'altitude_ft': 8000,  # After missile hit
        'fuel_kg': 20000,
        'actual_landing': 'ORBI',  # Baghdad International
        'optimal_airports': ['ORBI'],
        'description': 'Missile strike caused hydraulics loss. Landed using differential thrust.',
        'notes': 'Returned to departure airport despite damage.'
    },
]


def validate_recommendation(case: dict, verbose: bool = True) -> dict:
    """
    Test a historical case and return validation results.
    
    Returns:
        dict: Validation results including top recommendations and match status
    """
    if verbose:
        print(f"\n{'='*80}")
        print(f"Case: {case['name']}")
        print(f"Date: {case['date']}")
        print(f"Aircraft: {case['aircraft']}")
        print(f"Position: {case['position']}")
        print(f"Altitude: {case['altitude_ft']} ft")
        print(f"Description: {case['description']}")
        print(f"Notes: {case['notes']}")
        print(f"Expected airports: {case['optimal_airports']}")
        print(f"Actual landing: {case['actual_landing']}")
    
    try:
        # Get recommendations
        lat, lon = case['position']
        recommendations = recommend(
            aircraft_type=case['aircraft'],
            fuel_left=case['fuel_kg'],
            fuel_unit='kg',
            lat=lat,
            lon=lon,
            altitude_ft=case['altitude_ft'],
            topk=10,
            weather=False,  # Historical data, no live weather
        )
        
        if verbose:
            print(f"\nTop Recommendations:")
            for i, rec in enumerate(recommendations[:5], 1):
                print(f"  {i}. {rec.get('ident', 'N/A')} - {rec.get('name', 'N/A')}")
                print(f"     Distance: {rec.get('distance_km', 0):.1f} km")
                print(f"     Safety Score: {rec.get('safety_score_pct', 0):.1f}%")
                print(f"     Status: {rec.get('status', 'N/A')}")
        
        # Check if expected airports are in top recommendations
        top_5_idents = [r.get('ident', '').upper() for r in recommendations[:5]]
        matches = [apt for apt in case['optimal_airports'] if apt.upper() in top_5_idents]
        
        result = {
            'case_name': case['name'],
            'recommendations': recommendations,
            'top_5_idents': top_5_idents,
            'expected_airports': case['optimal_airports'],
            'matches': matches,
            'success': len(matches) > 0,
        }
        
        if verbose:
            if result['success']:
                print(f"\n✅ PASS: Expected airport(s) {matches} found in top 5")
            else:
                print(f"\n❌ FAIL: None of expected airports {case['optimal_airports']} in top 5")
                print(f"   Got: {top_5_idents}")
        
        return result
        
    except Exception as e:
        if verbose:
            print(f"\n❌ ERROR: {e}")
        return {
            'case_name': case['name'],
            'error': str(e),
            'success': False,
        }


def run_all_validations():
    """Run all historical validation cases and print summary."""
    print("="*80)
    print("HISTORICAL EMERGENCY LANDING VALIDATION")
    print("Testing recommender against famous real-world incidents")
    print("="*80)
    
    results = []
    for case in HISTORICAL_EMERGENCIES:
        result = validate_recommendation(case, verbose=True)
        results.append(result)
    
    # Summary
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    passed = sum(1 for r in results if r.get('success', False))
    total = len(results)
    print(f"Passed: {passed}/{total} ({100*passed/total:.1f}%)")
    
    for r in results:
        status = "✅ PASS" if r.get('success') else "❌ FAIL"
        print(f"{status}: {r['case_name']}")
    
    return results


if __name__ == "__main__":
    run_all_validations()
