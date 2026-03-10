"""
V9.7 Category Mapping Layer
Fixes incorrect category mapping using OSM tags.
"""

from typing import Dict, Optional, List

# Enhanced category mapping based on OSM tags
CATEGORY_MAP = {
    # OSM tourism tags
    "museum": "museum",
    "attraction": "landmark",
    "theme_park": "landmark",
    "zoo": "nature",
    "aquarium": "nature",
    "water_park": "landmark",
    
    # OSM amenity tags
    "place_of_worship": "heritage",
    "restaurant": "food",
    "cafe": "food",
    "bar": "food",
    "pub": "food",
    "fast_food": "food",
    
    # OSM historic tags
    "historic": "heritage",
    "monument": "heritage",
    "memorial": "heritage",
    "castle": "heritage",
    "ruins": "heritage",
    "archaeological_site": "heritage",
    
    # OSM leisure tags
    "park": "nature",
    "garden": "nature",
    "playground": "family",
    "sports_centre": "sports",
    "stadium": "sports",
    "golf_course": "sports",
    
    # OSM natural tags
    "beach": "nature",
    "forest": "nature",
    "mountain": "nature",
    "water": "nature",
    "wetland": "nature",
    
    # OSM shop tags
    "mall": "shopping",
    "supermarket": "shopping",
    "market": "shopping",
    
    # OSM highway tags (for scenic routes)
    "viewpoint": "viewpoint",
    "scenic_point": "viewpoint",
    
    # Cultural venues
    "gallery": "culture",
    "theatre": "culture",
    "cinema": "culture",
    "concert_hall": "culture",
    
    # Transportation
    "station": "transport",
    "airport": "transport",
    "ferry_terminal": "transport",
    
    # Default fallbacks
    "tourism": "landmark",
    "amenity": "food",
    "leisure": "nature",
    "shop": "shopping"
}

# OSM tag to category mapping
OSM_TAG_MAPPING = {
    "tourism": {
        "museum": "museum",
        "attraction": "landmark",
        "theme_park": "landmark",
        "zoo": "nature",
        "aquarium": "nature",
        "water_park": "landmark",
        "viewpoint": "viewpoint",
        "artwork": "culture",
        "gallery": "culture"
    },
    "amenity": {
        "place_of_worship": "heritage",
        "restaurant": "food",
        "cafe": "food",
        "bar": "food",
        "pub": "food",
        "fast_food": "food",
        "theatre": "culture",
        "cinema": "culture",
        "concert_hall": "culture"
    },
    "historic": {
        "castle": "heritage",
        "monument": "heritage",
        "memorial": "heritage",
        "ruins": "heritage",
        "archaeological_site": "heritage",
        "building": "heritage"
    },
    "leisure": {
        "park": "nature",
        "garden": "nature",
        "playground": "family",
        "sports_centre": "sports",
        "stadium": "sports",
        "golf_course": "sports"
    },
    "natural": {
        "beach": "nature",
        "forest": "nature",
        "mountain": "nature",
        "water": "nature",
        "wetland": "nature",
        "peak": "nature"
    },
    "shop": {
        "mall": "shopping",
        "supermarket": "shopping",
        "market": "shopping"
    }
}

def extract_category_from_osm_tags(poi: Dict) -> str:
    """
    Extract category from OSM tags with proper mapping.
    
    Args:
        poi: POI dictionary with OSM tags
        
    Returns:
        Correctly mapped category
    """
    tags = poi.get("tags", {})
    
    # Check for specific OSM tag combinations
    for tag_key, tag_value in tags.items():
        if tag_key in OSM_TAG_MAPPING:
            category_map = OSM_TAG_MAPPING[tag_key]
            if isinstance(tag_value, str) and tag_value in category_map:
                return category_map[tag_value]
    
    # Check for tourism tag first (most common)
    tourism = tags.get("tourism", "")
    if tourism and tourism in CATEGORY_MAP:
        return CATEGORY_MAP[tourism]
    
    # Check for amenity tag
    amenity = tags.get("amenity", "")
    if amenity and amenity in CATEGORY_MAP:
        return CATEGORY_MAP[amenity]
    
    # Check for historic tag
    historic = tags.get("historic", "")
    if historic and historic in CATEGORY_MAP:
        return CATEGORY_MAP[historic]
    
    # Check for leisure tag
    leisure = tags.get("leisure", "")
    if leisure and leisure in CATEGORY_MAP:
        return CATEGORY_MAP[leisure]
    
    # Check for natural tag
    natural = tags.get("natural", "")
    if natural and natural in CATEGORY_MAP:
        return CATEGORY_MAP[natural]
    
    # Check for shop tag
    shop = tags.get("shop", "")
    if shop and shop in CATEGORY_MAP:
        return CATEGORY_MAP[shop]
    
    # Fallback to existing category if available
    existing_category = poi.get("category", "")
    if existing_category:
        # Try to map existing category
        return CATEGORY_MAP.get(existing_category.lower(), existing_category)
    
    # Final fallback
    return "landmark"

def fix_category_mapping(poi: Dict) -> Dict:
    """
    Fix incorrect category mapping for a POI.
    
    Args:
        poi: POI dictionary
        
    Returns:
        POI with corrected category
    """
    # Extract correct category from OSM tags
    correct_category = extract_category_from_osm_tags(poi)
    
    # Update category if different
    current_category = poi.get("category", "")
    if current_category != correct_category:
        print(f"  🏷️ Fixed category: {current_category} → {correct_category} for {poi.get('name', 'Unknown')}")
        poi["category"] = correct_category
    
    return poi

def fix_category_mapping_batch(pois: List[Dict]) -> List[Dict]:
    """
    Fix category mapping for a batch of POIs.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of POIs with corrected categories
    """
    print(f"🏷️ FIXING CATEGORY MAPPING for {len(pois)} POIs")
    
    category_changes = {}
    fixed_pois = []
    
    for poi in pois:
        original_category = poi.get("category", "")
        fixed_poi = fix_category_mapping(poi.copy())
        new_category = fixed_poi.get("category", "")
        
        # Track changes
        if original_category != new_category:
            change_key = f"{original_category} → {new_category}"
            category_changes[change_key] = category_changes.get(change_key, 0) + 1
        
        fixed_pois.append(fixed_poi)
    
    # Report changes
    if category_changes:
        print(f"📊 Category changes:")
        for change, count in category_changes.items():
            print(f"  {change}: {count} POIs")
    else:
        print(f"✅ No category changes needed")
    
    return fixed_pois
