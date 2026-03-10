"""
V14 LLM Formatter — Sequential scheduling + category balancing.

Fix 5: Dynamic time slots (start = prev_end + 15min)
Fix 6: Category balancer (2 landmarks, 1 cultural, 1 experience, 1 restaurant per day)

Output schema matches frontend:
  { destination, title, tagline, overview, days: [{ day, title, theme, activities }] }
"""

import logging
from typing import List, Dict, Any
from collections import Counter

logger = logging.getLogger(__name__)

# ── Category → theme mapping ──
_CATEGORY_THEMES = {
    "monument": "Heritage & History",
    "fort": "Heritage & History",
    "palace": "Heritage & History",
    "museum": "Arts & Culture",
    "temple": "Spiritual Journey",
    "park": "Nature & Outdoors",
    "garden": "Nature & Outdoors",
    "viewpoint": "Scenic Views",
    "waterfall": "Nature & Outdoors",
    "market": "Local Life & Shopping",
    "art_gallery": "Arts & Culture",
    "restaurant": "Culinary Journey",
    "experience": "Local Experiences",
    "attraction": "City Exploration",
}

# ── Category → frontend display category ──
_FRONTEND_CATEGORY = {
    "monument": "sightseeing",
    "fort": "sightseeing",
    "palace": "sightseeing",
    "museum": "sightseeing",
    "temple": "sightseeing",
    "park": "nature",
    "garden": "nature",
    "viewpoint": "nature",
    "waterfall": "nature",
    "market": "shopping",
    "art_gallery": "sightseeing",
    "restaurant": "food",
    "experience": "entertainment",
    "attraction": "sightseeing",
}

# ── Category roles for balancing ──
_LANDMARK_CATS = {"monument", "fort", "palace"}
_CULTURAL_CATS = {"museum", "temple", "art_gallery"}
_EXPERIENCE_CATS = {"experience", "park", "garden", "viewpoint", "waterfall", "market", "attraction"}


def _derive_day_theme(activities: List[Dict]) -> str:
    """Derive a day theme from the dominant category."""
    if not activities:
        return "City Exploration"
    cats = [a.get("category", "attraction") for a in activities if not a.get("is_meal")]
    if not cats:
        return "City Exploration"
    counter = Counter(cats)
    dominant = counter.most_common(1)[0][0]
    return _CATEGORY_THEMES.get(dominant, "City Exploration")


def _add_minutes(time_str: str, minutes: int) -> str:
    """Add minutes to a HH:MM time string."""
    h, m = map(int, time_str.split(":"))
    total = h * 60 + m + minutes
    return f"{(total // 60) % 24:02d}:{total % 60:02d}"


def _calc_duration_str(start: str, end: str) -> str:
    """Calculate human-readable duration from time range."""
    try:
        sh, sm = map(int, start.split(":"))
        eh, em = map(int, end.split(":"))
        total_min = (eh * 60 + em) - (sh * 60 + sm)
        if total_min <= 0:
            return "1 hour"
        hours = total_min / 60
        if hours == int(hours):
            return f"{int(hours)} hour{'s' if int(hours) != 1 else ''}"
        return f"{hours:.1f} hours"
    except Exception:
        return "1 hour"


def _generate_description(poi: Dict, city_name: str) -> str:
    """Generate a template-based description for a POI."""
    name = poi.get("name", "Location")
    cat = poi.get("category", "attraction")
    templates = {
        "monument": f"Visit {name}, a historic monument representing the rich cultural heritage of {city_name}.",
        "fort": f"Explore {name}, a magnificent fortress with panoramic views and fascinating history.",
        "palace": f"Step into the grandeur of {name}, showcasing exquisite architecture and royal heritage.",
        "museum": f"Discover {name}, featuring curated exhibits that tell the story of the region.",
        "temple": f"Experience the spiritual atmosphere of {name}, an important place of worship.",
        "park": f"Enjoy the natural beauty of {name}, a perfect spot for a relaxing break.",
        "garden": f"Stroll through {name}, a beautifully maintained garden offering peaceful surroundings.",
        "viewpoint": f"Take in breathtaking views from {name}, one of the best vantage points in the area.",
        "market": f"Immerse yourself in the vibrant atmosphere of {name} and discover local goods and street food.",
        "restaurant": f"Savor delicious cuisine at {name}, known for its authentic local flavors.",
        "experience": poi.get("description", f"Enjoy this unique experience in {city_name}."),
        "attraction": f"Visit {name}, a popular attraction in {city_name}.",
    }
    return templates.get(cat, f"Visit {name} in {city_name}.")


def _balance_day_pois(pois: List[Dict], target: int = 5) -> List[Dict]:
    """
    Fix 6: Category balancer.
    Reorder POIs to target: 2 landmarks, 1 cultural, 1 experience, rest fill.
    """
    if len(pois) <= 1:
        return pois

    landmarks = [p for p in pois if p.get("category") in _LANDMARK_CATS]
    culturals = [p for p in pois if p.get("category") in _CULTURAL_CATS]
    experiences = [p for p in pois if p.get("category") in _EXPERIENCE_CATS]

    balanced = []
    used = set()

    # Pick up to 2 landmarks
    for p in landmarks[:2]:
        balanced.append(p)
        used.add(id(p))

    # Pick 1 cultural
    for p in culturals:
        if id(p) not in used:
            balanced.append(p)
            used.add(id(p))
            break

    # Pick 1 experience
    for p in experiences:
        if id(p) not in used:
            balanced.append(p)
            used.add(id(p))
            break

    # Fill remaining from highest-scored unused
    remaining = [p for p in pois if id(p) not in used]
    remaining.sort(key=lambda x: -(x.get("final_score", 0)))
    for p in remaining:
        if len(balanced) >= target:
            break
        balanced.append(p)

    return balanced[:target]


def format_itinerary(
    day_clusters: List[List[Dict]],
    day_restaurants: List[List[Dict]],
    city_info: Dict,
    traveler_type: str = "solo",
    interests: List[str] = None,
) -> Dict[str, Any]:
    """
    Format raw day clusters + restaurants into frontend-compatible JSON.

    Fix 5: Sequential time slots (start = prev_end + 15min)
    Fix 6: Category-balanced activity ordering
    """
    interests = interests or []
    city_name = city_info.get("name", "Unknown")
    days_output = []

    for day_idx, pois in enumerate(day_clusters):
        day_num = day_idx + 1
        activities = []

        # Non-restaurant POIs
        non_restaurant_pois = [p for p in pois if p.get("category") != "restaurant"]
        restaurants = day_restaurants[day_idx] if day_idx < len(day_restaurants) else []

        # Fix 6: Balance categories
        non_restaurant_pois = _balance_day_pois(non_restaurant_pois, target=5)

        # Fix 5: Sequential scheduling
        current_time = "09:00"
        activity_duration = 90  # minutes
        gap = 15  # minutes between activities
        poi_index = 0
        lunch_inserted = False
        dinner_inserted = False

        for poi in non_restaurant_pois:
            # Check if it's lunch time (after 2 activities, around 12:30)
            ch, cm = map(int, current_time.split(":"))
            current_minutes = ch * 60 + cm

            if not lunch_inserted and current_minutes >= 12 * 60 and restaurants:
                # Insert lunch
                lunch_end = _add_minutes(current_time, 60)
                lunch_rest = restaurants[0]
                lunch_name = lunch_rest.get("name", "Local Restaurant")
                activities.append({
                    "time": current_time,
                    "end_time": lunch_end,
                    "name": lunch_name,
                    "place_name": lunch_name,
                    "location": lunch_name,
                    "description": f"Enjoy lunch at {lunch_name}.",
                    "category": "food",
                    "lat": lunch_rest.get("lat", 0),
                    "lon": lunch_rest.get("lon", 0),
                    "duration": "1 hour",
                    "is_meal": True,
                    "cuisine": lunch_rest.get("cuisine", ""),
                })
                current_time = _add_minutes(lunch_end, gap)
                lunch_inserted = True

            # Add POI activity
            end_time = _add_minutes(current_time, activity_duration)
            poi_name = poi.get("name", "Unknown")
            activities.append({
                "time": current_time,
                "end_time": end_time,
                "name": poi_name,
                "place_name": poi_name,
                "location": poi_name,
                "description": _generate_description(poi, city_name),
                "category": _FRONTEND_CATEGORY.get(poi.get("category", "attraction"), "sightseeing"),
                "lat": poi.get("lat", 0),
                "lon": poi.get("lon", 0),
                "duration": _calc_duration_str(current_time, end_time),
                "is_meal": False,
                "tip": poi.get("tip", ""),
            })

            if poi.get("poi_id"):
                activities[-1]["poi_id"] = poi["poi_id"]
            if poi.get("is_experience"):
                activities[-1]["is_experience"] = True

            current_time = _add_minutes(end_time, gap)

        # Insert dinner
        if restaurants and not dinner_inserted:
            dinner_rest = restaurants[1] if len(restaurants) >= 2 else restaurants[0]
            dinner_name = dinner_rest.get("name", "Local Restaurant")
            # Ensure dinner is at 19:00 or later
            ch, cm = map(int, current_time.split(":"))
            if ch * 60 + cm < 19 * 60:
                current_time = "19:00"
            dinner_end = _add_minutes(current_time, 90)
            activities.append({
                "time": current_time,
                "end_time": dinner_end,
                "name": dinner_name,
                "place_name": dinner_name,
                "location": dinner_name,
                "description": f"End the day with dinner at {dinner_name}.",
                "category": "food",
                "lat": dinner_rest.get("lat", 0),
                "lon": dinner_rest.get("lon", 0),
                "duration": "1.5 hours",
                "is_meal": True,
                "cuisine": dinner_rest.get("cuisine", ""),
            })

        # Sort by time (should already be sequential)
        activities.sort(key=lambda a: a.get("time", "23:59"))

        # Derive theme
        theme = _derive_day_theme(pois)

        days_output.append({
            "day": day_num,
            "title": f"Day {day_num}: {theme}",
            "theme": f"{theme} — {city_name}",
            "activities": activities,
        })

    # Build trip metadata
    interest_str = " & ".join(i.title() for i in interests[:2]) if interests else "Exploration"
    trip_theme = f"{interest_str} in {city_name}"

    result = {
        "destination": city_name,
        "title": f"Your {len(days_output)}-Day Trip to {city_name}",
        "tagline": f"A curated {traveler_type} itinerary for {city_name}",
        "overview": f"Experience the best of {city_name} with this carefully crafted "
                    f"{len(days_output)}-day itinerary designed for {traveler_type} travelers. "
                    f"Covering {interest_str.lower()}, this trip balances must-see landmarks with hidden gems.",
        "traveler_type": traveler_type,
        "bestFor": [traveler_type.title(), "AI Enhanced", "Fresh"],
        "summary": {
            "trip_theme": trip_theme,
            "traveler_type": traveler_type,
            "total_days": len(days_output),
            "interests": interests,
        },
        "days": days_output,
        "tips": [
            {"icon": "💡", "tip": f"Carry water and comfortable shoes for exploring {city_name}."},
            {"icon": "🌤️", "tip": "Check weather before outdoor activities."},
            {"icon": "📱", "tip": "Download offline maps for navigation."},
        ],
    }

    logger.info(
        f"[ITINERARY_GENERATED] {len(days_output)} days, "
        f"{sum(len(d['activities']) for d in days_output)} total activities"
    )
    return result
