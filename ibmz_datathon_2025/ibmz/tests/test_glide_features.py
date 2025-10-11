"""
Test script to demonstrate glide ratio and weight-based features.
Shows the difference between fuel-only range and glide-aware range.
"""
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.fuel import (
    get_aircraft, 
    fuel_limited_range_km,
    calculate_glide_distance,
    calculate_effective_range,
    adjust_glide_ratio_for_weight,
    adjust_runway_requirement
)

def test_glide_calculation():
    """Test glide distance calculations at various altitudes."""
    print("="*80)
    print("GLIDE DISTANCE CALCULATION TEST")
    print("="*80)
    
    # Get A320 specs
    ac = get_aircraft("A320")
    print(f"\nAircraft: {ac.aircraft_type}")
    print(f"Base Glide Ratio: {ac.glide_ratio}")
    print(f"Empty Weight: {ac.empty_weight_kg} kg")
    print(f"Max Weight: {ac.max_weight_kg} kg")
    
    # Test at various altitudes
    altitudes = [1000, 5000, 10000, 20000, 35000]
    print(f"\nGlide Distance at Various Altitudes:")
    print(f"{'Altitude':<12} {'Glide Dist':<15} {'Notes'}")
    print("-"*50)
    
    for alt_ft in altitudes:
        glide_km = calculate_glide_distance(alt_ft, ac.glide_ratio)
        alt_m = alt_ft * 0.3048
        notes = ""
        if alt_ft < 2000:
            notes = "Low - limited options"
        elif alt_ft > 30000:
            notes = "Cruise - many options"
        print(f"{alt_ft:>6} ft    {glide_km:>6.1f} km      {notes}")


def test_weight_impact():
    """Test how weight affects glide ratio."""
    print("\n" + "="*80)
    print("WEIGHT IMPACT ON GLIDE RATIO")
    print("="*80)
    
    ac = get_aircraft("A320")
    print(f"\nBase Glide Ratio: {ac.glide_ratio}")
    print(f"Empty Weight: {ac.empty_weight_kg} kg")
    print(f"Max Weight: {ac.max_weight_kg} kg")
    
    # Test with different fuel loads
    fuel_loads = [
        (500, "Nearly empty"),
        (5000, "Low fuel"),
        (10000, "Medium fuel"),
        (15000, "High fuel"),
        (20000, "Very high fuel"),
    ]
    
    print(f"\n{'Fuel (kg)':<12} {'Total Weight':<15} {'Weight %':<12} {'Adj. Glide':<12} {'Penalty'}")
    print("-"*70)
    
    for fuel_kg, desc in fuel_loads:
        total_weight = ac.empty_weight_kg + fuel_kg
        weight_pct = (total_weight / ac.max_weight_kg) * 100
        adj_glide = adjust_glide_ratio_for_weight(
            ac.glide_ratio, fuel_kg, ac.empty_weight_kg, ac.max_weight_kg
        )
        penalty_pct = ((ac.glide_ratio - adj_glide) / ac.glide_ratio) * 100
        
        print(f"{fuel_kg:<12} {total_weight:<15.0f} {weight_pct:<11.1f}% {adj_glide:<11.2f}  {penalty_pct:>5.1f}% ({desc})")


def test_effective_range():
    """Test effective range calculation (fuel vs glide)."""
    print("\n" + "="*80)
    print("EFFECTIVE RANGE: FUEL vs GLIDE")
    print("="*80)
    
    ac = get_aircraft("A320")
    
    # Scenario: Engine failure at different altitudes
    scenarios = [
        (2500, 2800, "US Airways 1549 scenario"),
        (2500, 10000, "Medium altitude emergency"),
        (2500, 35000, "Cruise altitude emergency"),
        (500, 35000, "Fuel emergency at cruise"),
        (10000, 5000, "Descent with fuel"),
    ]
    
    print(f"\n{'Fuel (kg)':<10} {'Alt (ft)':<10} {'Fuel Range':<13} {'Glide Range':<13} {'Effective':<13} {'Limiting':<10} Scenario")
    print("-"*100)
    
    for fuel_kg, alt_ft, scenario in scenarios:
        fuel_range = fuel_limited_range_km(ac, fuel_kg, "kg")
        glide_range = calculate_glide_distance(alt_ft, ac.glide_ratio)
        eff_range = calculate_effective_range(ac, fuel_kg, alt_ft, "kg")
        
        if eff_range <= glide_range and alt_ft >= 1000:
            limiting = "FUEL"
        elif alt_ft >= 1000:
            limiting = "GLIDE"
        else:
            limiting = "LOW ALT"
        
        print(f"{fuel_kg:<10} {alt_ft:<10} {fuel_range:<12.1f}  {glide_range:<12.1f}  {eff_range:<12.1f}  {limiting:<10} {scenario}")


def test_runway_adjustment():
    """Test runway requirement adjustment for weight."""
    print("\n" + "="*80)
    print("RUNWAY REQUIREMENT ADJUSTMENT FOR WEIGHT")
    print("="*80)
    
    ac = get_aircraft("A320")
    print(f"\nBase Runway Requirement: {ac.required_runway_m} m")
    print(f"Empty Weight: {ac.empty_weight_kg} kg")
    
    # Test with different fuel loads
    fuel_loads = [500, 5000, 10000, 15000, 20000]
    
    print(f"\n{'Fuel (kg)':<12} {'Total Weight':<15} {'Required Runway':<18} {'Increase'}")
    print("-"*60)
    
    for fuel_kg in fuel_loads:
        total_weight = ac.empty_weight_kg + fuel_kg
        adj_runway = adjust_runway_requirement(ac.required_runway_m, fuel_kg, ac.empty_weight_kg)
        increase_m = adj_runway - ac.required_runway_m
        increase_pct = (increase_m / ac.required_runway_m) * 100
        
        print(f"{fuel_kg:<12} {total_weight:<15.0f} {adj_runway:<17.0f}m  +{increase_m:.0f}m ({increase_pct:.1f}%)")


def run_all_tests():
    """Run all feature tests."""
    test_glide_calculation()
    test_weight_impact()
    test_effective_range()
    test_runway_adjustment()
    
    print("\n" + "="*80)
    print("ALL TESTS COMPLETED")
    print("="*80)
    print("\nKey Findings:")
    print("1. Glide ratio is CRITICAL for emergency scenarios")
    print("2. At 35,000 ft, A320 can glide ~180 km even with no fuel")
    print("3. Heavier aircraft (more fuel) has reduced glide performance")
    print("4. Weight significantly impacts required runway length")
    print("5. System now uses MIN(fuel_range, glide_range) for realistic recommendations")


if __name__ == "__main__":
    run_all_tests()
