"""
V9.6 POI Pre-filtering - Reduces POI count before expensive scoring operations.
"""

from typing import List, Dict
import math

def calculate_poi_importance(poi: Dict) -> float:
    """
    Calculate importance score for POI sorting and pre-filtering.
    
    Args:
        poi: POI dictionary
        
    Returns:
        Importance score (higher = more important)
    """
    score = 0.0
    tags = poi.get("tags", {})
    
    # OSM importance tag (0-1 scale)
    importance = poi.get("importance", 0.5)
    if importance:
        score += importance * 10  # Scale to 0-10
    
    # Wikipedia presence (+5)
    if tags.get("wikipedia") or poi.get("wikipedia"):
        score += 5
    
    # Tourism tag priority (+3 to +8)
    tourism = tags.get("tourism", "")
    tourism_weights = {
        "attraction": 8,
        "museum": 7,
        "artwork": 6,
        "monument": 7,
        "viewpoint": 5,
        "zoo": 4,
        "theme_park": 5,
        "gallery": 6,
        "hotel": 2,
        "hostel": 1
    }
    score += tourism_weights.get(tourism, 0)
    
    # Historic tag (+4)
    if tags.get("historic"):
        score += 4
    
    # Amenity priority (+1 to +4)
    amenity = tags.get("amenity", "")
    amenity_weights = {
        "place_of_worship": 4,
        "fountain": 2,
        "monument": 3,
        "restaurant": 2,
        "cafe": 1,
        "marketplace": 3,
        "theatre": 3
    }
    score += amenity_weights.get(amenity, 0)
    
    # Natural features (+3)
    if tags.get("natural"):
        score += 3
    
    # Leisure priority (+1 to +3)
    leisure = tags.get("leisure", "")
    leisure_weights = {
        "park": 3,
        "garden": 2,
        "nature_reserve": 3,
        "stadium": 2
    }
    score += leisure_weights.get(leisure, 0)
    
    # Name length bonus (famous places often have shorter names)
    name = poi.get("name", "")
    if name:
        name_len = len(name.strip())
        if name_len < 15:
            score += 2
        elif name_len < 25:
            score += 1
    
    # Image presence (+2)
    if poi.get("image") or tags.get("image"):
        score += 2
    
    # Website presence (+1)
    if tags.get("website"):
        score += 1
    
    # Opening hours (+1) - indicates maintained attraction
    if tags.get("opening_hours"):
        score += 1
    
    # Fee information (+1) - indicates official attraction
    if tags.get("fee"):
        score += 1
    
    return score

def prefilter_pois(pois: List[Dict], max_pois: int = 120, geo_mode: str = "city") -> List[Dict]:
    """
    Reduce POI count before expensive operations using intelligent filtering.
    
    Args:
        pois: List of POI dictionaries
        max_pois: Maximum number of POIs to keep
        geo_mode: Geographic mode (city, region, country)
        
    Returns:
        Filtered list of POIs
    """
    if len(pois) <= max_pois:
        print(f"⚡ Pre-filter: {len(pois)} POIs (no filtering needed)")
        return pois
    
    print(f"⚡ Pre-filtering: {len(pois)} POIs → {max_pois} POIs (mode: {geo_mode})")
    
    # Calculate importance scores for all POIs
    scored_pois = []
    for poi in pois:
        importance = calculate_poi_importance(poi)
        poi["_prefilter_importance"] = importance
        scored_pois.append(poi)
    
    # Sort by importance (descending)
    scored_pois.sort(key=lambda x: x["_prefilter_importance"], reverse=True)
    
    # Apply mode-specific filtering
    if geo_mode == "city":
        filtered = _prefilter_city(scored_pois, max_pois)
    elif geo_mode == "region":
        filtered = _prefilter_region(scored_pois, max_pois)
    elif geo_mode == "country":
        filtered = _prefilter_country(scored_pois, max_pois)
    else:
        # Default filtering
        filtered = scored_pois[:max_pois]
    
    # Remove temporary importance score
    for poi in filtered:
        poi.pop("_prefilter_importance", None)
    
    print(f"⚡ Pre-filtered to {len(filtered)} POIs")
    
    # Show top 5 for debugging
    print(f"  Top 5 importance scores:")
    for i, poi in enumerate(filtered[:5]):
        name = poi.get("name", "Unknown")
        tags = poi.get("tags", {})
        tourism = tags.get("tourism", "none")
        print(f"    {i+1}. {name} (tourism={tourism})")
    
    return filtered

def _prefilter_city(pois: List[Dict], max_pois: int) -> List[Dict]:
    """City-specific pre-filtering."""
    
    # For cities, prioritize attractions and cultural sites
    categories = {
        'attractions': [],
        'cultural': [],
        'food': [],
        'nature': [],
        'other': []
    }
    
    for poi in pois:
        tags = poi.get("tags", {})
        tourism = tags.get("tourism", "")
        amenity = tags.get("amenity", "")
        
        if tourism in ["attraction", "museum", "artwork", "monument"]:
            categories['attractions'].append(poi)
        elif tourism in ["gallery", "theme_park"]:
            categories['cultural'].append(poi)
        elif amenity in ["restaurant", "cafe", "bar"]:
            categories['food'].append(poi)
        elif tags.get("natural") or tourism in ["viewpoint"]:
            categories['nature'].append(poi)
        else:
            categories['other'].append(poi)
    
    # Allocate slots by category (70% attractions/cultural, 20% food, 10% nature)
    attraction_slots = int(max_pois * 0.4)
    cultural_slots = int(max_pois * 0.3)
    food_slots = int(max_pois * 0.2)
    nature_slots = int(max_pois * 0.1)
    
    filtered = []
    
    # Add from each category
    filtered.extend(categories['attractions'][:attraction_slots])
    filtered.extend(categories['cultural'][:cultural_slots])
    filtered.extend(categories['food'][:food_slots])
    filtered.extend(categories['nature'][:nature_slots])
    
    # Fill remaining slots with other categories
    remaining = max_pois - len(filtered)
    if remaining > 0:
        filtered.extend(categories['other'][:remaining])
    
    return filtered[:max_pois]

def _prefilter_region(pois: List[Dict], max_pois: int) -> List[Dict]:
    """Region-specific pre-filtering."""
    
    # For regions, ensure geographic diversity
    # Group by rough geographic clusters
    clusters = {}
    
    for poi in pois:
        # Simple clustering by lat/lon grid
        lat_grid = int(poi.get("lat", 0) * 10) / 10
        lon_grid = int(poi.get("lon", 0) * 10) / 10
        grid_key = f"{lat_grid}_{lon_grid}"
        
        if grid_key not in clusters:
            clusters[grid_key] = []
        clusters[grid_key].append(poi)
    
    # Take top POIs from each cluster
    filtered = []
    pois_per_cluster = max(1, max_pois // len(clusters))
    
    for cluster_pois in clusters.values():
        cluster_pois.sort(key=lambda x: x["_prefilter_importance"], reverse=True)
        filtered.extend(cluster_pois[:pois_per_cluster])
    
    # Final sort and trim
    filtered.sort(key=lambda x: x["_prefilter_importance"], reverse=True)
    return filtered[:max_pois]

def _prefilter_country(pois: List[Dict], max_pois: int) -> List[Dict]:
    """Country-specific pre-filtering."""
    
    # For countries, prioritize major attractions and famous landmarks
    # Boost POIs with Wikipedia and high importance
    boosted_pois = []
    
    for poi in pois:
        boost = 1.0
        
        # Boost for Wikipedia presence
        if poi.get("tags", {}).get("wikipedia"):
            boost *= 2.0
        
        # Boost for high importance
        if poi.get("importance", 0) > 0.8:
            boost *= 1.5
        
        # Boost for tourism attractions
        if poi.get("tags", {}).get("tourism") in ["attraction", "museum", "monument"]:
            boost *= 1.3
        
        poi["_country_boost"] = poi["_prefilter_importance"] * boost
        boosted_pois.append(poi)
    
    # Sort by boosted score
    boosted_pois.sort(key=lambda x: x["_country_boost"], reverse=True)
    
    # Remove temporary boost
    for poi in boosted_pois:
        poi.pop("_country_boost", None)
    
    return boosted_pois[:max_pois]

def adaptive_prefilter(pois: List[Dict], target_time: float = 2.0) -> List[Dict]:
    """
    Adaptively filter POIs based on target processing time.
    
    Args:
        pois: List of POI dictionaries
        target_time: Target processing time in seconds
        
    Returns:
        Filtered list of POIs
    """
    # Estimate processing time per POI (rough estimate)
    time_per_poi = 0.05  # 50ms per POI for scoring operations
    max_pois = int(target_time / time_per_poi)
    
    # Ensure reasonable bounds
    max_pois = max(50, min(500, max_pois))
    
    print(f"⚡ Adaptive pre-filter: target {target_time}s → max {max_pois} POIs")
    
    return prefilter_pois(pois, max_pois)

def get_prefilter_stats(original_count: int, filtered_count: int, geo_mode: str) -> Dict:
    """
    Get pre-filtering statistics.
    
    Args:
        original_count: Number of POIs before filtering
        filtered_count: Number of POIs after filtering
        geo_mode: Geographic mode used
        
    Returns:
        Dictionary with filtering statistics
    """
    reduction_percentage = ((original_count - filtered_count) / original_count * 100) if original_count > 0 else 0
    
    return {
        'original_count': original_count,
        'filtered_count': filtered_count,
        'reduced_count': original_count - filtered_count,
        'reduction_percentage': reduction_percentage,
        'geo_mode': geo_mode,
        'efficiency': 'high' if reduction_percentage > 50 else 'medium' if reduction_percentage > 20 else 'low'
    }
