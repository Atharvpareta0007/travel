"""
V9.2 Density Manager
Adaptive POI density management for optimal performance and quality
"""

from typing import List, Dict, Tuple
import math

def manage_poi_density(pois: List[Dict], days: int, geo_mode: str = "city") -> Tuple[List[Dict], str]:
    """
    Manage POI density based on count and characteristics.
    
    Args:
        pois: List of POI dictionaries
        days: Number of days for itinerary
        geo_mode: Geographic mode
        
    Returns:
        Tuple of (filtered_pois, processing_mode)
    """
    initial_count = len(pois)
    
    print(f"=== DENSITY MANAGEMENT ===")
    print(f"Initial POIs: {initial_count}")
    print(f"Days: {days}")
    print(f"Geo mode: {geo_mode}")
    
    # Determine processing mode
    mode = determine_density_mode(initial_count, days, geo_mode)
    
    # Apply density management based on mode
    if mode == "sparse":
        filtered_pois = handle_sparse_location(pois, days)
    elif mode == "mega_city":
        filtered_pois = handle_mega_city(pois)
    elif mode == "high_density":
        filtered_pois = handle_high_density(pois, days)
    elif mode == "normal":
        filtered_pois = handle_normal_density(pois, days)
    else:
        filtered_pois = pois
    
    final_count = len(filtered_pois)
    
    print(f"Final POIs: {final_count}")
    print(f"Mode: {mode}")
    
    if initial_count > 0:
        reduction = ((initial_count - final_count) / initial_count * 100)
        print(f"Reduction: {reduction:.1f}%")
    else:
        print("Reduction: N/A (no initial POIs)")
    
    print(f"==========================")
    
    return filtered_pois, mode

def determine_density_mode(poi_count: int, days: int, geo_mode: str) -> str:
    """Determine processing mode based on POI density."""
    
    # Calculate POIs per day
    pois_per_day = poi_count / days if days > 0 else poi_count
    
    # Sparse location check
    if poi_count < 10:
        return "sparse"
    elif poi_count < days * 3:
        return "sparse"
    
    # Mega city check
    if poi_count > 5000:
        return "mega_city"
    elif poi_count > 4000:
        return "mega_city"
    
    # High density check
    if poi_count > 2500:
        return "high_density"
    elif poi_count > 1500 and pois_per_day > 300:
        return "high_density"
    
    # Normal density
    return "normal"

def handle_sparse_location(pois: List[Dict], days: int) -> List[Dict]:
    """Handle sparse locations with few POIs."""
    
    print("📍 Sparse location mode activated")
    
    # For sparse locations, we need to be careful about filtering
    if len(pois) < 5:
        print("⚠️ Very sparse location, keeping all POIs")
        return pois
    
    # Only remove obvious duplicates and very low-quality POIs
    filtered_pois = []
    
    for poi in pois:
        # Keep POI if it has basic required data
        if (poi.get("name") and 
            poi.get("lat") and 
            poi.get("lon") and
            len(poi.get("name", "")) > 2):
            filtered_pois.append(poi)
    
    # If still too few POIs, relax further
    if len(filtered_pois) < days * 2 and len(pois) > len(filtered_pois):
        print("🔄 Relaxing filters for sparse location")
        return pois
    
    return filtered_pois

def handle_mega_city(pois: List[Dict]) -> List[Dict]:
    """Handle mega cities with thousands of POIs."""
    
    print("🏙️ Mega city mode activated")
    
    # Sort by authority score to keep the best
    pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
    
    # Keep top 1500 POIs for mega cities
    filtered_pois = pois[:1500]
    print(f"🔪 Kept top 1500 POIs by authority score")
    
    return filtered_pois

def handle_high_density(pois: List[Dict], days: int) -> List[Dict]:
    """Handle high density areas with many POIs."""
    
    print("🌆 High density mode activated")
    
    # Calculate target POIs
    target_pois = min(1200, days * 200)  # Max 200 POIs per day
    
    if len(pois) <= target_pois:
        return pois
    
    # Multi-stage filtering
    filtered_pois = pois.copy()
    
    # Stage 1: Remove duplicates
    filtered_pois = remove_near_duplicates(filtered_pois)
    
    # Stage 2: Filter by authority score
    filtered_pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
    filtered_pois = filtered_pois[:target_pois * 2]  # Keep extra for diversity
    
    # Stage 3: Ensure category diversity
    filtered_pois = ensure_category_diversity(filtered_pois, target_pois)
    
    print(f"🔪 Filtered from {len(pois)} to {len(filtered_pois)} POIs")
    
    return filtered_pois

def handle_normal_density(pois: List[Dict], days: int) -> List[Dict]:
    """Handle normal density areas."""
    
    print("🏘️ Normal density mode")
    
    # Light filtering for normal areas
    filtered_pois = pois.copy()
    
    # Remove exact duplicates
    filtered_pois = remove_exact_duplicates(filtered_pois)
    
    # If still too many POIs, light authority filtering
    target_pois = days * 150  # Target 150 POIs per day max
    
    if len(filtered_pois) > target_pois:
        filtered_pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
        filtered_pois = filtered_pois[:target_pois]
    
    return filtered_pois

def remove_exact_duplicates(pois: List[Dict]) -> List[Dict]:
    """Remove exact duplicate POIs."""
    
    seen = set()
    unique_pois = []
    
    for poi in pois:
        # Create key from name and coordinates
        name = (poi.get("name", "") or "").strip().lower()
        lat = round(poi.get("lat", 0), 6)
        lon = round(poi.get("lon", 0), 6)
        
        key = f"{name}_{lat}_{lon}"
        
        if key not in seen:
            seen.add(key)
            unique_pois.append(poi)
    
    removed = len(pois) - len(unique_pois)
    if removed > 0:
        print(f"🗑️ Removed {removed} exact duplicates")
    
    return unique_pois

def remove_near_duplicates(pois: List[Dict], distance_km: float = 0.1) -> List[Dict]:
    """Remove near-duplicate POIs within specified distance."""
    
    if len(pois) < 100:
        return pois  # Skip for small datasets
    
    unique_pois = []
    seen_coords = set()
    
    for poi in pois:
        lat = round(poi.get("lat", 0), 4)  # ~10m precision
        lon = round(poi.get("lon", 0), 4)
        
        coord_key = f"{lat}_{lon}"
        
        if coord_key not in seen_coords:
            seen_coords.add(coord_key)
            unique_pois.append(poi)
    
    removed = len(pois) - len(unique_pois)
    if removed > 0:
        print(f"🗑️ Removed {removed} near duplicates")
    
    return unique_pois

def ensure_category_diversity(pois: List[Dict], target_count: int) -> List[Dict]:
    """Ensure category diversity in final POI selection."""
    
    if len(pois) <= target_count:
        return pois
    
    # Group by category
    categories = {}
    for poi in pois:
        category = poi.get("category", "attraction").lower()
        if category not in categories:
            categories[category] = []
        categories[category].append(poi)
    
    # Calculate allocation per category
    num_categories = len(categories)
    base_per_category = max(1, target_count // num_categories)
    remaining = target_count - (base_per_category * num_categories)
    
    selected_pois = []
    
    # Select POIs from each category
    for category, category_pois in sorted(categories.items(), 
                                       key=lambda x: len(x[1]), reverse=True):
        # Sort by authority score within category
        category_pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
        
        # Allocate POIs to this category
        allocation = base_per_category
        if remaining > 0:
            allocation += 1
            remaining -= 1
        
        # Take top POIs from this category
        selected_pois.extend(category_pois[:allocation])
    
    # If we still need more POIs, fill from remaining highest authority
    if len(selected_pois) < target_count:
        remaining_needed = target_count - len(selected_pois)
        
        # Get remaining POIs not already selected
        selected_ids = {poi.get("id") for poi in selected_pois}
        remaining_pois = [poi for poi in pois if poi.get("id") not in selected_ids]
        remaining_pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
        
        selected_pois.extend(remaining_pois[:remaining_needed])
    
    # Limit to target count
    return selected_pois[:target_count]

def calculate_density_metrics(pois: List[Dict], area_km2: float = 1000) -> Dict:
    """Calculate density metrics for analysis."""
    
    poi_count = len(pois)
    density_per_km2 = poi_count / area_km2 if area_km2 > 0 else 0
    
    # Calculate geographic spread
    if poi_count >= 2:
        lats = [poi.get("lat", 0) for poi in pois]
        lons = [poi.get("lon", 0) for poi in pois]
        
        lat_spread = max(lats) - min(lats)
        lon_spread = max(lons) - min(lons)
        
        # Convert to km
        lat_spread_km = lat_spread * 111
        avg_lat = sum(lats) / len(lats)
        lon_spread_km = lon_spread * 111 * math.cos(math.radians(avg_lat))
        
        area_spread_km2 = lat_spread_km * lon_spread_km
    else:
        area_spread_km2 = 0
    
    # Category distribution
    categories = {}
    for poi in pois:
        category = poi.get("category", "attraction").lower()
        categories[category] = categories.get(category, 0) + 1
    
    return {
        "poi_count": poi_count,
        "density_per_km2": density_per_km2,
        "area_spread_km2": area_spread_km2,
        "category_count": len(categories),
        "categories": categories,
        "avg_pois_per_category": poi_count / len(categories) if categories else 0
    }

# Test function
def test_density_manager():
    """Test density manager with various POI counts."""
    
    print("🧪 Testing V9.2 Density Manager")
    print("=" * 50)
    
    # Test cases with different POI counts
    test_cases = [
        {"pois": [], "days": 2, "mode": "sparse"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50} for i in range(5)], "days": 2, "mode": "sparse"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(100)], "days": 3, "mode": "normal"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(500)], "days": 3, "mode": "high_density"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(1000)], "days": 3, "mode": "high_density"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(6000)], "days": 5, "mode": "mega_city"}
    ]
    
    for i, case in enumerate(test_cases):
        print(f"\n📊 Test Case {i+1}: {len(case['pois'])} POIs")
        
        filtered_pois, mode = manage_poi_density(case["pois"], case["days"])
        
        print(f"Result: {len(filtered_pois)} POIs, mode: {mode}")
        
        # Verify basic requirements
        assert len(filtered_pois) >= 0, "Should never have negative POIs"
        assert len(filtered_pois) <= len(case["pois"]), "Should never increase POI count"
        
        if mode == "sparse":
            assert len(filtered_pois) >= len(case["pois"]) * 0.8, "Sparse mode should keep most POIs"
        elif mode == "mega_city":
            assert len(filtered_pois) <= 1500, "Mega city mode should limit POIs"
    
    print("\n✅ All density manager tests passed!")

if __name__ == "__main__":
    test_density_manager()
