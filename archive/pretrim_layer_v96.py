"""
V9.6 POI Pre-Trim Layer - Reduces POI count before expensive scoring operations.
"""

from typing import List, Dict

# Pre-trim limits by geographic mode
PRETRIM_LIMITS = {
    "city": 120,
    "region": 200, 
    "country": 250
}

def calculate_poi_importance(poi: Dict) -> float:
    """Calculate importance score for POI sorting."""
    
    score = 0.0
    tags = poi.get("tags", {})
    
    # Tourism tag priority
    tourism = tags.get("tourism", "")
    if tourism in ["attraction", "museum", "artwork", "monument"]:
        score += 10
    elif tourism in ["viewpoint", "zoo", "theme_park"]:
        score += 8
    elif tourism in ["hotel", "hostel"]:
        score += 2
    
    # Historic tag priority
    if tags.get("historic"):
        score += 9
    
    # Amenity priority
    amenity = tags.get("amenity", "")
    if amenity in ["place_of_worship", "fountain", "monument"]:
        score += 7
    elif amenity in ["restaurant", "cafe", "bar"]:
        score += 3
    
    # Natural priority
    if tags.get("natural"):
        score += 6
    
    # Leisure priority
    leisure = tags.get("leisure", "")
    if leisure in ["park", "garden", "nature_reserve"]:
        score += 5
    
    # Name presence bonus
    if poi.get("name") and len(poi["name"].strip()) > 0:
        score += 4
        # Longer names get slight bonus
        if len(poi["name"]) > 10:
            score += 1
    
    # Wikipedia presence bonus
    if tags.get("wikipedia"):
        score += 3
    
    # Image presence bonus
    if poi.get("image") or tags.get("image"):
        score += 2
    
    return score

def pretrim_pois(pois: List[Dict], geo_mode: str) -> List[Dict]:
    """Pre-trim POIs to manageable limits before expensive operations."""
    
    if not pois:
        return pois
    
    limit = PRETRIM_LIMITS.get(geo_mode, PRETRIM_LIMITS["city"])
    
    print(f"🔪 PRE-TRIM LAYER: {len(pois)} POIs → limit {limit} (mode: {geo_mode})")
    
    if len(pois) <= limit:
        print(f"  No trimming needed")
        return pois
    
    # Calculate importance scores
    for poi in pois:
        poi["importance"] = calculate_poi_importance(poi)
    
    # Sort by importance (descending)
    sorted_pois = sorted(pois, key=lambda x: x.get("importance", 0), reverse=True)
    
    # Take top POIs
    trimmed_pois = sorted_pois[:limit]
    
    print(f"  Pre-trimmed to {len(trimmed_pois)} POIs")
    
    # Show top 5 for debugging
    print(f"  Top 5 importance scores:")
    for i, poi in enumerate(trimmed_pois[:5]):
        print(f"    {i+1}. {poi.get('name', 'Unknown')} ({poi.get('importance', 0):.1f})")
    
    return trimmed_pois

def pretrim_by_basic_score(pois: List[Dict], limit: int) -> List[Dict]:
    """Pre-trim POIs using existing basic_score field."""
    
    if len(pois) <= limit:
        return pois
    
    print(f"🔪 BASIC SCORE PRE-TRIM: {len(pois)} POIs → {limit}")
    
    # Sort by basic_score (descending)
    sorted_pois = sorted(pois, key=lambda x: x.get("basic_score", 0), reverse=True)
    
    # Take top POIs
    trimmed_pois = sorted_pois[:limit]
    
    print(f"  Pre-trimmed to {len(trimmed_pois)} POIs")
    
    return trimmed_pois

def apply_smart_pretrim(pois: List[Dict], geo_mode: str, days: int = 1) -> List[Dict]:
    """Apply intelligent pre-trimming based on geographic mode and trip duration."""
    
    # Adjust limits based on days
    base_limit = PRETRIM_LIMITS.get(geo_mode, PRETRIM_LIMITS["city"])
    adjusted_limit = min(base_limit, base_limit * days)
    
    print(f"🧠 SMART PRE-TRIM: {len(pois)} POIs → {adjusted_limit} (mode: {geo_mode}, days: {days})")
    
    if len(pois) <= adjusted_limit:
        return pois
    
    # Use importance-based pre-trimming
    return pretrim_pois(pois, geo_mode)[:adjusted_limit]
