"""
V9.6 Category Balancer with Safety Guards
Ensures balanced POI selection while maintaining minimum quality thresholds.
"""

from typing import List, Dict, Set
from collections import defaultdict, Counter

# V9.6 Safety limits
MAX_PER_CATEGORY = 2
MIN_TOTAL_POIS = 5
CATEGORY_WEIGHTS = {
    "heritage": 1.2,
    "nature": 1.0,
    "food": 0.8,
    "culture": 1.1,
    "adventure": 0.9,
    "shopping": 0.7,
    "nightlife": 0.6,
    "local": 1.0
}

def extract_poi_category(poi: Dict) -> str:
    """Extract primary category from POI tags and metadata."""
    
    tags = poi.get("tags", {})
    
    # Direct category mapping
    if tags.get("tourism") == "museum" or tags.get("historic"):
        return "heritage"
    elif tags.get("natural") or tags.get("leisure") in ["park", "garden"]:
        return "nature"
    elif tags.get("amenity") in ["restaurant", "cafe", "bar"]:
        return "food"
    elif tags.get("tourism") in ["artwork", "gallery"]:
        return "culture"
    elif tags.get("tourism") in ["viewpoint", "trail"]:
        return "adventure"
    elif tags.get("shop"):
        return "shopping"
    elif tags.get("amenity") in ["bar", "pub", "nightclub"]:
        return "nightlife"
    
    # Fallback to tourism tag
    tourism = tags.get("tourism", "")
    if tourism:
        return "culture"  # Default tourism to culture
    
    return "local"  # Default fallback

def apply_category_balancer_v96(pois: List[Dict], target_count: int = 10, interests: List[str] = None) -> List[Dict]:
    """
    V9.6: Apply category balancing with safety guards.
    Ensures diverse POI selection while maintaining minimum quality.
    """
    
    if not pois:
        return pois
    
    interests = interests or []
    print(f"⚖️ CATEGORY BALANCER V9.6")
    print(f"Input: {len(pois)} POIs → Target: {target_count}")
    
    # Extract categories
    categorized_pois = defaultdict(list)
    for poi in pois:
        category = extract_poi_category(poi)
        categorized_pois[category].append(poi)
    
    print(f"Categories found: {list(categorized_pois.keys())}")
    
    # Calculate category quotas
    total_categories = len(categorized_pois)
    base_quota = max(1, target_count // total_categories)
    
    # Apply interest-based weighting
    weighted_quotas = {}
    for category, category_pois in categorized_pois.items():
        weight = CATEGORY_WEIGHTS.get(category, 1.0)
        
        # Boost weight if category matches interests
        if any(interest.lower() in category.lower() for interest in interests):
            weight *= 1.5
        
        quota = min(MAX_PER_CATEGORY, max(1, int(base_quota * weight)))
        weighted_quotas[category] = quota
    
    print(f"Category quotas: {dict(weighted_quotas)}")
    
    # Select POIs by category
    balanced_pois = []
    
    for category, quota in weighted_quotas.items():
        category_pois = categorized_pois[category]
        
        # Sort by authority score within category
        sorted_pois = sorted(category_pois, key=lambda x: x.get("authority_score", 0), reverse=True)
        
        # Take top POIs for this category
        selected = sorted_pois[:quota]
        balanced_pois.extend(selected)
        
        print(f"  {category}: {len(selected)}/{len(category_pois)} (quota: {quota})")
    
    # Sort final selection by authority score
    balanced_pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
    
    # V9.6 SAFETY GUARD: Ensure minimum POI count
    if len(balanced_pois) < MIN_TOTAL_POIS:
        print(f"⚠️ SAFETY GUARD: Only {len(balanced_pois)} POIs, restoring top priority POIs")
        
        # Get all POIs sorted by authority
        all_sorted = sorted(pois, key=lambda x: x.get("authority_score", 0), reverse=True)
        
        # Add top POIs until we reach minimum
        current_names = {poi.get("name", "") for poi in balanced_pois}
        
        for poi in all_sorted:
            if len(balanced_pois) >= MIN_TOTAL_POIS:
                break
            
            if poi.get("name", "") not in current_names:
                balanced_pois.append(poi)
                current_names.add(poi.get("name", ""))
        
        print(f"  Restored to {len(balanced_pois)} POIs")
    
    # Final trim to target count
    if len(balanced_pois) > target_count:
        balanced_pois = balanced_pois[:target_count]
    
    # Category distribution report
    final_categories = Counter(extract_poi_category(poi) for poi in balanced_pois)
    print(f"Final distribution: {dict(final_categories)}")
    print(f"Output: {len(balanced_pois)} POIs")
    print(f"========================")
    
    return balanced_pois

def validate_category_balance(pois: List[Dict]) -> Dict:
    """Validate category balance and return metrics."""
    
    if not pois:
        return {"valid": False, "error": "No POIs provided"}
    
    categories = [extract_poi_category(poi) for poi in pois]
    category_counts = Counter(categories)
    
    # Check for category over-representation
    overrepresented = {cat: count for cat, count in category_counts.items() 
                      if count > MAX_PER_CATEGORY}
    
    # Check minimum total
    total_valid = len(pois) >= MIN_TOTAL_POIS
    
    metrics = {
        "valid": total_valid and len(overrepresented) == 0,
        "total_pois": len(pois),
        "category_counts": dict(category_counts),
        "overrepresented": overrepresented,
        "meets_minimum": total_valid,
        "diversity_score": len(category_counts) / len(pois) if pois else 0
    }
    
    return metrics

def emergency_balance_restore(pois: List[Dict], target_count: int) -> List[Dict]:
    """
    Emergency restore function if category balancing fails.
    Simply returns top POIs by authority score.
    """
    
    print(f"🚨 EMERGENCY BALANCE RESTORE")
    print(f"Falling back to top {target_count} POIs by authority score")
    
    sorted_pois = sorted(pois, key=lambda x: x.get("authority_score", 0), reverse=True)
    return sorted_pois[:target_count]
