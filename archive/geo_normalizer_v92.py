"""
V9.2 Geographic Normalizer
Universal geographic input normalization for any city/state/region/country
"""

import math
from typing import Dict, Tuple, Optional
from services.resilience_layer_v921 import get_resilient_nominatim, get_fallback_geodata

# Mega cities (population > 10M)
MEGA_CITIES = {
    'new york', 'tokyo', 'mexico city', 'beijing', 'sao paulo',
    'mumbai', 'delhi', 'shanghai', 'cairo', 'bangkok',
    'kolkata', 'manila', 'lagos', 'rio de janeiro',
    'guangzhou', 'los angeles', 'moscow', 'kinshasa',
    'tianjin', 'shenzhen', 'jakarta', 'london'
}

def calculate_bbox_area(bbox: Tuple[float, float, float, float]) -> float:
    """Calculate approximate area of bounding box (width * height)."""
    min_lat, max_lat, min_lon, max_lon = bbox
    
    # height_km (latitude)
    height_km = (max_lat - min_lat) * 111.0
    
    # width_km (longitude)
    avg_lat = (min_lat + max_lat) / 2.0
    width_km = (max_lon - min_lon) * 111.0 * math.cos(math.radians(avg_lat))
    
    return width_km * height_km

def calculate_bbox_diagonal(bbox: Tuple[float, float, float, float]) -> float:
    """Calculate diagonal distance of bounding box in km."""
    min_lat, min_lon, max_lat, max_lon = bbox
    
    # Approximate distances
    lat_diff = max_lat - min_lat
    lon_diff = max_lon - min_lon
    
    lat_km = lat_diff * 111
    avg_lat = (min_lat + max_lat) / 2
    lon_km = lon_diff * 111 * math.cos(math.radians(avg_lat))
    
    return math.sqrt(lat_km**2 + lon_km**2)

def normalize_geographic_input(query_string: str) -> Dict:
    """
    Normalize any geographic input to standardized metadata.
    
    Args:
        query_string: Any geographic query (city, state, region, country)
        
    Returns:
        Standardized geographic metadata
    """
    geo_data = None  # Initialize before use
    
    try:
        # Normalize query
        query = query_string.strip()
        
        # Try Nominatim first
        from services.resilience_layer_v921 import get_resilient_nominatim
        result = get_resilient_nominatim(query)
        
        if result:
            # Extract geographic information
            lat = float(result["lat"])
            lon = float(result["lon"])
            display_name = result.get("display_name", query)
            
            # Determine place type
            place_type = result.get("type", "city")
            if place_type in ["administrative", "political"]:
                place_type = "city"
            
            # Calculate bounding box
            bbox = result.get("boundingbox")
            if bbox:
                bbox = [float(bbox[0]), float(bbox[2]), float(bbox[1]), float(bbox[3])]
            else:
                # Default bbox around point
                default_radius = 0.1  # ~10km
                bbox = [lat - default_radius, lat + default_radius, lon - default_radius, lon + default_radius]
            
            # Calculate area and diagonal
            area_km2 = calculate_bbox_area(bbox)
            diagonal_km = calculate_bbox_diagonal(bbox)
            
            # Clamp area for cities
            if place_type == "city" and area_km2 > 300:
                area_km2 = 300
                diagonal_km = math.sqrt(area_km2) * 2  # Recalculate diagonal
                print(f"=== AREA CLAMPING ===")
                print(f"Original area exceeded 300 km²")
                print(f"Clamped area: {area_km2:.1f} km²")
                print(f"Clamped diagonal: {diagonal_km:.1f} km")
                print(f"===================")
            
            geo_data = {
                "name": display_name,
                "type": place_type,  # Use the determined place_type directly
                "center": (lat, lon),
                "bbox": bbox,
                "area_km2": area_km2,
                "diagonal_km": diagonal_km,
                "raw_result": result  # For debugging
            }
            
            # Mega city override (Paris removed - should use city mode)
            query_lower = query_string.lower()
            if query_lower in MEGA_CITIES:
                geo_data["type"] = "mega_city"
                geo_data["area_km2"] = 2000  # Larger area
                geo_data["diagonal_km"] = 50   # Wider radius
                print(f"🏙️ MEGA CITY OVERRIDE: {query_string} → mega_city")
            
            return geo_data
        
        # If Nominatim fails, try fallback
        print(f"❌ Nominatim failed for '{query_string}', trying fallback")
        
    except Exception as e:
        print(f"❌ Geo normalizer failed for '{query_string}': {e}")
    
    # Fallback handling
    if not geo_data:
        print(f"🔄 Using fallback detection for: {query_string}")
        fallback_data = get_fallback_geodata(query_string)
        geo_data = fallback_to_geo_meta(fallback_data, query_string)
    
    return geo_data

def fallback_to_geo_meta(fallback_data: Dict, query_string: str) -> Dict:
    """Convert fallback data to geo_meta format"""
    return {
        "name": fallback_data.get("name", query_string),
        "type": fallback_data.get("type", "city"),
        "center": (fallback_data.get("lat", 0.0), fallback_data.get("lon", 0.0)),
        "bbox": (
            fallback_data.get("lat", 0.0) - 0.05,
            fallback_data.get("lat", 0.0) + 0.05,
            fallback_data.get("lon", 0.0) - 0.05,
            fallback_data.get("lon", 0.0) + 0.05
        ),
        "area_km2": fallback_data.get("area_km2", 100),
        "diagonal_km": fallback_data.get("diagonal_km", 10),
        "raw_result": fallback_data
    }

def fallback_to_geo_meta(fallback_data: Dict, query_string: str) -> Dict:
    """Convert fallback data to geo_meta format."""
    
    center = fallback_data.get("center", (25.0, 82.0))
    
    # Create small bbox around center
    lat, lon = center
    bbox = (lat - 0.05, lat + 0.05, lon - 0.05, lon + 0.05)
    
    # Calculate metrics
    area_km2 = fallback_data.get("area_km2", 100)
    diagonal_km = fallback_data.get("diagonal_km", 10)
    
    if diagonal_km == 0 and area_km2 > 0:
        # Estimate diagonal from area
        diagonal_km = math.sqrt(area_km2) * 2
    
    geo_meta = {
        "name": fallback_data.get("display_name", query_string),
        "type": fallback_data.get("type", "city"),
        "center": center,
        "bbox": bbox,
        "area_km2": area_km2,
        "diagonal_km": diagonal_km,
        "raw_result": fallback_data
    }
    
    print(f"=== V9.2 GEO NORMALIZER ===")
    print(f"Query: {query_string}")
    print(f"Resolved: {geo_meta['name']}")
    print(f"Type: {geo_meta['type']}")
    print(f"Area: {geo_meta['area_km2']:,.1f} km²")
    print(f"Diagonal: {geo_meta['diagonal_km']:,.1f} km")
    print(f"==========================")
    
    return geo_meta

def normalize_type(raw_type):
    """Normalize raw geographic type to standard categories."""
    mapping = {
        "country": "country",
        "state": "region",
        "province": "region",
        "region": "region",
        "city": "city",
        "town": "city",
        "municipality": "city",
        "village": "city",
    }
    return mapping.get(raw_type, "city")

def determine_place_type(result: Dict) -> str:
    """Determine place type from Nominatim result."""
    
    # Check explicit type with proper extraction
    geo_type = result.get("addresstype") or result.get("type")
    address = result.get("address", {})
    extratags = result.get("extratags", {})
    
    # Normalize the type
    normalized_type = normalize_type(geo_type)
    
    print(f"=== GEO TYPE FIX ===")
    print(f"Raw addresstype: {geo_type}")
    print(f"Normalized type: {normalized_type}")
    print(f"Country code: {address.get('country_code')}")
    print(f"State: {address.get('state')}")
    print(f"City: {address.get('city')}")
    print(f"====================")
    
    # Country detection - ONLY if explicit country or country_code AND no city/state
    if normalized_type == "country" or (address.get("country_code") and not address.get("city") and not address.get("state")):
        return "country"
    
    # FIX 1: Major city override - correct misclassification
    location_name = geo_data.get("name", "")
    if location_name in MAJOR_CITY_OVERRIDES:
        print(f"🏙️ MAJOR CITY OVERRIDE: {location_name} treated as city")
        return "city"
    
    # State/region detection
    if normalized_type == "region" or address.get("state") and not address.get("city"):
        return "region"
    
    # City detection (default) - prioritize if city exists
    if address.get("city") or normalized_type == "city":
        return "city"
    
    # Fallback to normalized type
    return normalized_type

# Cache for geo normalization to avoid redundant calls
_geo_cache = {}

# Major city overrides - these are sometimes misclassified as states/provinces
MAJOR_CITY_OVERRIDES = [
    "Tokyo",
    "Berlin", 
    "Singapore",
    "Dubai",
    "Hong Kong",
    "Macau",
    "Seoul",
    "Bangkok",
    "Mumbai",
    "Delhi",
    "Beijing",
    "Shanghai",
    "Jakarta",
    "Manila",
    "Kuala Lumpur"
]

def normalize_geographic_input_cached(query_string: str) -> Dict:
    """Cached version of geographic normalization to avoid redundant calls."""
    
    if query_string in _geo_cache:
        print("=== GEO NORMALIZER CACHE HIT ===")
        return _geo_cache[query_string]
    
    result = normalize_geographic_input(query_string)
    _geo_cache[query_string] = result
    return result

# Test function
def test_geo_normalizer():
    """Test geographic normalizer with various inputs."""
    
    test_cases = [
        "Paris",
        "Rajasthan", 
        "France",
        "Varanasi",
        "Goa",
        "New York",
        "Tokyo",
        "Unknown Place 12345"
    ]
    
    print("🧪 Testing V9.2 Geographic Normalizer")
    print("=" * 50)
    
    for query in test_cases:
        try:
            result = normalize_geographic_input(query)
            print(f"✅ {query}: {result['type']} ({result['area_km2']:.1f} km²)")
        except Exception as e:
            print(f"❌ {query}: {e}")
        print()

if __name__ == "__main__":
    test_geo_normalizer()
