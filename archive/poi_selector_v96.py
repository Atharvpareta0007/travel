"""
V9.6 POI Selector - Enforces category diversity during selection.
"""

from typing import List, Dict
from collections import defaultdict

# Category limits (max per itinerary)
CATEGORY_LIMITS = {
    'museum': 2,
    'landmark': 2, 
    'park': 2,
    'religious': 1,
    'market': 1,
    'viewpoint': 2,
    'restaurant': 999,  # No limit
    'cafe': 999,
    'shopping': 2,
    'entertainment': 2,
    'cultural': 2,
    'historical': 2,
    'natural': 2,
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
            return 'viewpoint'
        elif tourism in ['zoo', 'aquarium']:
            return 'entertainment'
        else:
            return 'cultural'
    
    # Historic tags
    if tags.get('historic'):
        return 'historical'
    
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
        return 'natural'
    
    # Leisure tags
    leisure = tags.get('leisure', '')
    if leisure in ['park', 'garden']:
        return 'park'
    
    # Default fallback
    return 'other'

def select_diverse_pois(pois: List[Dict], target_count: int, days: int = 1) -> List[Dict]:
    """
    Select POIs with strict category diversity enforcement.
    
    Args:
        pois: List of available POIs
        target_count: Target number of POIs to select
        days: Number of days in itinerary
        
    Returns:
        List of selected POIs with diverse categories
    """
    if not pois:
        return pois
    
    print(f"🎯 Selecting {target_count} diverse POIs across {days} days")
    
    # Categorize all POIs
    categorized_pois = defaultdict(list)
    for poi in pois:
        category = extract_category(poi)
        categorized_pois[category].append(poi)
    
    # Sort each category by importance
    for category, category_pois in categorized_pois.items():
        # Sort by authority_score or importance
        category_pois.sort(key=lambda x: x.get('authority_score', x.get('importance', 0)), reverse=True)
        categorized_pois[category] = category_pois
    
    print(f"📊 Available categories: {list(categorized_pois.keys())}")
    
    selected = []
    category_usage = defaultdict(int)
    
    # Calculate target per category
    target_per_category = max(1, target_count // len(CATEGORY_LIMITS))
    
    # First pass: Take top POIs from each category up to limits
    for category, limit in CATEGORY_LIMITS.items():
        if category in categorized_pois:
            available = categorized_pois[category]
            take_count = min(limit, target_per_category, len(available))
            
            for i in range(take_count):
                if i < len(available):
                    selected.append(available[i])
                    category_usage[category] += 1
            
            print(f"  {category}: took {take_count}/{len(available)} (limit: {limit})")
    
    # Second pass: Fill remaining slots with best remaining POIs
    if len(selected) < target_count:
        remaining_slots = target_count - len(selected)
        
        # Get all remaining POIs not already selected
        remaining_pois = []
        for category, category_pois in categorized_pois.items():
            limit = CATEGORY_LIMITS.get(category, 3)
            used = category_usage[category]
            available = [poi for poi in category_pois if poi not in selected]
            
            # Take POIs from this category if under limit
            can_take = min(len(available), limit - used)
            for i in range(can_take):
                remaining_pois.append(available[i])
                category_usage[category] += 1
        
        # Sort remaining by global importance
        remaining_pois.sort(key=lambda x: x.get('authority_score', x.get('importance', 0)), reverse=True)
        
        # Fill remaining slots
        for i in range(min(remaining_slots, len(remaining_pois))):
            selected.append(remaining_pois[i])
    
    # Final sort by authority score
    selected.sort(key=lambda x: x.get('authority_score', x.get('importance', 0)), reverse=True)
    
    # Report final distribution
    final_categories = defaultdict(int)
    for poi in selected:
        category = extract_category(poi)
        final_categories[category] += 1
    
    print(f"📊 Final category distribution: {dict(final_categories)}")
    print(f"📊 Diversity score: {len(final_categories)}/{len(CATEGORY_LIMITS)} categories used")
    
    # Validate diversity
    diversity_score = len(final_categories) / len(CATEGORY_LIMITS)
    if diversity_score < 0.4:  # At least 40% of available categories
        print(f"⚠️ LOW DIVERSITY: Only {diversity_score:.1%} of categories used")
    
    return selected[:target_count]

def validate_category_diversity(pois: List[Dict]) -> Dict:
    """
    Validate category diversity and return metrics.
    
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
    
    # Check violations
    violations = []
    for category, count in category_counts.items():
        limit = CATEGORY_LIMITS.get(category, 3)
        if count > limit:
            violations.append(f"{category}: {count}/{limit}")
    
    diversity_score = len(category_counts) / len(CATEGORY_LIMITS)
    
    return {
        'valid': len(violations) == 0,
        'violations': violations,
        'category_counts': dict(category_counts),
        'diversity_score': diversity_score,
        'total_pois': len(pois),
        'categories_used': len(category_counts),
        'categories_available': len(CATEGORY_LIMITS)
    }

def suggest_category_improvements(pois: List[Dict]) -> List[str]:
    """
    Suggest improvements to increase category diversity.
    
    Args:
        pois: Current POI selection
        
    Returns:
        List of improvement suggestions
    """
    validation = validate_category_diversity(pois)
    suggestions = []
    
    if validation['diversity_score'] < 0.5:
        suggestions.append("Add more diverse categories (currently using < 50% of available types)")
    
    # Check for missing major categories
    used_categories = set(validation['category_counts'].keys())
    major_categories = {'museum', 'park', 'landmark', 'cultural', 'natural'}
    missing_major = major_categories - used_categories
    
    if missing_major:
        suggestions.append(f"Consider adding major missing categories: {', '.join(missing_major)}")
    
    # Check for over-representation
    for violation in validation['violations']:
        suggestions.append(f"Reduce {violation} (exceeds limit)")
    
    return suggestions
