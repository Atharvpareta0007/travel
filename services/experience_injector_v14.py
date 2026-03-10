"""
V14 Experience Injector — Fill gaps in days with generic travel experiences.

If a day has fewer than min_activities POIs, inject curated experiences
to ensure the traveler always has things to do.
"""

import logging
import random
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# Experience templates indexed by interest
_EXPERIENCE_TEMPLATES = {
    "food": [
        {"name": "Street Food Walk", "category": "experience", "duration_min": 90,
         "description": "Explore local street food stalls and taste authentic flavors."},
        {"name": "Local Market Visit", "category": "experience", "duration_min": 60,
         "description": "Wander through a vibrant local market and discover regional specialties."},
        {"name": "Cooking Class Experience", "category": "experience", "duration_min": 120,
         "description": "Learn to cook a signature local dish with a local chef."},
    ],
    "culture": [
        {"name": "Heritage Walk", "category": "experience", "duration_min": 90,
         "description": "Walk through the historic quarter and learn about local heritage."},
        {"name": "Artisan Workshop Visit", "category": "experience", "duration_min": 60,
         "description": "Visit local artisans and see traditional craftsmanship up close."},
        {"name": "Cultural Performance", "category": "experience", "duration_min": 90,
         "description": "Enjoy a traditional cultural performance or folk dance."},
    ],
    "nature": [
        {"name": "Sunrise Walk", "category": "experience", "duration_min": 60,
         "description": "Start your day with a peaceful sunrise walk through a scenic area."},
        {"name": "Sunset Point Visit", "category": "experience", "duration_min": 60,
         "description": "End the day at a scenic spot to watch the sunset."},
        {"name": "Nature Trail", "category": "experience", "duration_min": 90,
         "description": "Explore a nearby nature trail and enjoy the local flora."},
    ],
    "general": [
        {"name": "Cafe Exploration", "category": "experience", "duration_min": 60,
         "description": "Discover a charming local cafe and enjoy the atmosphere."},
        {"name": "Evening Stroll", "category": "experience", "duration_min": 45,
         "description": "Take a leisurely evening stroll through the city center."},
        {"name": "Photo Walk", "category": "experience", "duration_min": 60,
         "description": "Capture the city's most photogenic spots on a dedicated walk."},
        {"name": "Local Market Visit", "category": "experience", "duration_min": 60,
         "description": "Browse through local shops and markets for unique finds."},
        {"name": "Neighborhood Discovery", "category": "experience", "duration_min": 90,
         "description": "Wander through a lively neighborhood and soak in the local vibe."},
    ],
}


def inject_experiences(
    day_clusters: List[List[Dict]],
    interests: List[str] = None,
    min_activities: int = 4,
) -> List[List[Dict[str, Any]]]:
    """
    Inject experiences into days that have fewer than min_activities POIs.

    If the pool of unique experiences is exhausted, resets for the next day
    to ensure every day has enough activities.
    """
    interests = interests or []
    used_global = set()
    injected_total = 0

    # Build experience pool from interests + general
    pool = []
    for interest in interests:
        pool.extend(_EXPERIENCE_TEMPLATES.get(interest.lower(), []))
    pool.extend(_EXPERIENCE_TEMPLATES["general"])

    result = []
    for day_idx, day_pois in enumerate(day_clusters):
        current = list(day_pois)
        needed = min_activities - len(current)

        if needed > 0:
            # Per-day tracking (allow reuse if global pool exhausted)
            used_this_day = set()

            for exp_template in pool:
                if needed <= 0:
                    break
                exp_name = exp_template["name"]

                # Skip if already used THIS day
                if exp_name in used_this_day:
                    continue
                # Skip if already used globally (prefer fresh), unless we have no choice
                if exp_name in used_global:
                    continue

                exp = exp_template.copy()
                # Make name unique per day
                exp["name"] = f"{exp_name} (Day {day_idx + 1})" if exp_name in used_global else exp_name

                if current:
                    avg_lat = sum(p.get("lat", 0) for p in current if p.get("lat")) / max(len(current), 1)
                    avg_lon = sum(p.get("lon", 0) for p in current if p.get("lon")) / max(len(current), 1)
                    exp["lat"] = avg_lat + random.uniform(-0.005, 0.005) if avg_lat else 0
                    exp["lon"] = avg_lon + random.uniform(-0.005, 0.005) if avg_lon else 0
                else:
                    exp["lat"] = 0
                    exp["lon"] = 0

                exp["is_experience"] = True
                current.append(exp)
                used_this_day.add(exp_name)
                used_global.add(exp_name)
                needed -= 1
                injected_total += 1

            # If still not enough, allow reusing from global pool
            if needed > 0:
                for exp_template in pool:
                    if needed <= 0:
                        break
                    exp_name = exp_template["name"]
                    if exp_name in used_this_day:
                        continue

                    exp = exp_template.copy()
                    exp["name"] = f"{exp_name} (Day {day_idx + 1})"
                    exp["lat"] = 0
                    exp["lon"] = 0
                    exp["is_experience"] = True
                    current.append(exp)
                    used_this_day.add(exp_name)
                    needed -= 1
                    injected_total += 1

        result.append(current)

    logger.info(f"[EXPERIENCE_INJECTOR] Injected {injected_total} experiences across {len(day_clusters)} days")
    return result
