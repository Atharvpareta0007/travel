"""
V14 LLM Structurer — Convert raw itinerary data into structured travel descriptions.

Does NOT invent POIs. Only describes selected POIs with:
  - Activity descriptions with cultural context
  - Travel tips
  - Sequential time scheduling (start = prev_end + 15min)
  - Frontend-compatible JSON output
"""

import logging
from typing import List, Dict, Any
from collections import Counter

logger = logging.getLogger(__name__)

# ── Category → theme ──
_CATEGORY_THEMES = {
    "monument": "Heritage & History", "fort": "Heritage & History",
    "palace": "Heritage & History", "castle": "Heritage & History",
    "ruins": "Ancient Discovery", "museum": "Arts & Culture",
    "temple": "Spiritual Journey", "park": "Nature & Outdoors",
    "garden": "Nature & Outdoors", "viewpoint": "Scenic Views",
    "waterfall": "Nature & Outdoors", "market": "Local Life & Shopping",
    "art_gallery": "Arts & Culture", "restaurant": "Culinary Journey",
    "experience": "Local Experiences", "attraction": "City Exploration",
}

# ── Category → frontend display ──
_FRONTEND_CATEGORY = {
    "monument": "sightseeing", "fort": "sightseeing", "palace": "sightseeing",
    "castle": "sightseeing", "ruins": "sightseeing", "museum": "sightseeing",
    "temple": "sightseeing", "park": "nature", "garden": "nature",
    "viewpoint": "nature", "waterfall": "nature", "market": "shopping",
    "art_gallery": "sightseeing", "restaurant": "food",
    "experience": "entertainment", "attraction": "sightseeing",
}


def _derive_day_theme(pois: List[Dict]) -> str:
    """Derive theme from dominant category."""
    cats = [p.get("category", "attraction") for p in pois if not p.get("is_meal")]
    if not cats:
        return "City Exploration"
    dominant = Counter(cats).most_common(1)[0][0]
    return _CATEGORY_THEMES.get(dominant, "City Exploration")


def _add_minutes(time_str: str, minutes: int) -> str:
    """Add minutes to HH:MM string."""
    h, m = map(int, time_str.split(":"))
    total = h * 60 + m + minutes
    return f"{(total // 60) % 24:02d}:{total % 60:02d}"


def _calc_duration_str(start: str, end: str) -> str:
    """Human-readable duration."""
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
    """
    LLM-style template description with cultural context.
    Does NOT invent locations — only describes the selected POI.
    """
    name = poi.get("name", "Location")
    cat = poi.get("category", "attraction")
    is_landmark = poi.get("is_global_landmark", False)

    landmark_prefix = "Must-see: " if is_landmark else ""

    templates = {
        "monument": f"{landmark_prefix}Visit {name}, a historic monument showcasing the rich cultural heritage of {city_name}. A perfect spot for history enthusiasts.",
        "fort": f"{landmark_prefix}Explore {name}, a magnificent fortress offering panoramic views and centuries of fascinating history.",
        "palace": f"{landmark_prefix}Step into {name}, where exquisite architecture meets royal heritage in a grand setting.",
        "castle": f"{landmark_prefix}Discover {name}, a historic castle with impressive fortifications and storied past.",
        "ruins": f"{landmark_prefix}Walk through the ancient ruins of {name}, a window into the region's distant past.",
        "museum": f"{landmark_prefix}Explore {name}, featuring curated exhibits that tell the story of the region's art and culture.",
        "temple": f"Experience the spiritual atmosphere of {name}, an important place of worship and architectural beauty.",
        "park": f"Enjoy the natural beauty of {name}, a peaceful green space perfect for a relaxing break.",
        "garden": f"Stroll through {name}, a beautifully maintained garden offering tranquil surroundings.",
        "viewpoint": f"Take in breathtaking panoramic views from {name}, one of the best vantage points in {city_name}.",
        "market": f"Immerse yourself in the vibrant atmosphere of {name} — discover local goods, street food, and authentic souvenirs.",
        "restaurant": f"Savor authentic local cuisine at {name}, known for its distinctive flavors and warm hospitality.",
        "experience": poi.get("description", f"Enjoy this unique local experience in {city_name}."),
        "attraction": f"{landmark_prefix}Visit {name}, a popular attraction that captures the essence of {city_name}.",
    }

    return templates.get(cat, f"Visit {name} in {city_name}.")


def _generate_tip(poi: Dict, city_name: str) -> str:
    """Generate a travel tip for the activity."""
    cat = poi.get("category", "attraction")
    tips = {
        "monument": "Best visited in the morning for fewer crowds and better photos.",
        "fort": "Wear comfortable shoes — there's a lot of walking and climbing involved.",
        "palace": "Check for guided tour timings to get the most out of your visit.",
        "museum": "Allow at least 1-2 hours to fully explore the exhibits.",
        "temple": "Dress modestly and remove shoes before entering.",
        "park": "Carry water and sunscreen, especially during summer months.",
        "market": "Bargain politely — and try the street food for an authentic experience.",
        "restaurant": "Ask locals for their favorite dishes for the most authentic flavors.",
        "viewpoint": "Visit during golden hour for the most spectacular views.",
    }
    return tips.get(cat, f"Enjoy your time exploring {city_name}!")


def structure_itinerary(
    day_clusters: List[List[Dict]],
    day_restaurants: List[List[Dict]],
    city_info: Dict,
    traveler_type: str = "solo",
    interests: List[str] = None,
    is_regeneration: bool = False,
) -> Dict[str, Any]:
    """
    Structure raw day clusters into frontend-compatible JSON.

    Sequential scheduling: start_time = prev_end_time + 15min
    """
    interests = interests or []
    city_name = city_info.get("name", "Unknown")
    days_output = []

    for day_idx, pois in enumerate(day_clusters):
        day_num = day_idx + 1
        activities = []

        non_restaurant = [p for p in pois if p.get("category") != "restaurant"]
        restaurants = day_restaurants[day_idx] if day_idx < len(day_restaurants) else []

        # Sequential time scheduling
        current_time = "09:00"
        activity_duration = 90
        gap = 15
        lunch_inserted = False

        for poi in non_restaurant:
            h, m = map(int, current_time.split(":"))
            current_min = h * 60 + m

            # Auto-insert lunch around 12:30
            if not lunch_inserted and current_min >= 12 * 60 + 15 and restaurants:
                lunch_end = _add_minutes(current_time, 60)
                rest = restaurants[0]
                rest_name = rest.get("name", "Local Restaurant")
                activities.append({
                    "time": current_time, "end_time": lunch_end,
                    "name": rest_name, "place_name": rest_name, "location": rest_name,
                    "description": f"Enjoy lunch at {rest_name} — savor local flavors and recharge.",
                    "category": "food",
                    "lat": rest.get("lat", 0), "lon": rest.get("lon", 0),
                    "duration": "1 hour", "is_meal": True,
                    "cuisine": rest.get("cuisine", ""),
                    "tip": "Ask the staff for the chef's special or popular local dishes.",
                })
                current_time = _add_minutes(lunch_end, gap)
                lunch_inserted = True

            # Add POI
            end_time = _add_minutes(current_time, activity_duration)
            poi_name = poi.get("name", "Unknown")
            activities.append({
                "time": current_time, "end_time": end_time,
                "name": poi_name, "place_name": poi_name, "location": poi_name,
                "description": _generate_description(poi, city_name),
                "category": _FRONTEND_CATEGORY.get(poi.get("category", "attraction"), "sightseeing"),
                "lat": poi.get("lat", 0), "lon": poi.get("lon", 0),
                "duration": _calc_duration_str(current_time, end_time),
                "is_meal": False,
                "tip": _generate_tip(poi, city_name),
            })
            if poi.get("is_global_landmark"):
                activities[-1]["is_global_landmark"] = True
            if poi.get("is_experience"):
                activities[-1]["is_experience"] = True

            current_time = _add_minutes(end_time, gap)

        # Dinner at 19:00+
        if restaurants:
            dinner_rest = restaurants[1] if len(restaurants) >= 2 else restaurants[0]
            dinner_name = dinner_rest.get("name", "Local Restaurant")
            h, m = map(int, current_time.split(":"))
            if h * 60 + m < 19 * 60:
                current_time = "19:00"
            dinner_end = _add_minutes(current_time, 90)
            activities.append({
                "time": current_time, "end_time": dinner_end,
                "name": dinner_name, "place_name": dinner_name, "location": dinner_name,
                "description": f"End the day with dinner at {dinner_name} — a perfect way to wind down.",
                "category": "food",
                "lat": dinner_rest.get("lat", 0), "lon": dinner_rest.get("lon", 0),
                "duration": "1.5 hours", "is_meal": True,
                "cuisine": dinner_rest.get("cuisine", ""),
                "tip": "Try the local specialty for a memorable dining experience.",
            })

        activities.sort(key=lambda a: a.get("time", "23:59"))
        theme = _derive_day_theme(pois)

        days_output.append({
            "day": day_num,
            "title": f"Day {day_num}: {theme}",
            "theme": f"{theme} — {city_name}",
            "activities": activities,
        })

    interest_str = " & ".join(i.title() for i in interests[:2]) if interests else "Exploration"

    return {
        "destination": city_name,
        "title": f"Your {len(days_output)}-Day Trip to {city_name}",
        "tagline": f"A curated {traveler_type} itinerary for {city_name}",
        "overview": (
            f"Experience the best of {city_name} with this carefully crafted "
            f"{len(days_output)}-day itinerary designed for {traveler_type} travelers. "
            f"Covering {interest_str.lower()}, this trip balances must-see landmarks with hidden gems."
        ),
        "traveler_type": traveler_type,
        "bestFor": [traveler_type.title(), "AI Enhanced", "Fresh"],
        "summary": {
            "trip_theme": f"{interest_str} in {city_name}",
            "traveler_type": traveler_type,
            "total_days": len(days_output),
            "interests": interests,
        },
        "days": days_output,
        "tips": [
            {"icon": "💡", "tip": f"Carry water and comfortable shoes for exploring {city_name}."},
            {"icon": "🌤️", "tip": "Check weather before outdoor activities."},
            {"icon": "📱", "tip": "Download offline maps for navigation in areas with weak signal."},
        ],
    }
