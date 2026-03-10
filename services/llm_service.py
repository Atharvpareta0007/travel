"""
LLM Formatting Service — Generates descriptions, themes, and overviews.

Pluggable interface:
  - Default: Uses existing Ollama-based engine (EntityLockedLLMWrapper)
  - Fallback: Template-based formatting (no LLM required)

The LLM ONLY generates:
  - Activity descriptions (2 sentences)
  - Day themes
  - Trip overview / tagline

It does NOT decide routing, scheduling, or POI selection.
"""

import json
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


# ── Category → theme display mapping ─────────────────────────
_CATEGORY_THEMES = {
    "monument": "Cultural Discovery",
    "heritage": "Heritage Walk",
    "fort": "Historical Exploration",
    "palace": "Royal Heritage",
    "museum": "Cultural Discovery",
    "memorial": "History & Heritage",
    "temple": "Spiritual Journey",
    "mosque": "Spiritual Journey",
    "church": "Spiritual Journey",
    "archaeological_site": "Ancient Discoveries",
    "park": "Nature & Serenity",
    "garden": "Nature & Serenity",
    "viewpoint": "Scenic Vistas",
    "market": "Markets & Shopping",
    "gallery": "Art & Culture",
    "restaurant": "Culinary Journey",
    "food": "Culinary Journey",
    "attraction": "City Exploration",
}

# ── Category → frontend mapping ──────────────────────────────
_FRONTEND_CATEGORY_MAP = {
    "monument": "sightseeing",
    "landmark": "landmark",
    "heritage": "sightseeing",
    "fort": "sightseeing",
    "palace": "sightseeing",
    "museum": "museum",
    "memorial": "sightseeing",
    "archaeological_site": "sightseeing",
    "gallery": "museum",
    "temple": "temple",
    "mosque": "mosque",
    "church": "church",
    "religious": "religious",
    "nature": "nature",
    "park": "nature",
    "garden": "nature",
    "viewpoint": "nature",
    "market": "shopping",
    "shopping": "shopping",
    "experience": "experience",
    "restaurant": "food",
    "food": "food",
    "entertainment": "entertainment",
    "attraction": "sightseeing",
}


def _calc_duration_str(start: str, end: str) -> str:
    """Convert '08:00'/'09:30' → '1.5 hours'."""
    try:
        sh, sm = map(int, start.split(":"))
        eh, em = map(int, end.split(":"))
        mins = (eh * 60 + em) - (sh * 60 + sm)
        if mins <= 0:
            return "1 hour"
        hours = mins / 60
        if hours == int(hours):
            return f"{int(hours)} hour{'s' if hours > 1 else ''}"
        return f"{hours:.1f} hours"
    except Exception:
        return "1.5 hours"


def _format_time_12h(t24: str) -> str:
    """Convert '14:30' → '2:30 PM'."""
    try:
        h, m = map(int, t24.split(":"))
        suffix = "AM" if h < 12 else "PM"
        h12 = h if h <= 12 else h - 12
        if h12 == 0:
            h12 = 12
        return f"{h12}:{m:02d} {suffix}"
    except Exception:
        return t24


def _derive_day_theme(activities: List[Dict]) -> str:
    """Derive a day theme from dominant category."""
    from collections import Counter
    cats = [a.get("category", "") for a in activities if not a.get("is_meal")]
    if not cats:
        return "Exploration"
    top = Counter(cats).most_common(1)[0][0]
    return _CATEGORY_THEMES.get(top, "City Exploration")


class LLMFormattingService:
    """
    Formats scheduler output into the frontend-compatible JSON schema.

    Uses template-based formatting by default. Optionally calls LLM
    for richer descriptions when available.
    """

    def __init__(self, use_llm: bool = False, llm_enhancer=None):
        self.use_llm = use_llm
        self.llm_enhancer = llm_enhancer

    @staticmethod
    def normalize_schedule(schedule, destination=None):
        """
        Normalize schedule format for formatter compatibility.
        
        Args:
            schedule: Schedule object (list or dict)
            destination: City name for fallback
            
        Returns:
            Normalized schedule dict
        """
        # DEBUG: Check input
        print(f"🔍 DEBUG normalize: input type: {type(schedule)}")
        if isinstance(schedule, dict):
            print(f"🔍 DEBUG normalize: input keys: {list(schedule.keys())}")
            days = schedule.get("days", [])
            print(f"🔍 DEBUG normalize: input days count: {len(days)}")
        
        if isinstance(schedule, list):
            return {
                "city": destination or "Unknown",
                "days": schedule
            }
        
        if isinstance(schedule, dict):
            return {
                "city": schedule.get("city", destination or "Unknown"),
                "days": schedule.get("days", [])
            }
        
        return {
            "city": destination or "Unknown",
            "days": []
        }

    def format_itinerary(
        self,
        schedule: Dict[str, Any],
        traveler_type: str,
        interests: List[str]
    ) -> Dict[str, Any]:
        """
        Transform scheduler output into frontend-ready JSON.
        
        Input: scheduler output with days[].activities[]
        Output: frontend schema with title, tagline, days[].activities[]
        """
        # Normalize schedule format
        normalized_schedule = self.normalize_schedule(schedule)
        
        # DEBUG: Check normalized schedule
        print(f"🔍 DEBUG LLM: normalized_schedule type: {type(normalized_schedule)}")
        if isinstance(normalized_schedule, dict):
            print(f"🔍 DEBUG LLM: normalized_schedule keys: {list(normalized_schedule.keys())}")
            days = normalized_schedule.get("days", [])
            print(f"🔍 DEBUG LLM: normalized days count: {len(days)}")
            if isinstance(days, list) and len(days) > 0:
                print(f"🔍 DEBUG LLM: first day keys: {list(days[0].keys())}")
        
        city = normalized_schedule.get("city", "Unknown")
        num_days = len(normalized_schedule.get("days", []))
        interests = interests or []

        # Build frontend days
        frontend_days = []
        
        # Defensive check: ensure days data exists
        days_data = normalized_schedule.get("days", [])
        if not isinstance(days_data, list):
            days_data = []
        
        for day_data in days_data:
            day_num = day_data.get("day", 1)
            day_city = day_data.get("city", city)
            activities = []
            
            # Defensive check: ensure activities data exists
            day_activities = day_data.get("activities", [])
            if not isinstance(day_activities, list):
                day_activities = []

            for act in day_activities:
                # Use fallback for name and category
                name = act.get("name") or act.get("place_name") or "Unknown"
                cat = (act.get("category") or act.get("type") or "attraction").lower()
                frontend_cat = _FRONTEND_CATEGORY_MAP.get(cat, "sightseeing")
                is_meal = act.get("is_meal", False)
                
                # Ensure required fields exist
                time = act.get("time", "08:00")
                end_time = act.get("end_time", "09:30")
                duration = _calc_duration_str(time, end_time)
                location = act.get("location", day_city)
                poi_id = act.get("poi_id")

                # Generate description
                desc = act.get("description", "")
                if not desc:
                    if is_meal:
                        desc = f"Savor authentic cuisine at {name}, a popular dining spot among locals and travelers in {day_city}."
                    else:
                        theme_word = _CATEGORY_THEMES.get(cat, "fascinating")
                        desc = f"Explore {name}, a {theme_word.lower()} destination that showcases the best of {day_city}."

                activities.append({
                    "time": _format_time_12h(time),
                    "duration": duration,
                    "name": name,
                    "description": desc,
                    "location": location,
                    "category": frontend_cat,
                    "poi_id": poi_id,
                    "is_meal": is_meal,
                })

            theme = _derive_day_theme(day_data.get("activities", []))

            frontend_days.append({
                "day": day_num,
                "title": f"Day {day_num}: {theme}",
                "theme": f"{day_city} — {theme}" if day_city != city else theme,
                "activities": activities,
            })

        # LLM enhancement (optional)
        if self.use_llm and self.llm_enhancer:
            frontend_days = self._enhance_with_llm(
                frontend_days, city, traveler_type, interests
            )

        # Build top-level metadata
        interest_tags = interests[:3] if interests else ["Culture", "Heritage"]
        best_for = [t.replace("🏛️ ", "").replace("🍜 ", "").replace("🌿 ", "")
                     .replace("📜 ", "").replace("🛍️ ", "").replace("🌙 ", "")
                     .replace("🧗 ", "").replace("🤝 ", "")
                     for t in interest_tags]

        tips = [
            {"icon": "💡", "tip": f"Book major attractions in {city} in advance to avoid queues."},
            {"icon": "🌤️", "tip": "Check the weather before planning outdoor activities."},
            {"icon": "💳", "tip": "Carry cash for local markets and street food vendors."},
            {"icon": "🗣️", "tip": "Learn a few local phrases — locals appreciate the effort!"},
        ]

        return {
            "title": f"{city} Explorer — {num_days} Day{'s' if num_days > 1 else ''} Itinerary",
            "destination": city,
            "tagline": f"A curated {num_days}-day journey through the best of {city}, tailored for the {traveler_type} traveler.",
            "overview": f"This {num_days}-day itinerary covers the top landmarks, hidden gems, and culinary highlights of {city}. Every activity is backed by verified local data and authority signals from our enrichment pipeline.",
            "bestFor": best_for,
            "tips": tips,
            "days": frontend_days,
            "version": "v4",
        }
        
        return validate_itinerary_response(response)

def validate_itinerary_response(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate final itinerary response to ensure it meets minimum requirements.
    
    Args:
        data: Itinerary response data
        
    Returns:
        Validated itinerary data
    """
    # Ensure basic structure
    if "days" not in data:
        data["days"] = []
    
    if not isinstance(data["days"], list):
        data["days"] = []
    
    # Ensure each day has required fields
    for day in data["days"]:
        if "activities" not in day:
            day["activities"] = []
        
        if not isinstance(day["activities"], list):
            day["activities"] = []
    
    # Ensure city exists
    if "city" not in data:
        data["city"] = data.get("destination", "Unknown")
    
    return data

    def _enhance_with_llm(
        self,
        days: List[Dict],
        city: str,
        interests: List[str],
    ) -> List[Dict]:
        """Optionally enhance descriptions using LLM. Fails gracefully with 3x retry."""
        import time
        for day in days:
            success = False
            for attempt in range(3):
                try:
                    enhanced = self.llm_enhancer.enhance_day(
                        day=day,
                        destination=city,
                        traveler_type=traveler_type,
                        interests=interests,
                    )
                    if enhanced:
                        day.update(enhanced)
                    success = True
                    break
                except Exception as e:
                    logger.warning(f"LLM enhancement try {attempt+1} failed: {e}")
                    time.sleep(1)
                    
            if not success:
                logger.error(f"LLM enhancement permanently failed after 3 tries for day {day.get('day')}. Using template descriptions.")
        return days
