"""
Response Adapter — transforms v3 planner output into the frontend-compatible schema.

Backend schedule format:
  { start_time, end_time, poi_id, activity_name, category, notes, is_meal, _restaurant }

Frontend activity format:
  { time, duration, name, description, location, category, cost, tip }
"""

import sqlite3
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)
DB_PATH = "hospitality_dataset.db"

# ── Category mapping (backend → frontend) ──────────────────────
_CAT_MAP = {
    "monument": "sightseeing", "heritage": "sightseeing", "fort": "sightseeing",
    "palace": "sightseeing", "museum": "sightseeing", "memorial": "sightseeing",
    "archaeological_site": "sightseeing", "gallery": "sightseeing",
    "temple": "sightseeing", "mosque": "sightseeing", "church": "sightseeing",
    "park": "nature", "garden": "nature", "viewpoint": "nature",
    "market": "shopping", "shopping": "shopping",
    "meal": "food", "restaurant": "food",
    "entertainment": "entertainment",
}


def _map_category(backend_cat: str) -> str:
    return _CAT_MAP.get(backend_cat.lower().strip(), "sightseeing")


def _calc_duration(start: str, end: str) -> str:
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
        return "1 hour"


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


def _fetch_poi_details(poi_ids: List[int]) -> Dict[int, Dict]:
    """Batch-fetch POI metadata from DB for enrichment."""
    if not poi_ids:
        return {}
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    placeholders = ",".join("?" * len(poi_ids))
    rows = conn.execute(f"""
        SELECT id, name, category, lat, lon, city_name,
               wikipedia_summary, landmark_score, tags
        FROM pois WHERE id IN ({placeholders})
    """, poi_ids).fetchall()
    conn.close()
    return {r["id"]: dict(r) for r in rows}


def _derive_theme(activities: List[Dict]) -> str:
    """Derive a day theme from the dominant category."""
    cats = [a.get("category", "") for a in activities]
    if not cats:
        return "Exploration"
    from collections import Counter
    top = Counter(cats).most_common(1)[0][0]
    themes = {
        "sightseeing": "Cultural Discovery",
        "nature": "Nature & Serenity",
        "food": "Culinary Journey",
        "shopping": "Markets & Shopping",
        "entertainment": "Entertainment & Fun",
    }
    return themes.get(top, "Exploration")


def adapt_itinerary(backend_plan: Dict, serp_context: Optional[Dict] = None) -> Dict:
    """
    Transform a v3 backend plan into the frontend-ready JSON schema.
    
    Input:  backend v3 plan with days[].schedule[]
    Output: frontend schema with title, tagline, overview, bestFor, tips, days[].activities[]
    """
    destination = backend_plan.get("destination", "Unknown")
    dest_type = backend_plan.get("destination_type", "city")
    num_days = len(backend_plan.get("days", []))
    traveler = backend_plan.get("traveler_type", "solo")
    interests = backend_plan.get("interests", [])

    # Collect all POI IDs for batch DB lookup
    all_poi_ids = []
    for day in backend_plan.get("days", []):
        for block in day.get("schedule", []):
            pid = block.get("poi_id")
            if pid:
                all_poi_ids.append(pid)

    poi_details = _fetch_poi_details(all_poi_ids)

    # Build frontend days
    frontend_days = []
    for day in backend_plan.get("days", []):
        day_num = day.get("day_number", 1)
        city = day.get("city", destination)
        activities = []

        for block in day.get("schedule", []):
            pid = block.get("poi_id")
            detail = poi_details.get(pid, {}) if pid else {}
            
            # Build description from multiple sources
            desc = block.get("description", "")
            if not desc and detail.get("wikipedia_summary"):
                wiki = detail["wikipedia_summary"]
                desc = wiki[:200].rstrip(".") + "." if len(wiki) > 200 else wiki
            if not desc:
                desc = f"A must-visit destination in {city}."
            
            # Location from DB or fallback
            location = ""
            if detail.get("city_name"):
                location = detail["city_name"]
            elif city:
                location = city

            # Tip from LLM enhancement or SERP context
            tip = block.get("tip", "")
            if not tip and serp_context:
                name_lower = (block.get("activity_name") or "").lower()
                serp_tips = serp_context.get("tips", {})
                tip = serp_tips.get(name_lower, "")

            cat = _map_category(block.get("category", "sightseeing"))
            is_meal = block.get("is_meal", False) or cat == "food"

            activities.append({
                "time": _format_time_12h(block.get("start_time", "08:00")),
                "duration": _calc_duration(
                    block.get("start_time", "08:00"),
                    block.get("end_time", "09:00")
                ),
                "name": block.get("activity_name", "Activity"),
                "description": desc,
                "location": location,
                "category": cat,
                "tip": tip,
                "poi_id": pid,
            })

        theme = _derive_theme(activities)
        frontend_days.append({
            "day": day_num,
            "title": day.get("day_theme", "") or f"Day {day_num}: {theme}",
            "theme": f"{city} — {theme}" if city != destination else theme,
            "activities": activities,
        })

    # Build top-level metadata
    interest_tags = interests[:3] if interests else ["Culture", "Heritage"]
    best_for = [t.replace("🏛️ ", "").replace("🍜 ", "").replace("🌿 ", "")
                .replace("📜 ", "").replace("🛍️ ", "").replace("🌙 ", "")
                .replace("🧗 ", "").replace("🤝 ", "")
                for t in interest_tags]

    # Tips from SERP or defaults
    tips = []
    if serp_context and serp_context.get("travel_tips"):
        for t in serp_context["travel_tips"][:4]:
            tips.append({"icon": t.get("icon", "💡"), "tip": t["tip"]})
    if not tips:
        tips = [
            {"icon": "💡", "tip": f"Book major attractions in {destination} in advance to skip queues."},
            {"icon": "🌤️", "tip": f"Check the weather forecast before outdoor activities."},
            {"icon": "💳", "tip": f"Carry cash for local markets and street food."},
            {"icon": "🗣️", "tip": f"Learn a few local phrases — locals appreciate the effort!"},
        ]

    return {
        "title": f"{destination} Explorer — {num_days} Day{'s' if num_days > 1 else ''} Itinerary",
        "destination": destination,
        "tagline": f"A curated {num_days}-day journey through the best of {destination}, tailored for the {traveler} traveler.",
        "overview": f"This {num_days}-day itinerary covers the top landmarks, hidden gems, and culinary highlights of {destination}. Every activity is backed by verified local data and authority signals from our enrichment pipeline.",
        "bestFor": best_for,
        "tips": tips,
        "days": frontend_days,
        "version": "v3",
        "_backend_ms": backend_plan.get("_backend_ms", 0),
    }
