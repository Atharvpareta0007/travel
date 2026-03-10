"""
V9.6 Category Manager - Enforces POI diversity and prevents repetitive results.
"""

from collections import defaultdict
from typing import List, Dict, Set

# Category limits (max per itinerary)
CATEGORY_LIMITS = {
    'museum': 2,
    'landmark': 2,
    'park': 2,
    'religious': 1,
    'market': 1,
    'viewpoint': 2,
    'restaurant': 999,  # No limit for restaurants
    'cafe': 999,
    'shopping': 2,
    'entertainment': 2,
    'cultural': 2,
    'historical': 2,
    'natural': 2,
    'experience': 3  # Allow more experiences
}

class CategoryTracker:
    """Tracks category usage across the entire itinerary."""
    
    def __init__(self):
        self.usage = defaultdict(int)
        self.used_pois: Set[str] = set()
        self.day_usage: Dict[int, defaultdict] = defaultdict(lambda: defaultdict(int))
    
    def can_add(self, poi: Dict, day_num: int = None) -> bool:
        """
        Check if POI can be added based on category limits.
        
        Args:
            poi: POI dictionary
            day_num: Day number for day-specific tracking
            
        Returns:
            True if POI can be added
        """
        category = self._get_category(poi)
        poi_id = self._get_poi_id(poi)
        
        # Never repeat same POI
        if poi_id in self.used_pois:
            return False
        
        # Check global category limit
        global_limit = CATEGORY_LIMITS.get(category, 3)  # Default: 3 per category
        if self.usage[category] >= global_limit:
            return False
        
        # Check day-specific limit (optional)
        if day_num is not None:
            day_limit = min(global_limit, 2)  # Max 2 per day per category
            if self.day_usage[day_num][category] >= day_limit:
                return False
        
        return True
    
    def add(self, poi: Dict, day_num: int = None) -> None:
        """
        Mark POI as used.
        
        Args:
            poi: POI dictionary
            day_num: Day number for day-specific tracking
        """
        category = self._get_category(poi)
        poi_id = self._get_poi_id(poi)
        
        self.usage[category] += 1
        self.used_pois.add(poi_id)
        
        if day_num is not None:
            self.day_usage[day_num][category] += 1
    
    def get_stats(self) -> Dict:
        """Get current usage statistics."""
        return {
            'global_usage': dict(self.usage),
            'total_pois_used': len(self.used_pois),
            'day_usage': {day: dict(usage) for day, usage in self.day_usage.items()}
        }
    
    def get_remaining_capacity(self, category: str) -> int:
        """Get remaining capacity for a category."""
        limit = CATEGORY_LIMITS.get(category, 3)
        used = self.usage[category]
        return max(0, limit - used)
    
    def reset(self) -> None:
        """Reset tracker for new itinerary."""
        self.usage.clear()
        self.used_pois.clear()
        self.day_usage.clear()
    
    def _get_category(self, poi: Dict) -> str:
        """Extract category from POI."""
        # Try multiple category fields
        category = poi.get('category')
        if not category:
            category = poi.get('type')
        if not category:
            # Try to infer from tags
            tags = poi.get('tags', {})
            if tags.get('tourism'):
                category = tags['tourism']
            elif tags.get('amenity'):
                category = tags['amenity']
            elif tags.get('historic'):
                category = 'historical'
            else:
                category = 'other'
        
        return category.lower()
    
    def _get_poi_id(self, poi: Dict) -> str:
        """Generate unique POI identifier."""
        name = poi.get('name', '').strip()
        lat = poi.get('lat', 0)
        lon = poi.get('lon', 0)
        return f"{name}_{lat}_{lon}"

def select_diverse_pois(pois: List[Dict], count: int, days: int = 1) -> List[Dict]:
    """
    Select POIs with category diversity enforcement.
    
    Args:
        pois: List of available POIs
        count: Target number of POIs to select
        days: Number of days in itinerary
        
    Returns:
        List of selected POIs with diverse categories
    """
    tracker = CategoryTracker()
    selected = []
    
    # Sort by importance first
    pois_sorted = sorted(pois, key=lambda x: x.get('importance', x.get('authority_score', 0)), reverse=True)
    
    # Calculate target per day
    target_per_day = count // days if days > 0 else count
    
    print(f"📊 Selecting {count} diverse POIs across {days} days (target: {target_per_day}/day)")
    
    # Try to distribute POIs across days
    for day in range(1, days + 1):
        day_target = target_per_day
        if day == days:  # Last day gets remaining
            day_target = count - len(selected)
        
        day_selected = 0
        
        for poi in pois_sorted:
            if len(selected) >= count:
                break
            
            if day_selected >= day_target:
                break
            
            if tracker.can_add(poi, day_num=day):
                selected.append(poi)
                tracker.add(poi, day_num=day)
                day_selected += 1
        
        print(f"  Day {day}: Selected {day_selected} POIs")
    
    # If we still need more POIs, ignore day constraints
    if len(selected) < count:
        remaining = count - len(selected)
        print(f"  Adding {remaining} more POIs (ignoring day constraints)")
        
        for poi in pois_sorted:
            if len(selected) >= count:
                break
            
            if tracker.can_add(poi):
                selected.append(poi)
                tracker.add(poi)
    
    print(f"📊 Category diversity: {tracker.get_stats()}")
    return selected

def validate_category_balance(pois: List[Dict]) -> Dict:
    """
    Validate category balance and return metrics.
    
    Args:
        pois: List of POIs to validate
        
    Returns:
        Dictionary with validation results
    """
    tracker = CategoryTracker()
    
    for poi in pois:
        tracker.add(poi)
    
    stats = tracker.get_stats()
    global_usage = stats['global_usage']
    
    # Check for category violations
    violations = []
    for category, limit in CATEGORY_LIMITS.items():
        if limit < 999:  # Skip unlimited categories
            used = global_usage.get(category, 0)
            if used > limit:
                violations.append(f"{category}: {used}/{limit}")
    
    # Calculate diversity score
    total_categories = len([cat for cat, count in global_usage.items() if count > 0])
    max_possible_categories = len(CATEGORY_LIMITS)
    diversity_score = total_categories / max_possible_categories
    
    return {
        'valid': len(violations) == 0,
        'violations': violations,
        'global_usage': global_usage,
        'total_categories': total_categories,
        'diversity_score': diversity_score,
        'total_pois': len(pois)
    }

def suggest_category_improvements(pois: List[Dict]) -> List[str]:
    """
    Suggest improvements to increase category diversity.
    
    Args:
        pois: Current POI selection
        
    Returns:
        List of suggestions
    """
    validation = validate_category_balance(pois)
    suggestions = []
    
    if validation['diversity_score'] < 0.5:
        suggestions.append("Add more diverse categories (currently using < 50% of available types)")
    
    # Check for missing popular categories
    used_categories = set(validation['global_usage'].keys())
    popular_categories = {'museum', 'park', 'restaurant', 'landmark', 'cultural'}
    missing_popular = popular_categories - used_categories
    
    if missing_popular:
        suggestions.append(f"Consider adding popular missing categories: {', '.join(missing_popular)}")
    
    # Check for over-representation
    for violation in validation['violations']:
        suggestions.append(f"Reduce {violation} (exceeds limit)")
    
    return suggestions

# Global instance for use across the pipeline
category_tracker = CategoryTracker()
