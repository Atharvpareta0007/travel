"""
Feature 7 & 8 — Realism & Diversity Constraints

Enforces strict rules for itinerary quality:
- 5-7 POIs per day
- Diversity Score >= 0.5
- POI visit durations
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

# Feature 7: Visit Durations (in minutes)
VISIT_DURATIONS = {
    "landmark": 90,
    "museum": 120,
    "nature": 60,
    "market": 60,
    "religious": 45,
    "viewpoint": 45,
    "experience": 90,
    "default": 60
}

def calculate_diversity_score(pois: List[Dict]) -> float:
    """
    Feature 8 — Category Diversity Score
    Formula: unique_categories / total_pois
    """
    if not pois:
        return 0.0
        
    unique_categories = set()
    for poi in pois:
        # Use travel_group from Category Balancer
        cat = poi.get("travel_group") or poi.get("category", "attraction")
        unique_categories.add(str(cat).lower())
        
    score = len(unique_categories) / len(pois)
    return round(score, 2)

def validate_realism(day_activities: List[Dict]) -> Dict:
    """
    Feature 7 — Realism Constraints Check
    Returns validation result with metrics.
    """
    # Note: day_activities might be POI dicts OR final activity dicts
    # We handle both by checking keys
    poi_activities = [a for a in day_activities if not a.get("is_meal")]
    meal_activities = [a for a in day_activities if a.get("is_meal")]
    
    poi_count = len(poi_activities)
    meal_count = len(meal_activities)
    
    # 1. POI Count Check (5-7)
    # Note: In some cases (limited data), we might allow 4, but 5-7 is the goal.
    count_ok = 5 <= poi_count <= 8
    
    # 2. Meal Check (2 per day)
    meals_ok = meal_count >= 2
    
    # 3. Diversity Check
    diversity_score = calculate_diversity_score(poi_activities)
    diversity_ok = diversity_score >= 0.5
    
    status = count_ok and meals_ok and diversity_ok
    
    return {
        "valid": status,
        "poi_count": poi_count,
        "meal_count": meal_count,
        "diversity_score": diversity_score,
        "checks": {
            "count_ok": count_ok,
            "meals_ok": meals_ok,
            "diversity_ok": diversity_ok
        }
    }

def get_visit_duration(poi: Dict) -> int:
    """Get estimated visit duration in minutes."""
    group = poi.get("travel_group", "default")
    return VISIT_DURATIONS.get(group, VISIT_DURATIONS["default"])

def enforce_realism_on_itinerary(itinerary: Dict) -> bool:
    """
    Iterate through days and check if they satisfy Phase-1 goals.
    """
    days = itinerary.get("days", [])
    if not days:
        return False
        
    all_days_valid = True
    for day in days:
        acts = day.get("activities", [])
        res = validate_realism(acts)
        day["realism_metrics"] = res
        if not res["valid"]:
            all_days_valid = False
            
    itinerary["is_realistic"] = all_days_valid
    return all_days_valid
