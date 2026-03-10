"""
Feature 2 — Category Balancing Engine

Normalizes POI categories into travel groups and ensures diversity by
limiting items per category and requiring a minimum number of unique categories.
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

# Category normalization map
GROUP_MAPPING = {
    "palace": "landmark",
    "castle": "landmark",
    "fort": "landmark",
    "monument": "landmark",
    "historic": "landmark",
    "tourism": "landmark",
    "attraction": "landmark",
    
    "museum": "museum",
    "art_gallery": "museum",
    "gallery": "museum",
    
    "park": "nature",
    "garden": "nature",
    "nature_reserve": "nature",
    "national_park": "nature",
    "forest": "nature",
    "lake": "nature",
    "river": "nature",
    "waterfall": "nature",
    "beach": "nature",
    "beach_resort": "nature",
    "coast": "nature",
    "zoo": "nature",
    "aquarium": "nature",
    
    "market": "market",
    "marketplace": "market",
    "bazaar": "market",
    "shop": "market",
    "shopping": "market",
    
    "temple": "religious",
    "church": "religious",
    "mosque": "religious",
    "shrine": "religious",
    "gurudwara": "religious",
    "synagogue": "religious",
    "place_of_worship": "religious",
    
    "viewpoint": "viewpoint"
}

def normalize_to_travel_group(poi: Dict) -> str:
    """Map OSM tags/category to travel groups."""
    category = (poi.get("category") or "").lower()
    tags = poi.get("tags", {})
    
    # 1. Direct Category Match
    if category in GROUP_MAPPING:
        return GROUP_MAPPING[category]
    
    # 2. Tag Matching
    for tag_key in ["tourism", "historic", "natural", "leisure", "amenity"]:
        val = tags.get(tag_key, "").lower()
        if val in GROUP_MAPPING:
            return GROUP_MAPPING[val]
            
    # 3. Special Cases
    if poi.get("is_religious"):
        return "religious"
        
    return poi.get("type", "experience") # Default to experience for everything else

def balance_categories(pois: List[Dict], max_per_category: int = 2) -> List[Dict]:
    """
    Ensure category diversity in a list of POIs (e.g., for a single day).
    
    Rules:
    - max_per_category = 2
    - Ensure unique categories where possible.
    """
    if not pois:
        return []
        
    balanced = []
    category_counts = {}
    
    # Ensure all POIs have a travel_group
    for poi in pois:
        poi["travel_group"] = normalize_to_travel_group(poi)
        
    # Sort POIs by priority (higher first, but respect landmark boost)
    # landmark_boost POIs should stay first to ensure they survive
    sorted_pois = sorted(pois, key=lambda x: (x.get("landmark_boost", False), x.get("v8_final_score", 0)), reverse=True)
    
    for poi in sorted_pois:
        group = poi["travel_group"]
        
        # Mandatory Survive Rule for Landmarks with boost
        if poi.get("landmark_boost", False):
            balanced.append(poi)
            category_counts[group] = category_counts.get(group, 0) + 1
            continue
            
        # Apply cap for other POIs
        if category_counts.get(group, 0) < max_per_category:
            balanced.append(poi)
            category_counts[group] = category_counts.get(group, 0) + 1
            
    # Diversity Log
    unique_groups = set(p.get("travel_group") for p in balanced)
    
    print(f"=== CATEGORY BALANCER ===")
    print(f"Balanced count: {len(balanced)} from {len(pois)}")
    print(f"Unique categories: {len(unique_groups)}")
    print(f"=========================")
    
    return balanced
def ensure_minimum_diversity(pois: List[Dict], global_pool: List[Dict], min_cats: int = 4) -> List[Dict]:
    """
    V9.3 Fix 2: If a set of POIs (one day) has fewer than min_cats unique categories,
    pull high-quality POIs from missing categories in the global pool.
    """
    if not pois:
        return pois
        
    unique_groups = set(p.get("travel_group") for p in pois)
    # Count experience as a group if present
    if any(p.get("is_experience") for p in pois):
        unique_groups.add("experience")

    if len(unique_groups) >= min_cats:
        return pois
        
    print(f"⚠️ Low diversity detected ({len(unique_groups)}). Injecting missing categories...")
    
    # Identify missing groups from global pool
    all_global_groups = {}
    for p in global_pool:
        group = p.get("travel_group") or normalize_to_travel_group(p)
        p["travel_group"] = group
        if group not in all_global_groups:
            all_global_groups[group] = []
        all_global_groups[group].append(p)
        
    missing_groups = [g for g in all_global_groups if g not in unique_groups]
    missing_groups.sort(key=lambda g: len(all_global_groups[g]), reverse=True) # Try biggest pools first
    
    added_count = 0
    current_ids = {p.get("id") for p in pois}
    
    for group in missing_groups:
        if len(unique_groups) >= min_cats:
            break
            
        # Get best POI from this group not already in day
        candidates = sorted(all_global_groups[group], key=lambda x: x.get("v8_final_score", 0), reverse=True)
        for cand in candidates:
            if cand.get("id") not in current_ids:
                pois.append(cand)
                unique_groups.add(group)
                current_ids.add(cand.get("id"))
                added_count += 1
                break
                
    print(f"✅ Injected {added_count} POIs to reach {len(unique_groups)} categories.")
    return pois
