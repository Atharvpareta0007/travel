"""
V9.6 Final Deduplicator - Removes duplicate POIs by name and proximity.
"""

from typing import List, Dict, Set
import math

def normalize_name(name: str) -> str:
    """Normalize POI name for deduplication."""
    if not name:
        return ""
    
    # Convert to lowercase and strip
    normalized = name.lower().strip()
    
    # Remove common articles and prepositions
    articles = ["the ", "a ", "an ", "le ", "la ", "les ", "el ", "la ", "los ", "las "]
    for article in articles:
        normalized = normalized.replace(article, "")
    
    # Remove punctuation
    import re
    normalized = re.sub(r'[^\w\s]', '', normalized)
    
    # Collapse multiple spaces
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    return normalized

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in kilometers."""
    
    # Haversine formula
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat/2)**2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * 
         math.sin(delta_lon/2)**2)
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = R * c
    
    return distance

def remove_duplicate_names(pois: List[Dict], proximity_threshold: float = 0.5) -> List[Dict]:
    """
    Remove POIs with duplicate names within proximity threshold.
    
    Args:
        pois: List of POI dictionaries
        proximity_threshold: Distance in km to consider for proximity deduplication
        
    Returns:
        List of deduplicated POIs
    """
    
    if not pois:
        return pois
    
    print(f"🔄 FINAL DEDUPLICATOR V9.6")
    print(f"Input: {len(pois)} POIs")
    
    seen_names: Set[str] = set()
    deduplicated = []
    duplicates_removed = 0
    proximity_duplicates = 0
    
    for poi in pois:
        name = poi.get("name", "")
        if not name:
            # Keep POIs without names (they'll be filtered later)
            deduplicated.append(poi)
            continue
        
        normalized_name = normalize_name(name)
        
        # Check for exact name duplicates
        if normalized_name in seen_names:
            duplicates_removed += 1
            continue
        
        # Check for proximity duplicates
        is_proximity_duplicate = False
        for existing_poi in deduplicated:
            existing_name = existing_poi.get("name", "")
            existing_normalized = normalize_name(existing_name)
            
            # Only check proximity for names that are similar
            if (normalized_name == existing_normalized or 
                normalized_name in existing_normalized or 
                existing_normalized in normalized_name):
                
                lat1 = poi.get("lat", 0)
                lon1 = poi.get("lon", 0)
                lat2 = existing_poi.get("lat", 0)
                lon2 = existing_poi.get("lon", 0)
                
                if lat1 and lon1 and lat2 and lon2:
                    distance = calculate_distance(lat1, lon1, lat2, lon2)
                    if distance < proximity_threshold:
                        proximity_duplicates += 1
                        is_proximity_duplicate = True
                        # Keep the one with higher authority score
                        if poi.get("authority_score", 0) > existing_poi.get("authority_score", 0):
                            deduplicated.remove(existing_poi)
                            deduplicated.append(poi)
                        break
        
        if not is_proximity_duplicate:
            seen_names.add(normalized_name)
            deduplicated.append(poi)
    
    print(f"Name duplicates removed: {duplicates_removed}")
    print(f"Proximity duplicates removed: {proximity_duplicates}")
    print(f"Output: {len(deduplicated)} POIs")
    print(f"========================")
    
    return deduplicated

def remove_exact_duplicates(pois: List[Dict]) -> List[Dict]:
    """Remove exact duplicates based on name and coordinates."""
    
    if not pois:
        return pois
    
    seen = set()
    deduplicated = []
    
    for poi in pois:
        # Create a unique key based on name and coordinates
        name = poi.get("name", "").lower().strip()
        lat = poi.get("lat", 0)
        lon = poi.get("lon", 0)
        
        # Round coordinates to handle minor differences
        lat_rounded = round(lat, 6)
        lon_rounded = round(lon, 6)
        
        key = (name, lat_rounded, lon_rounded)
        
        if key not in seen:
            seen.add(key)
            deduplicated.append(poi)
    
    return deduplicated

def fuzzy_deduplicate(pois: List[Dict], similarity_threshold: float = 0.85) -> List[Dict]:
    """
    Remove POIs with similar names using fuzzy matching.
    
    Args:
        pois: List of POI dictionaries
        similarity_threshold: Similarity threshold for fuzzy matching
        
    Returns:
        List of deduplicated POIs
    """
    
    if not pois:
        return pois
    
    try:
        from thefuzz import fuzz
    except ImportError:
        # Fallback to exact deduplication if thefuzz not available
        print("⚠️ thefuzz not available, using exact deduplication")
        return remove_exact_duplicates(pois)
    
    print(f"🔍 FUZZY DEDUPLICATION")
    print(f"Input: {len(pois)} POIs")
    
    deduplicated = []
    duplicates_removed = 0
    
    for i, poi in enumerate(pois):
        name1 = poi.get("name", "")
        is_duplicate = False
        
        for existing_poi in deduplicated:
            name2 = existing_poi.get("name", "")
            
            # Calculate similarity
            similarity = fuzz.token_sort_ratio(name1.lower(), name2.lower()) / 100.0
            
            if similarity >= similarity_threshold:
                # Check proximity as well
                lat1 = poi.get("lat", 0)
                lon1 = poi.get("lon", 0)
                lat2 = existing_poi.get("lat", 0)
                lon2 = existing_poi.get("lon", 0)
                
                if lat1 and lon1 and lat2 and lon2:
                    distance = calculate_distance(lat1, lon1, lat2, lon2)
                    if distance < 1.0:  # 1km proximity threshold
                        duplicates_removed += 1
                        is_duplicate = True
                        # Keep the one with higher authority score
                        if poi.get("authority_score", 0) > existing_poi.get("authority_score", 0):
                            deduplicated.remove(existing_poi)
                            deduplicated.append(poi)
                        break
        
        if not is_duplicate:
            deduplicated.append(poi)
    
    print(f"Fuzzy duplicates removed: {duplicates_removed}")
    print(f"Output: {len(deduplicated)} POIs")
    print(f"========================")
    
    return deduplicated

def apply_final_deduplication(pois: List[Dict]) -> List[Dict]:
    """
    Apply complete deduplication pipeline.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of deduplicated POIs
    """
    
    if not pois:
        return pois
    
    print(f"🎯 FINAL DEDUPLICATION PIPELINE")
    print(f"Input: {len(pois)} POIs")
    
    # Step 1: Remove exact duplicates
    pois = remove_exact_duplicates(pois)
    print(f"After exact deduplication: {len(pois)} POIs")
    
    # Step 2: Remove name duplicates with proximity check
    pois = remove_duplicate_names(pois)
    print(f"After name deduplication: {len(pois)} POIs")
    
    # Step 3: Apply fuzzy deduplication (optional, can be expensive)
    if len(pois) < 100:  # Only apply fuzzy deduplication for smaller sets
        pois = fuzzy_deduplicate(pois)
        print(f"After fuzzy deduplication: {len(pois)} POIs")
    
    print(f"Final output: {len(pois)} POIs")
    print(f"==============================")
    
    return pois

def get_deduplication_stats(original_pois: List[Dict], final_pois: List[Dict]) -> Dict:
    """Get deduplication statistics."""
    
    return {
        "original_count": len(original_pois),
        "final_count": len(final_pois),
        "removed_count": len(original_pois) - len(final_pois),
        "removal_rate": (len(original_pois) - len(final_pois)) / len(original_pois) if original_pois else 0
    }
