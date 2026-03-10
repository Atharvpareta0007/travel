"""
V10.0 Enhanced Category Mapping Layer
Fixes incorrect classifications with improved OSM tag mapping.
"""

from typing import Dict, Optional, List

# Enhanced category mapping with specific OSM tags
CATEGORY_MAP = {
    # Tourism tags
    "museum": "museum",
    "attraction": "landmark",
    "theme_park": "landmark",
    "zoo": "nature",
    "aquarium": "nature",
    "water_park": "landmark",
    "viewpoint": "landmark",
    "artwork": "culture",
    "gallery": "culture",
    
    # Historic tags
    "historic": "heritage",
    "monument": "heritage",
    "memorial": "heritage",
    "castle": "heritage",
    "ruins": "heritage",
    "archaeological_site": "heritage",
    
    # Religious tags
    "place_of_worship": "heritage",
    "church": "heritage",
    "cathedral": "heritage",
    "mosque": "heritage",
    "temple": "heritage",
    "synagogue": "heritage",
    
    # Amenity tags
    "restaurant": "food",
    "cafe": "food",
    "bar": "food",
    "pub": "food",
    "fast_food": "food",
    "theatre": "culture",
    "cinema": "culture",
    "concert_hall": "culture",
    
    # Leisure tags
    "park": "nature",
    "garden": "nature",
    "playground": "family",
    "sports_centre": "sports",
    "stadium": "sports",
    "golf_course": "sports",
    
    # Natural tags
    "beach": "nature",
    "forest": "nature",
    "mountain": "nature",
    "water": "nature",
    "wetland": "nature",
    "peak": "nature",
    
    # Shop tags
    "mall": "shopping",
    "supermarket": "shopping",
    "market": "shopping",
    
    # Transportation
    "station": "transport",
    "airport": "transport",
    "ferry_terminal": "transport"
}

# Special case mappings for famous landmarks
LANDMARK_CORRECTIONS = {
    "notre dame": "heritage",
    "eiffel tower": "landmark",
    "louvre museum": "museum",
    "sacre coeur": "heritage",
    "arc de triomphe": "landmark",
    "pantheon": "heritage",
    "versailles": "heritage",
    "colosseum": "heritage",
    "vatican": "heritage",
    "taj mahal": "heritage",
    "great wall": "heritage",
    "big ben": "landmark",
    "tower bridge": "landmark",
    "statue of liberty": "landmark"
}

def extract_category_from_osm_tags_enhanced(poi: Dict) -> str:
    """
    Extract category from OSM tags with enhanced mapping.
    
    Args:
        poi: POI dictionary with OSM tags
        
    Returns:
        Correctly mapped category
    """
    tags = poi.get("tags", {})
    name = poi.get("name", "").lower()
    
    # Special case: Check landmark corrections first
    for landmark, correct_category in LANDMARK_CORRECTIONS.items():
        if landmark in name:
            return correct_category
    
    # Check specific OSM tag combinations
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
    
    # Final fallback based on name analysis
    if any(word in name for word in ["museum", "musée", "gallery"]):
        return "museum"
    elif any(word in name for word in ["church", "cathedral", "mosque", "temple"]):
        return "heritage"
    elif any(word in name for word in ["park", "garden", "square"]):
        return "nature"
    elif any(word in name for word in ["tower", "monument", "statue"]):
        return "landmark"
    
    return "landmark"  # Default fallback

def fix_category_mapping_enhanced(poi: Dict) -> Dict:
    """
    Fix incorrect category mapping for a POI with enhanced logic.
    
    Args:
        poi: POI dictionary
        
    Returns:
        POI with corrected category
    """
    # Extract correct category from OSM tags
    correct_category = extract_category_from_osm_tags_enhanced(poi)
    
    # Update category if different
    current_category = poi.get("category", "")
    if current_category != correct_category:
        print(f"  🏷️ Fixed category: {current_category} → {correct_category} for {poi.get('name', 'Unknown')}")
        poi["category"] = correct_category
        poi["original_category"] = current_category  # Keep original for debugging
    
    return poi

def fix_category_mapping_batch_enhanced(pois: List[Dict]) -> List[Dict]:
    """
    Fix category mapping for a batch of POIs with enhanced logic.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of POIs with corrected categories
    """
    print(f"🏷️ ENHANCED CATEGORY MAPPING for {len(pois)} POIs")
    
    category_changes = {}
    fixed_pois = []
    
    for poi in pois:
        original_category = poi.get("category", "")
        fixed_poi = fix_category_mapping_enhanced(poi.copy())
        new_category = fixed_poi.get("category", "")
        
        # Track changes
        if original_category != new_category:
            change_key = f"{original_category} → {new_category}"
            category_changes[change_key] = category_changes.get(change_key, 0) + 1
        
        fixed_pois.append(fixed_poi)
    
    # Report changes
    if category_changes:
        print(f"📊 Enhanced category changes:")
        for change, count in category_changes.items():
            print(f"  {change}: {count} POIs")
    else:
        print(f"✅ No category changes needed")
    
    return fixed_pois

# OSM tag to category mapping (enhanced)
OSM_TAG_MAPPING = {
    "tourism": {
        "museum": "museum",
        "attraction": "landmark",
        "theme_park": "landmark",
        "zoo": "nature",
        "aquarium": "nature",
        "water_park": "landmark",
        "viewpoint": "landmark",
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
