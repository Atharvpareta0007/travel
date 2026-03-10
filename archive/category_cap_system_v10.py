"""
V10.0 Category Cap System
Prevents museum-heavy itineraries with category caps.
"""

from typing import Dict, List, Set
from collections import defaultdict

# Category caps to prevent over-representation (updated for better diversity)
MAX_PER_CATEGORY = {
    "museum": 3,
    "landmark": 3,
    "heritage": 3,
    "culture": 2,
    "nature": 2,
    "market": 1,
    "family": 1,
    "sports": 1,
    "viewpoint": 1
}

# Minimum category requirements for diverse itineraries
MIN_CATEGORY_REQUIREMENTS = {
    "landmark": 1,
    "heritage": 1,
    "culture": 0,  # Optional
    "nature": 0,   # Optional
    "museum": 0    # Optional
}

class CategoryCapSystem:
    """
    System to enforce category caps and ensure diversity.
    """
    
    def __init__(self, max_days: int = 7):
        self.max_days = max_days
        self.category_usage: Dict[str, int] = defaultdict(int)
        self.category_pois: Dict[str, List[Dict]] = defaultdict(list)
        self.selection_log: List[Dict] = []
    
    def reset_for_new_itinerary(self):
        """Reset category tracking for new itinerary."""
        self.category_usage.clear()
        self.category_pois.clear()
        self.selection_log.clear()
        print(f"🏷️ Reset category cap system for new itinerary")
    
    def can_add_poi(self, poi: Dict) -> bool:
        """
        Check if POI can be added without exceeding category caps.
        
        Args:
            poi: POI dictionary
            
        Returns:
            True if POI can be added, False if would exceed cap
        """
        category = poi.get("category", "unknown").lower()
        
        # Check if category has a cap
        if category in MAX_PER_CATEGORY:
            current_usage = self.category_usage[category]
            max_allowed = MAX_PER_CATEGORY[category]
            
            if current_usage >= max_allowed:
                print(f"  ⚠️ Category cap reached: {category} ({current_usage}/{max_allowed})")
                return False
        
        return True
    
    def add_poi(self, poi: Dict, context: str = "selection") -> bool:
        """
        Add POI to category tracking.
        
        Args:
            poi: POI dictionary
            context: Context where POI was added
            
        Returns:
            True if successfully added
        """
        if not self.can_add_poi(poi):
            return False
        
        category = poi.get("category", "unknown").lower()
        poi_name = poi.get("name", "Unknown")
        
        # Update tracking
        self.category_usage[category] += 1
        self.category_pois[category].append(poi)
        
        # Log the addition
        log_entry = {
            'poi_name': poi_name,
            'category': category,
            'context': context,
            'category_usage_after': self.category_usage[category],
            'category_cap': MAX_PER_CATEGORY.get(category, 'unlimited')
        }
        self.selection_log.append(log_entry)
        
        print(f"  ✅ Added POI: {poi_name} ({category})")
        print(f"  📊 {category} usage: {self.category_usage[category]}/{MAX_PER_CATEGORY.get(category, 'unlimited')}")
        
        return True
    
    def apply_category_caps(self, pois: List[Dict], target_count: int) -> List[Dict]:
        """
        Apply category caps to POI selection.
        
        Args:
            pois: List of POI dictionaries
            target_count: Target number of POIs to select
            
        Returns:
            List of POIs respecting category caps
        """
        print(f"🏷️ APPLYING CATEGORY CAPS")
        print(f"  Target POIs: {target_count}")
        print(f"  Input POIs: {len(pois)}")
        
        # Reset for new selection
        self.reset_for_new_itinerary()
        
        # Sort POIs by score (assuming they have scores)
        sorted_pois = sorted(pois, key=lambda x: x.get('authority_score', 0), reverse=True)
        
        selected_pois = []
        skipped_pois = []
        
        for poi in sorted_pois:
            if len(selected_pois) >= target_count:
                break
            
            if self.add_poi(poi, "category_cap_selection"):
                selected_pois.append(poi)
            else:
                skipped_pois.append(poi)
        
        print(f"📊 Category cap results:")
        print(f"  Selected: {len(selected_pois)} POIs")
        print(f"  Skipped: {len(skipped_pois)} POIs")
        
        # Report category usage
        for category, usage in self.category_usage.items():
            if usage > 0:
                cap = MAX_PER_CATEGORY.get(category, 'unlimited')
                print(f"  {category}: {usage}/{cap}")
        
        return selected_pois
    
    def check_minimum_requirements(self) -> Dict[str, bool]:
        """
        Check if minimum category requirements are met.
        
        Returns:
            Dictionary of requirement fulfillment status
        """
        requirements_met = {}
        
        for category, min_required in MIN_CATEGORY_REQUIREMENTS.items():
            current_usage = self.category_usage.get(category, 0)
            requirements_met[category] = current_usage >= min_required
            
            if min_required > 0:
                status = "✅" if requirements_met[category] else "❌"
                print(f"  {status} {category}: {current_usage}/{min_required} (minimum)")
        
        return requirements_met
    
    def suggest_category_improvements(self, available_pois: List[Dict]) -> List[Dict]:
        """
        Suggest POIs to improve category diversity.
        
        Args:
            available_pois: List of available POIs not yet selected
            
        Returns:
            List of suggested POIs to improve diversity
        """
        requirements_met = self.check_minimum_requirements()
        suggestions = []
        
        for category, met in requirements_met.items():
            if not met and MIN_CATEGORY_REQUIREMENTS[category] > 0:
                # Find POIs of missing category
                category_pois = [poi for poi in available_pois 
                              if poi.get("category", "").lower() == category]
                
                if category_pois:
                    # Sort by score and suggest top ones
                    category_pois.sort(key=lambda x: x.get('authority_score', 0), reverse=True)
                    needed = MIN_CATEGORY_REQUIREMENTS[category] - self.category_usage.get(category, 0)
                    suggestions.extend(category_pois[:needed])
                    
                    print(f"  💡 Suggesting {needed} more {category} POIs")
        
        return suggestions
    
    def get_category_stats(self) -> Dict:
        """
        Get category usage statistics.
        
        Returns:
            Category statistics dictionary
        """
        return {
            'category_usage': dict(self.category_usage),
            'category_pois_count': {cat: len(pois) for cat, pois in self.category_pois.items()},
            'total_pois_selected': sum(self.category_usage.values()),
            'categories_used': len([cat for cat, usage in self.category_usage.items() if usage > 0]),
            'selection_log_size': len(self.selection_log)
        }

# Global category cap system instance
global_category_cap_system = CategoryCapSystem()

def reset_category_cap_system():
    """Reset the global category cap system."""
    global_category_cap_system.reset_for_new_itinerary()

def apply_category_caps(pois: List[Dict], target_count: int) -> List[Dict]:
    """
    Apply category caps to POI selection.
    
    Args:
        pois: List of POI dictionaries
        target_count: Target number of POIs to select
        
    Returns:
        List of POIs respecting category caps
    """
    return global_category_cap_system.apply_category_caps(pois, target_count)

def get_category_cap_stats() -> Dict:
    """Get current category cap statistics."""
    return global_category_cap_system.get_category_stats()
