"""
V9.7 POI Deduplication Layer
Prevents duplicate POIs across days using global registry.
"""

from typing import Dict, List, Set
import re

def create_poi_key(poi: Dict) -> str:
    """
    Create a unique key for POI deduplication.
    
    Args:
        poi: POI dictionary
        
    Returns:
        Normalized key string
    """
    # Use normalized_name if available, otherwise normalize the name
    name = poi.get("normalized_name")
    if not name:
        name = poi.get("name", "")
        name = re.sub(r'[^\w\s-]', '', name.lower())
        name = re.sub(r'[-\s]+', '-', name)
        name = name.strip('-')
    
    # Add category to make key more specific
    category = poi.get("category", "unknown").lower()
    
    # Create key: name-category
    key = f"{name}-{category}"
    
    return key

def deduplicate_pois_global(pois: List[Dict]) -> List[Dict]:
    """
    Remove duplicate POIs using global registry.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of deduplicated POI dictionaries
    """
    print(f"🔄 DEDUPLICATING {len(pois)} POIs")
    
    used_pois: Set[str] = set()
    filtered_pois = []
    duplicates_found = 0
    
    for poi in pois:
        key = create_poi_key(poi)
        
        if key not in used_pois:
            filtered_pois.append(poi)
            used_pois.add(key)
        else:
            duplicates_found += 1
            print(f"  ⚠️ Skipping duplicate: {poi.get('name', 'Unknown')} ({poi.get('category', 'unknown')})")
    
    print(f"📊 Deduplication summary:")
    print(f"  Input POIs: {len(pois)}")
    print(f"  Duplicates removed: {duplicates_found}")
    print(f"  Unique POIs: {len(filtered_pois)}")
    
    return filtered_pois

def deduplicate_pois_by_proximity(pois: List[Dict], distance_threshold: float = 0.001) -> List[Dict]:
    """
    Remove POIs that are too close to each other (within ~100m).
    
    Args:
        pois: List of POI dictionaries
        distance_threshold: Distance threshold in degrees (0.001 ≈ 100m)
        
    Returns:
        List of deduplicated POI dictionaries
    """
    print(f"🗺️ PROXIMITY DEDUPLICATION (threshold: {distance_threshold}°)")
    
    filtered_pois = []
    proximity_duplicates = 0
    
    for i, poi in enumerate(pois):
        lat = poi.get("lat")
        lon = poi.get("lon")
        
        if lat is None or lon is None:
            print(f"  ⚠️ Skipping POI with missing coordinates: {poi.get('name', 'Unknown')}")
            continue
        
        # Check if this POI is too close to any already included POI
        is_duplicate = False
        for existing_poi in filtered_pois:
            existing_lat = existing_poi.get("lat")
            existing_lon = existing_poi.get("lon")
            
            if existing_lat is None or existing_lon is None:
                continue
            
            # Calculate distance (simplified)
            lat_diff = abs(lat - existing_lat)
            lon_diff = abs(lon - existing_lon)
            
            if lat_diff < distance_threshold and lon_diff < distance_threshold:
                is_duplicate = True
                proximity_duplicates += 1
                print(f"  ⚠️ Proximity duplicate: {poi.get('name', 'Unknown')} ≈ {existing_poi.get('name', 'Unknown')}")
                break
        
        if not is_duplicate:
            filtered_pois.append(poi)
    
    print(f"📊 Proximity deduplication summary:")
    print(f"  Input POIs: {len(pois)}")
    print(f"  Proximity duplicates removed: {proximity_duplicates}")
    print(f"  Unique POIs: {len(filtered_pois)}")
    
    return filtered_pois

def comprehensive_deduplication(pois: List[Dict]) -> List[Dict]:
    """
    Apply comprehensive deduplication (name-based + proximity).
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of comprehensively deduplicated POI dictionaries
    """
    print(f"🔄 COMPREHENSIVE POI DEDUPLICATION")
    
    # Step 1: Name-based deduplication
    name_deduplicated = deduplicate_pois_global(pois)
    
    # Step 2: Proximity-based deduplication
    final_pois = deduplicate_pois_by_proximity(name_deduplicated)
    
    print(f"✅ Comprehensive deduplication complete:")
    print(f"  Original: {len(pois)} POIs")
    print(f"  Name deduplication: {len(name_deduplicated)} POIs")
    print(f"  Final: {len(final_pois)} POIs")
    
    return final_pois
