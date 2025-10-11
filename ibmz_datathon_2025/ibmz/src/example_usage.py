"""
Example usage of get_emergency_landing_recommendations function.
This shows how to import and use the function from another Python file.
"""

from main import get_emergency_landing_recommendations

# Example 1: Basic usage
print("=" * 60)
print("Example 1: Basic Usage")
print("=" * 60)

result = get_emergency_landing_recommendations(
    aircraft_type="A320",
    fuel_left=2000,
    latitude=28.5562,
    longitude=77.1000,
    fuel_unit="kg",
    altitude_ft=0.0,
    topk=5,
    verbose=True
)

# Access the results
print(f"\nAircraft Type: {result['aircraft']['type']}")
print(f"Fuel Range: {result['range']['fuel_only_km']:.1f} km")
print(f"Effective Range: {result['range']['effective_km']:.1f} km")
print(f"\nFound {len(result['airports'])} airports:")

for airport in result['airports']:
    print(f"\n  {airport['rank']}. {airport['name']} ({airport['ident']})")
    print(f"     Distance: {airport['distance_km']:.1f} km")
    print(f"     Runway: {airport['runway']['length_m']:.0f}m")
    print(f"     Safety Score: {airport['scores']['safety_percent']:.1f}%")

