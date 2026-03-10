"""
V9.7 Category Balancer - Prioritizes diversity without discarding POIs.
"""

from typing import List, Dict, Set
from collections import defaultdict

# Major categories for diversity prioritization
MAJOR_CATEGORIES = [
    'landmark',
    'museum', 
    'culture',
    'experience',
    'nature',
    'park',
    'religious',
    'market',
    'shopping',
    'entertainment'
]

# Category caps to prevent over-representation
MAX_MUSEUMS = 3
CATEGORY_CAPS = {
    'museum': MAX_MUSEUMS,
    'landmark': 2,
    'religious': 2,
    'park': 2,
    'market': 2,
    'shopping': 2,
    'entertainment': 2,
    'nature': 2,
    'culture': 3,
    'experience': 3
}

def extract_category(poi: Dict) -> str:
    """Extract category from POI with multiple fallback methods."""
    
    # Try explicit category field
    category = poi.get('category')
    if category:
        return category.lower()
    
    # Try type field
    category = poi.get('type')
    if category:
        return category.lower()
    
    # Try to infer from tags
    tags = poi.get('tags', {})
    
    # Tourism tags
    tourism = tags.get('tourism', '')
    if tourism:
        if tourism in ['museum', 'gallery']:
            return 'museum'
        elif tourism in ['attraction', 'monument']:
            return 'landmark'
        elif tourism in ['park', 'garden']:
            return 'park'
        elif tourism in ['viewpoint']:
            return 'nature'
        elif tourism in ['zoo', 'aquarium']:
            return 'entertainment'
        else:
            return 'culture'
    
    # Historic tags
    if tags.get('historic'):
        return 'culture'
    
    # Amenity tags
    amenity = tags.get('amenity', '')
    if amenity:
        if amenity in ['restaurant', 'cafe', 'bar']:
            return 'restaurant'
        elif amenity in ['place_of_worship']:
            return 'religious'
        elif amenity in ['marketplace']:
            return 'market'
    
    # Natural tags
    if tags.get('natural'):
        return 'nature'
    
    # Leisure tags
    leisure = tags.get('leisure', '')
    if leisure in ['park', 'garden']:
        return 'park'
    
    # Default fallback
    return 'other'

def apply_category_diversity_boost(pois: List[Dict]) -> List[Dict]:
    """
    Apply category diversity boosting without discarding POIs.
    Reduces score priority instead of removing POIs.
    
    Args:
        pois: List of POIs with authority scores
        
    Returns:
        List of POIs with adjusted scores for diversity
    """
    if not pois:
        return pois
    
    print(f"🎯 CATEGORY DIVERSITY BOOST: {len(pois)} POIs")
    
    # Categorize all POIs
    categorized_pois = defaultdict(list)
    for poi in pois:
        category = extract_category(poi)
        categorized_pois[category].append(poi)
    
    print(f"📊 Found categories: {list(categorized_pois.keys())}")
    
    # Count POIs per category
    category_counts = {cat: len(pois_list) for cat, pois_list in categorized_pois.items()}
    print(f"📊 Category counts: {category_counts}")
    
    # Apply diversity boosting
    boosted_pois = []
    
    for poi in pois:
        category = extract_category(poi)
        base_score = poi.get('authority_score', poi.get('importance', 0))
        
        # Calculate diversity boost
        category_count = category_counts.get(category, 0)
        total_pois = len(pois)
        
        # Boost underrepresented categories
        if category in MAJOR_CATEGORIES:
            # Major categories get higher boost
            diversity_boost = (total_pois - category_count) / total_pois * 50
        else:
            # Other categories get smaller boost
            diversity_boost = (total_pois - category_count) / total_pois * 20
        
        # Apply landmark score boost
        if category == 'landmark':
            diversity_boost += 500  # Additional boost for iconic landmarks
            print(f"  🏛️ Landmark boost applied to {poi.get('name', 'Unknown')}")
        
        # Apply boost (don't reduce scores, only boost)
        final_score = base_score + diversity_boost
        
        # Update POI with boosted score
        poi['diversity_boost'] = diversity_boost
        poi['final_score'] = final_score
        
        boosted_pois.append(poi)
    
    # Sort by final score (base + diversity boost)
    boosted_pois.sort(key=lambda x: x.get('final_score', 0), reverse=True)
    
    print(f"🎯 Applied diversity boosts to {len(boosted_pois)} POIs")
    
    return boosted_pois

def select_diverse_pois_new(pois: List[Dict], target_count: int, days: int = 1) -> List[Dict]:
    """
    New POI selection algorithm prioritizing category diversity.
    
    Step 1: Select 1 POI from each major category
    Step 2: Fill remaining slots with highest score POIs
    
    Args:
        pois: List of available POIs
        target_count: Target number of POIs to select
        days: Number of days in itinerary
        
    Returns:
        List of selected POIs with diverse categories
    """
    if not pois:
        return pois
    
    print(f"🎯 NEW POI SELECTION: {len(pois)} → {target_count} POIs")
    
    # Apply diversity boosting first
    boosted_pois = apply_category_diversity_boost(pois)
    
    # Categorize boosted POIs
    categorized_pois = defaultdict(list)
    for poi in boosted_pois:
        category = extract_category(poi)
        categorized_pois[category].append(poi)
    
    selected = []
    used_pois = set()
    category_counts = defaultdict(int)
    
    # Step 1: Select 1 POI from each major category (respecting caps)
    print("🎯 STEP 1: Selecting 1 POI from each major category")
    for category in MAJOR_CATEGORIES:
        if category in categorized_pois:
            # Check category cap
            if category_counts[category] >= CATEGORY_CAPS.get(category, 3):
                print(f"  ⚠️ Category cap reached for {category} ({CATEGORY_CAPS.get(category, 3)})")
                continue
                
            # Get highest scoring POI from this category
            category_pois = categorized_pois[category]
            # Sort by final score
            category_pois.sort(key=lambda x: x.get('final_score', 0), reverse=True)
            
            # Select top POI if not already used
            for poi in category_pois:
                poi_id = poi.get('poi_id') or poi.get('name', '')
                if poi_id not in used_pois:
                    selected.append(poi)
                    used_pois.add(poi_id)
                    category_counts[category] += 1
                    print(f"  ✓ Selected {category}: {poi.get('name', 'Unknown')}")
                    break
    
    print(f"📊 After Step 1: {len(selected)} POIs selected")
    
    # Step 2: Fill remaining slots with highest score POIs (respecting caps)
    remaining_slots = target_count - len(selected)
    if remaining_slots > 0:
        print(f"🎯 STEP 2: Filling {remaining_slots} remaining slots with highest scores")
        
        # Get all remaining POIs sorted by final score
        remaining_pois = [poi for poi in boosted_pois 
                         if (poi.get('poi_id') or poi.get('name', '')) not in used_pois]
        remaining_pois.sort(key=lambda x: x.get('final_score', 0), reverse=True)
        
        # Fill remaining slots
        for i in range(min(remaining_slots, len(remaining_pois))):
            poi = remaining_pois[i]
            category = extract_category(poi)
            
            # Check category cap
            if category_counts[category] >= CATEGORY_CAPS.get(category, 3):
                print(f"  ⚠️ Skipping {poi.get('name', 'Unknown')} - category cap reached for {category}")
                continue
            
            selected.append(poi)
            used_pois.add(poi.get('poi_id') or poi.get('name', ''))
            category_counts[category] += 1
            print(f"  ✓ Added {category}: {poi.get('name', 'Unknown')}")
    
    # Final sort by final score
    selected.sort(key=lambda x: x.get('final_score', 0), reverse=True)
    
    # Report final distribution
    print(f"📊 Final category distribution: {dict(category_counts)}")
    print(f"📊 Diversity score: {len(category_counts)}/{len(MAJOR_CATEGORIES)} categories used")
    
    return selected[:target_count]

def validate_category_diversity_new(pois: List[Dict]) -> Dict:
    """
    Validate category diversity with new requirements.
    
    Args:
        pois: List of POIs to validate
        
    Returns:
        Dictionary with validation metrics
    """
    if not pois:
        return {'valid': False, 'error': 'No POIs provided'}
    
    category_counts = defaultdict(int)
    for poi in pois:
        category = extract_category(poi)
        category_counts[category] += 1
    
    unique_categories = len(category_counts)
    total_pois = len(pois)
    
    # New validation requirements
    valid = total_pois >= 4 and unique_categories >= 3
    
    return {
        'valid': valid,
        'total_pois': total_pois,
        'unique_categories': unique_categories,
        'category_counts': dict(category_counts),
        'requirements': {
            'min_pois': 4,
            'min_categories': 3,
            'pois_met': total_pois >= 4,
            'categories_met': unique_categories >= 3
        }
    }
