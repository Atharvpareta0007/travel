"""
V9.2 Geographic Scaler
Dynamic geo mode determination based on area and characteristics
"""

def determine_geo_mode(geo_meta: dict) -> str:
    """
    Determine geographic processing mode based on area and characteristics.
    
    Args:
        geo_meta: Geographic metadata from geo_normalizer_v92
        
    Returns:
        Processing mode: "micro_city", "city", "region", "country"
    """
    area_km2 = geo_meta.get("area_km2", 100)
    diagonal_km = geo_meta.get("diagonal_km", 10)
    place_type = geo_meta.get("type", "city")
    
    # Primary determination by area
    if area_km2 < 150:
        mode = "micro_city"
    elif area_km2 < 2000:
        mode = "city"
    elif area_km2 < 25000:
        mode = "region"
    else:
        mode = "country"
    
    # Adjustments based on type and diagonal
    if place_type == "country" and area_km2 < 10000:
        # Small countries like Singapore, Luxembourg
        mode = "city"
    elif place_type == "city" and diagonal_km > 50:
        # Sprawling megacities
        mode = "region"
    elif place_type == "region" and area_km2 < 500:
        # Small regions
        mode = "city"
    
    print(f"=== V9.2 GEO MODE ===")
    print(f"Location: {geo_meta['name']}")
    print(f"Type: {place_type}")
    print(f"Area: {area_km2:,.1f} km²")
    print(f"Diagonal: {diagonal_km:,.1f} km")
    print(f"Mode: {mode}")
    print(f"====================")
    
    return mode

def get_fetch_strategy(geo_mode: str, days: int = 1) -> dict:
    """
    Get fetch strategy parameters for each geo mode.
    
    Args:
        geo_mode: Determined geographic mode
        days: Number of days for optimization
        
    Returns:
        Strategy parameters
    """
    strategies = {
        "micro_city": {
            "radius_km": 8,
            "max_radius_km": 12,
            "grid_cells": 1,
            "max_clusters": 1,
            "density_threshold": 50
        },
        "city": {
            "radius_km": 15,
            "max_radius_km": 20,
            "grid_cells": 1,
            "max_clusters": 1,
            "density_threshold": 100
        },
        "region": {
            # Dynamic grid cells based on days
            "radius_km": 25,
            "max_radius_km": 40,
            "grid_cells": min(max(days, 1), 3),  # Max 3 grid cells
            "max_clusters": min(days, 3),  # Max 3 clusters
            "density_threshold": 50
        },
        "country": {
            "radius_km": 30,
            "max_radius_km": 50,
            "grid_cells": 16,  # 4x4 grid
            "max_clusters": 12,
            "density_threshold": 300
        }
    }
    
    return strategies.get(geo_mode, strategies["city"])

def estimate_poi_expectations(geo_meta: dict, geo_mode: str) -> dict:
    """
    Estimate expected POI counts for planning.
    
    Args:
        geo_meta: Geographic metadata
        geo_mode: Determined geographic mode
        
    Returns:
        Expected POI ranges
    """
    area_km2 = geo_meta.get("area_km2", 100)
    place_type = geo_meta.get("type", "city")
    
    # Base expectations by type and area
    if geo_mode == "micro_city":
        expected_range = (20, 100)
    elif geo_mode == "city":
        expected_range = (100, 800)
    elif geo_mode == "region":
        expected_range = (500, 3000)
    elif geo_mode == "country":
        expected_range = (2000, 15000)
    else:
        expected_range = (100, 800)
    
    # Adjust for known high-density areas
    high_density_keywords = ["paris", "tokyo", "new york", "london", "delhi", "mumbai"]
    name_lower = geo_meta.get("name", "").lower()
    
    if any(keyword in name_lower for keyword in high_density_keywords):
        expected_range = (expected_range[0] * 2, expected_range[1] * 2)
    
    return {
        "min_expected": expected_range[0],
        "max_expected": expected_range[1],
        "target_per_day": max(4, expected_range[0] // 7)  # For 7-day planning
    }

# Test function
def test_geo_scaler():
    """Test geo scaler with various geographic metadata."""
    
    test_cases = [
        {"name": "Paris", "area_km2": 105, "diagonal_km": 12, "type": "city"},
        {"name": "Rajasthan", "area_km2": 342239, "diagonal_km": 800, "type": "region"},
        {"name": "France", "area_km2": 643801, "diagonal_km": 1200, "type": "country"},
        {"name": "Varanasi", "area_km2": 112, "diagonal_km": 8, "type": "city"},
        {"name": "Goa", "area_km2": 3902, "diagonal_km": 100, "type": "region"},
        {"name": "Small Town", "area_km2": 25, "diagonal_km": 5, "type": "city"},
        {"name": "Singapore", "area_km2": 728, "diagonal_km": 50, "type": "country"}
    ]
    
    print("🧪 Testing V9.2 Geographic Scaler")
    print("=" * 50)
    
    for geo_meta in test_cases:
        mode = determine_geo_mode(geo_meta)
        strategy = get_fetch_strategy(mode)
        expectations = estimate_poi_expectations(geo_meta, mode)
        
        print(f"📍 {geo_meta['name']}: {mode}")
        print(f"   Strategy: {strategy['radius_km']}km radius, {strategy['grid_cells']} cells")
        print(f"   Expected POIs: {expectations['min_expected']}-{expectations['max_expected']}")
        print()

if __name__ == "__main__":
    test_geo_scaler()
