"""
V9.7 POI Selector - Implements the correct selection algorithm.
"""

from typing import List, Dict
from services.category_balancer_v97 import select_diverse_pois_new, validate_category_diversity_new

def select_pois_v97(pois: List[Dict], target_count: int, days: int = 1) -> List[Dict]:
    """
    V9.7 POI selection with correct algorithm.
    
    Step 1: Select 1 POI from each major category
    Step 2: Fill remaining slots with highest score POIs
    
    Args:
        pois: List of available POIs
        target_count: Target number of POIs to select
        days: Number of days in itinerary
        
    Returns:
        List of selected POIs with diverse categories
    """
    return select_diverse_pois_new(pois, target_count, days)

def validate_pois_v97(pois: List[Dict]) -> Dict:
    """
    Validate POI selection with new requirements.
    
    Args:
        pois: List of POIs to validate
        
    Returns:
        Dictionary with validation results
    """
    return validate_category_diversity_new(pois)
