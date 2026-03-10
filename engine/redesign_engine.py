# ═══════════════════════════════════════════════════════════════
# Redesign Engine — Iterative modification support
# Modes: generate | redesign_day | replace_block | theme_override
# ═══════════════════════════════════════════════════════════════

from typing import List, Dict, Any, Optional, Set
from engine.day_builder import build_day
from engine.interest_scorer import score_pois
from engine.config import normalize_category


def redesign_day(
    current_itinerary: Dict[str, Any],
    target_day: int,
    all_pois: List[Dict[str, Any]],
    restaurants: List[Dict[str, Any]],
    pace: str = "moderate",
    instruction: Optional[str] = None,
    traveler_type: str = "solo",
) -> Dict[str, Any]:
    """
    Rebuild a single day while keeping other days unchanged.
    Maintains the global used-POI-IDs exclusion set.
    """
    days = current_itinerary.get("days", [])

    # Collect used POI IDs from OTHER days (not the target day)
    used_ids: Set[int] = set()
    for day in days:
        if day["day_number"] != target_day:
            for block in day.get("schedule", []):
                pid = block.get("poi_id")
                if pid is not None:
                    used_ids.add(pid)

    # If instruction mentions a theme, boost those POIs
    if instruction:
        instruction_lower = instruction.lower()
        theme_keywords = _extract_theme_keywords(instruction_lower)
        if theme_keywords:
            for p in all_pois:
                cat = normalize_category(p.get("category", ""))
                for kw in theme_keywords:
                    if kw in cat or kw in p.get("name", "").lower():
                        p["score"] = p.get("score", 0.5) + 0.3
                        break

    # Re-sort by score
    all_pois.sort(key=lambda p: p.get("score", 0), reverse=True)

    # Build new day
    new_day = build_day(
        day_number=target_day,
        pois=all_pois,
        restaurants=restaurants,
        pace=pace,
        used_poi_ids=used_ids,
    )

    # Replace the target day in the itinerary
    new_days = []
    replaced = False
    for day in days:
        if day["day_number"] == target_day:
            new_days.append(new_day)
            replaced = True
        else:
            new_days.append(day)
    if not replaced:
        new_days.append(new_day)

    result = dict(current_itinerary)
    result["days"] = new_days
    result["version"] = current_itinerary.get("version", 1) + 1
    return result


def replace_block(
    current_itinerary: Dict[str, Any],
    target_day: int,
    start_time: str,
    end_time: str,
    all_pois: List[Dict[str, Any]],
    restaurants: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Replace a single time block within a day.
    Finds the block matching the time range, swaps it with the next
    best available POI.
    """
    days = current_itinerary.get("days", [])

    # Collect ALL used POI IDs
    used_ids: Set[int] = set()
    for day in days:
        for block in day.get("schedule", []):
            pid = block.get("poi_id")
            if pid is not None:
                used_ids.add(pid)

    # Find the target day
    new_days = []
    for day in days:
        if day["day_number"] != target_day:
            new_days.append(day)
            continue

        new_schedule = []
        for block in day.get("schedule", []):
            if block["start_time"] == start_time and block["end_time"] == end_time:
                # Remove old POI from used set
                old_pid = block.get("poi_id")
                if old_pid is not None:
                    used_ids.discard(old_pid)

                # Find replacement POI
                replacement = None
                for p in all_pois:
                    if p["id"] not in used_ids:
                        replacement = p
                        break

                if replacement:
                    used_ids.add(replacement["id"])
                    new_block = {
                        "start_time": start_time,
                        "end_time": end_time,
                        "poi_id": replacement["id"],
                        "activity_name": replacement["name"],
                        "category": normalize_category(replacement.get("category", "")),
                        "area_cluster": replacement.get("area_cluster", ""),
                        "notes": "",
                    }
                    new_schedule.append(new_block)
                else:
                    new_schedule.append(block)
            else:
                new_schedule.append(block)

        new_day = dict(day)
        new_day["schedule"] = new_schedule
        new_days.append(new_day)

    result = dict(current_itinerary)
    result["days"] = new_days
    result["version"] = current_itinerary.get("version", 1) + 1
    return result


def theme_override(
    current_itinerary: Dict[str, Any],
    target_day: Optional[int],
    instruction: str,
    all_pois: List[Dict[str, Any]],
    restaurants: List[Dict[str, Any]],
    pace: str = "moderate",
    traveler_type: str = "solo",
) -> Dict[str, Any]:
    """
    Rebuild day(s) with a theme focus.
    If target_day is None, rebuild all days.
    """
    if target_day:
        return redesign_day(
            current_itinerary, target_day, all_pois, restaurants,
            pace, instruction, traveler_type
        )

    # Rebuild all days with theme boost
    instruction_lower = instruction.lower()
    theme_keywords = _extract_theme_keywords(instruction_lower)
    if theme_keywords:
        for p in all_pois:
            cat = normalize_category(p.get("category", ""))
            for kw in theme_keywords:
                if kw in cat or kw in p.get("name", "").lower():
                    p["score"] = p.get("score", 0.5) + 0.3
                    break
        all_pois.sort(key=lambda p: p.get("score", 0), reverse=True)

    # Re-run full day building
    from engine.geo_cluster import cluster_pois
    num_days = len(current_itinerary.get("days", []))
    clusters = cluster_pois(all_pois, num_clusters=num_days)

    from engine.day_builder import build_all_days
    new_days = build_all_days(clusters, restaurants, num_days, pace)

    result = dict(current_itinerary)
    result["days"] = new_days
    result["version"] = current_itinerary.get("version", 1) + 1
    return result


def _extract_theme_keywords(text: str) -> List[str]:
    """Extract theme-related keywords from instruction text."""
    theme_map = {
        "food": ["food", "street food", "cuisine", "eat", "restaurant", "cafe"],
        "heritage": ["heritage", "historical", "history", "fort", "palace", "temple"],
        "adventure": ["adventure", "trek", "hike", "outdoor", "sport"],
        "market": ["market", "shopping", "bazaar", "shop"],
        "scenic": ["scenic", "nature", "park", "garden", "lake", "viewpoint"],
        "cultural": ["cultural", "culture", "art", "museum", "gallery"],
        "relaxed": ["relax", "peaceful", "calm", "leisure"],
        "nightlife": ["nightlife", "night", "bar", "club", "pub"],
    }
    found = []
    for theme, keywords in theme_map.items():
        for kw in keywords:
            if kw in text:
                found.append(theme)
                break
    return found
