"""
V14 Itinerary Validator — Pre-return validation layer.

Ensures:
  - len(days) > 0
  - Each day >= 4 activities
  - No duplicate POIs across days
  - No overlapping times within a day
  - No unnamed locations
"""

import logging
from typing import List, Dict, Any, Tuple

logger = logging.getLogger(__name__)


def validate_itinerary(itinerary: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate itinerary before returning to client.

    Returns:
        (is_valid, message) tuple
    """
    days = itinerary.get("days", [])

    # Check 1: Has days
    if not days:
        return False, "No days in itinerary"

    all_poi_names = set()
    total_landmarks = 0
    categories_seen = set()

    for d in days:
        day_num = d.get("day", "?")
        activities = d.get("activities", [])

        # Check 2: Minimum activities (Production: 5)
        if len(activities) < 5:
            return False, f"Day {day_num}: only {len(activities)} activities (min 5)"

        for act in activities:
            name = act.get("name", "")
            # Check 3: No unnamed locations
            if not name or name.strip() == "" or name == "Unknown":
                return False, f"Day {day_num}: unnamed activity found"
            
            # Check 4: Uniqueness
            name_lower = name.lower().strip()
            if name_lower in all_poi_names and not act.get("is_meal"):
                return False, f"Duplicate POI detected: {name}"
            all_poi_names.add(name_lower)
            
            # Landmark counting
            if act.get("is_global_landmark") or act.get("authority_score", 0) > 80:
                total_landmarks += 1
            
            # Category tracking
            cat = act.get("category")
            if cat: categories_seen.add(cat)

        # Check 5: No overlapping times
        for i in range(len(activities) - 1):
            curr_end = activities[i].get("end_time", "00:00")
            next_start = activities[i + 1].get("time", "23:59")
            if curr_end > next_start:
                return False, f"Day {day_num}: time overlap — '{activities[i].get('name')}'"

    # Check 6: Global Landmark Guarantee (>= 2)
    if total_landmarks < 2:
        return False, f"Itinerary lacks global landmarks (found {total_landmarks}, need 2)"

    # Check 7: Category Balance (>= 3 unique categories for diversity)
    if len(categories_seen) < 3:
        return False, f"Itinerary lacks category diversity (only {len(categories_seen)} categories)"

    return True, "OK"

    return True, "OK"


def get_validation_report(itinerary: Dict[str, Any]) -> Dict[str, Any]:
    """Get a detailed validation report for debugging."""
    days = itinerary.get("days", [])
    is_valid, msg = validate_itinerary(itinerary)

    report = {
        "valid": is_valid,
        "message": msg,
        "total_days": len(days),
        "activities_per_day": [len(d.get("activities", [])) for d in days],
        "total_activities": sum(len(d.get("activities", [])) for d in days),
    }

    # Check uniqueness
    all_names = []
    for d in days:
        for act in d.get("activities", []):
            if not act.get("is_meal"):
                all_names.append(act.get("name", ""))

    report["unique_pois"] = len(set(n.lower() for n in all_names))
    report["total_pois"] = len(all_names)

    return report
