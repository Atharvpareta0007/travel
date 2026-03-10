"""
V14 Diversity Guard — Ensures balanced itinerary composition.

Daily category caps:
  max_landmarks  = 2
  max_museums    = 1
  max_parks      = 1
  max_experiences = 1
  max_restaurants = 2
"""

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# ── Category groupings ──
_LANDMARK_CATS = {"monument", "fort", "palace", "castle", "ruins"}
_MUSEUM_CATS = {"museum", "art_gallery"}
_PARK_CATS = {"park", "garden", "viewpoint", "waterfall"}
_EXPERIENCE_CATS = {"experience"}
_RESTAURANT_CATS = {"restaurant"}

# ── Daily caps ──
_DAILY_LIMITS = {
    "landmark": 2,
    "museum": 1,
    "park": 1,
    "experience": 1,
    "restaurant": 2,
    "other": 3,  # uncategorized
}


def _classify(poi: Dict) -> str:
    """Classify a POI into a diversity group."""
    cat = poi.get("category", "attraction")
    if cat in _LANDMARK_CATS:
        return "landmark"
    if cat in _MUSEUM_CATS:
        return "museum"
    if cat in _PARK_CATS:
        return "park"
    if cat in _EXPERIENCE_CATS:
        return "experience"
    if cat in _RESTAURANT_CATS:
        return "restaurant"
    return "other"


def apply_diversity_guard(
    day_pois: List[Dict],
    target_count: int = 5,
) -> List[Dict]:
    """
    Apply diversity caps to a single day's POIs.

    Reorders POIs to maximize category diversity while respecting caps.
    """
    if len(day_pois) <= 1:
        return day_pois

    # Group by diversity class
    groups: Dict[str, List[Dict]] = {k: [] for k in _DAILY_LIMITS}
    for poi in day_pois:
        cls = _classify(poi)
        groups[cls].append(poi)

    # Sort each group by score (highest first)
    for cls in groups:
        groups[cls].sort(key=lambda p: -(p.get("final_score", 0) + p.get("authority_score", 0)))

    # Pick from each group up to limit
    selected = []
    for cls, limit in _DAILY_LIMITS.items():
        for poi in groups.get(cls, [])[:limit]:
            selected.append(poi)
            if len(selected) >= target_count:
                break
        if len(selected) >= target_count:
            break

    # If under target, fill from remaining
    if len(selected) < target_count:
        selected_ids = {id(p) for p in selected}
        remaining = [p for p in day_pois if id(p) not in selected_ids]
        remaining.sort(key=lambda p: -(p.get("final_score", 0)))
        for poi in remaining:
            if len(selected) >= target_count:
                break
            selected.append(poi)

    return selected[:target_count]


def apply_diversity_to_days(
    day_clusters: List[List[Dict]],
    target_per_day: int = 5,
) -> List[List[Dict]]:
    """Apply diversity guard to all days."""
    result = []
    for day_idx, pois in enumerate(day_clusters):
        guarded = apply_diversity_guard(pois, target_per_day)
        result.append(guarded)

    logger.info(
        f"[DIVERSITY_GUARD] Applied to {len(day_clusters)} days, "
        f"sizes: {[len(d) for d in result]}"
    )
    return result
