# ═══════════════════════════════════════════════════════════════
# Day Builder — Deterministic schedule generation
# Fills 08:00–21:00 with POIs, lunch ~13:00, dinner ~19:00
# ═══════════════════════════════════════════════════════════════

from typing import List, Dict, Any, Optional, Set, Tuple
from engine.config import (
    PACE_CONFIG, DAY_START_HOUR, DAY_END_HOUR,
    LUNCH_HOUR, DINNER_HOUR, MEAL_DURATION_MINS,
    MAX_CONSECUTIVE_SAME_CATEGORY, normalize_category
)
from engine.interest_scorer import haversine_km

# Module-level name tracker — reset per build_all_days call
_global_used_names: set = set()


def _time_str(hour: int, minute: int = 0) -> str:
    return f"{hour:02d}:{minute:02d}"


def _add_minutes(hour: int, minute: int, add: int) -> Tuple[int, int]:
    total = hour * 60 + minute + add
    return total // 60, total % 60


def find_nearest_restaurant(
    restaurants: List[Dict[str, Any]],
    ref_lat: float,
    ref_lon: float,
    used_ids: Set,
    used_names: Optional[Set[str]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Find the closest restaurant that hasn't been used YET TODAY.
    Prefers unused by name within the same day, but falls back to
    the full list (cycling) so we never return None for a real city.
    - used_ids:   within-day ID tracker (reset each day)
    - used_names: within-day NAME tracker (reset each day)
    """
    used_names = used_names or set()
    best = None
    best_dist = float("inf")

    for r in restaurants:
        rid   = r.get("id")
        rname = (r.get("name") or "").strip().lower()
        # Skip only if used THIS day (by id or name)
        if rid in used_ids or rname in used_names:
            continue
        rlat = r.get("lat")
        rlon = r.get("lon")
        d = haversine_km(ref_lat, ref_lon, rlat, rlon) if (rlat and rlon) else 999
        if d < best_dist:
            best_dist = d
            best = r

    # Fallback: if all restaurants were used this day, just pick closest overall
    if best is None and restaurants:
        best = min(
            restaurants,
            key=lambda r: haversine_km(ref_lat, ref_lon, r.get("lat") or ref_lat, r.get("lon") or ref_lon)
        )

    return best



def build_day(
    day_number: int,
    pois: List[Dict[str, Any]],
    restaurants: List[Dict[str, Any]],
    pace: str = "moderate",
    used_poi_ids: Optional[Set[int]] = None,
    used_restaurant_ids: Optional[Set[int]] = None,
    anchor_poi: Optional[Dict[str, Any]] = None,  # reserved landmark for this day
) -> Dict[str, Any]:
    """
    Build a single day's schedule deterministically.

    Algorithm:
    1. Inject anchor landmark as first block (if provided)
    2. Filter out used POIs (by ID and name)
    3. Fill time slots 08:00–21:00 with diverse POIs
    4. Insert lunch ~13:00 and dinner ~19:00 from real restaurants
    5. Enforce category diversity (max 2 consecutive same cat)
    6. Track used IDs + names across all days

    Returns: { day_number, theme, schedule, meals, ai_actions_available }
    """
    used_poi_ids = used_poi_ids or set()
    used_restaurant_ids = used_restaurant_ids or set()
    pace_cfg = PACE_CONFIG.get(pace, PACE_CONFIG["moderate"])
    target_blocks = pace_cfg["blocks_per_day"]
    avg_duration = pace_cfg["avg_duration_mins"]
    buffer = pace_cfg["buffer_mins"]

    # ── Pre-inject anchor landmark ──────────────────────────────
    # Anchor goes first in the candidate list and is marked is_anchor=True
    anchor_injected_ids  = set()
    anchor_injected_names = set()
    if anchor_poi:
        anchor_poi = dict(anchor_poi)  # don't mutate original
        anchor_poi["_inject_anchor"] = True
        anchor_injected_ids.add(anchor_poi.get("id"))
        anchor_injected_names.add((anchor_poi.get("name") or "").strip().lower())

    # Filter available POIs (not used in other days — by ID and name)
    used_names = set()
    available = []
    for p in pois:
        pid = p.get("id")
        pname = p.get("name", "").strip().lower()
        if pid in used_poi_ids:
            continue
        if pname in used_names or pname in _global_used_names:
            continue
        # Skip if it's the anchor (will be added separately)
        if pid in anchor_injected_ids or pname in anchor_injected_names:
            continue
        available.append(p)
        used_names.add(pname)

    # Anchor goes first in the ordered candidate sequence
    ordered = ([anchor_poi] if anchor_poi else []) + available

    # Build time slots
    schedule = []
    current_h = DAY_START_HOUR
    current_m = 0
    block_count = 0
    last_categories = []
    lunch_inserted = False
    dinner_inserted = False
    day_poi_ids = set()
    day_restaurant_names: Set[str] = set()  # names used THIS day only
    day_restaurant_ids: Set = set()          # IDs used THIS day only

    # Reference location (first POI with lat/lon)
    ref_lat = ref_lon = None
    for p in ordered:
        if p.get("lat") and p.get("lon"):
            ref_lat, ref_lon = p["lat"], p["lon"]
            break
    if ref_lat is None:
        ref_lat, ref_lon = 26.9, 75.8  # Default (Jaipur)

    poi_index = 0

    while current_h < DAY_END_HOUR and poi_index < len(ordered):
        current_time_mins = current_h * 60 + current_m

        # ── Insert LUNCH around 13:00 ──────────────────────────────
        if not lunch_inserted and current_h >= LUNCH_HOUR - 1 and current_h <= LUNCH_HOUR + 1:
            lunch_rest = find_nearest_restaurant(
                restaurants, ref_lat, ref_lon,
                used_ids=day_restaurant_ids,
                used_names=day_restaurant_names,
            )
            if lunch_rest:
                day_restaurant_ids.add(lunch_rest.get("id"))
                day_restaurant_names.add((lunch_rest.get("name") or "").strip().lower())
                end_h, end_m = _add_minutes(current_h, current_m, MEAL_DURATION_MINS)
                schedule.append({
                    "start_time": _time_str(current_h, current_m),
                    "end_time":   _time_str(end_h, end_m),
                    "poi_id":     None,
                    "activity_name": f"Lunch at {lunch_rest['name']}",
                    "category":   "meal",
                    "area_cluster": "",
                    "notes":      f"Cuisine: {lunch_rest.get('cuisine', 'Local')}",
                    "_meal_type": "lunch",
                    "_restaurant": lunch_rest,
                    "is_meal":    True,
                })
                current_h, current_m = _add_minutes(end_h, end_m, buffer)
                lunch_inserted = True
                block_count += 1
                continue

        # ── Insert DINNER around 19:00 ─────────────────────────────
        if not dinner_inserted and current_h >= DINNER_HOUR - 1 and current_h <= DINNER_HOUR:
            dinner_rest = find_nearest_restaurant(
                restaurants, ref_lat, ref_lon,
                used_ids=day_restaurant_ids,
                used_names=day_restaurant_names,
            )
            if dinner_rest:
                day_restaurant_ids.add(dinner_rest.get("id"))
                day_restaurant_names.add((dinner_rest.get("name") or "").strip().lower())
                end_h, end_m = _add_minutes(current_h, current_m, MEAL_DURATION_MINS)
                schedule.append({
                    "start_time": _time_str(current_h, current_m),
                    "end_time":   _time_str(end_h, end_m),
                    "poi_id":     None,
                    "activity_name": f"Dinner at {dinner_rest['name']}",
                    "category":   "meal",
                    "area_cluster": "",
                    "notes":      f"Cuisine: {dinner_rest.get('cuisine', 'Local')}",
                    "_meal_type": "dinner",
                    "_restaurant": dinner_rest,
                    "is_meal":    True,
                })
                current_h, current_m = _add_minutes(end_h, end_m, buffer)
                dinner_inserted = True
                block_count += 1
                continue

        # ── Insert POI activity ────────────────────────────────
        poi = ordered[poi_index]
        poi_index += 1

        # Skip if already used this day
        if poi.get("id") in day_poi_ids:
            continue

        # Category diversity check (skip for anchor — always include)
        cat = normalize_category(poi.get("category", "general"))
        is_anchor = bool(poi.get("_inject_anchor"))
        if not is_anchor and len(last_categories) >= MAX_CONSECUTIVE_SAME_CATEGORY:
            if all(c == cat for c in last_categories[-MAX_CONSECUTIVE_SAME_CATEGORY:]):
                continue

        duration = poi.get("visit_duration_mins", avg_duration) or avg_duration
        duration = min(duration, 120)
        end_h, end_m = _add_minutes(current_h, current_m, duration)

        if end_h >= DAY_END_HOUR:
            break

        schedule.append({
            "start_time": _time_str(current_h, current_m),
            "end_time": _time_str(end_h, end_m),
            "poi_id": poi["id"],
            "activity_name": poi["name"],
            "category": cat,
            "area_cluster": poi.get("area_cluster", ""),
            "is_anchor": is_anchor,
            "notes": "",
        })

        day_poi_ids.add(poi["id"])
        used_poi_ids.add(poi["id"])
        _global_used_names.add(poi["name"].strip().lower())
        last_categories.append(cat)
        if poi.get("lat") and poi.get("lon"):
            ref_lat, ref_lon = poi["lat"], poi["lon"]

        current_h, current_m = _add_minutes(end_h, end_m, buffer)
        block_count += 1

    # ── Post-loop safety net: force-insert missed meals ──────────
    # Happens when the day filled up before the meal time windows
    if not lunch_inserted:
        lunch_rest = find_nearest_restaurant(
            restaurants, ref_lat, ref_lon,
            used_ids=day_restaurant_ids,
            used_names=day_restaurant_names,
        )
        if lunch_rest:
            day_restaurant_ids.add(lunch_rest.get("id"))
            day_restaurant_names.add((lunch_rest.get("name") or "").strip().lower())
            schedule.append({
                "start_time": "13:00", "end_time": "14:00",
                "poi_id": None,
                "activity_name": f"Lunch at {lunch_rest['name']}",
                "category": "meal", "area_cluster": "",
                "notes": f"Cuisine: {lunch_rest.get('cuisine', 'Local')}",
                "_meal_type": "lunch", "_restaurant": lunch_rest, "is_meal": True,
            })

    if not dinner_inserted:
        dinner_rest = find_nearest_restaurant(
            restaurants, ref_lat, ref_lon,
            used_ids=day_restaurant_ids,
            used_names=day_restaurant_names,
        )
        if dinner_rest:
            schedule.append({
                "start_time": "19:30", "end_time": "20:30",
                "poi_id": None,
                "activity_name": f"Dinner at {dinner_rest['name']}",
                "category": "meal", "area_cluster": "",
                "notes": f"Cuisine: {dinner_rest.get('cuisine', 'Local')}",
                "_meal_type": "dinner", "_restaurant": dinner_rest, "is_meal": True,
            })

    # ── Extract meals from schedule ────────────────────────────
    lunch_entry  = {"time": "13:00", "restaurant_id": None, "name": "Local Restaurant"}
    dinner_entry = {"time": "19:00", "restaurant_id": None, "name": "Local Restaurant"}


    for block in schedule:
        if block.get("_meal_type") == "lunch" and block.get("_restaurant"):
            lunch_entry = {
                "time": block["start_time"],
                "restaurant_id": block["_restaurant"]["id"],
                "name": block["_restaurant"]["name"],
            }
        elif block.get("_meal_type") == "dinner" and block.get("_restaurant"):
            dinner_entry = {
                "time": block["start_time"],
                "restaurant_id": block["_restaurant"]["id"],
                "name": block["_restaurant"]["name"],
            }

    # Clean internal fields
    for block in schedule:
        block.pop("_meal_type", None)
        block.pop("_restaurant", None)

    # Determine day theme from top categories
    cat_counts: Dict[str, int] = {}
    for block in schedule:
        c = block.get("category", "")
        if c and c != "meal":
            cat_counts[c] = cat_counts.get(c, 0) + 1
    top_cat = max(cat_counts, key=cat_counts.get) if cat_counts else "Exploration"
    theme = top_cat.title() + " Day"

    return {
        "day_number": day_number,
        "theme": theme,
        "schedule": schedule,
        "meals": {
            "lunch": lunch_entry,
            "dinner": dinner_entry,
        },
        "ai_actions_available": [
            "Make this day more relaxed",
            "Increase adventure level",
            "Focus on food experiences",
            "Add more cultural stops",
            "Reduce travel time",
        ],
    }


def build_all_days(
    clusters: List[List[Dict[str, Any]]],
    restaurants: List[Dict[str, Any]],
    num_days: int,
    pace: str = "moderate",
    exclude_poi_ids: Optional[Set[int]] = None,
    anchor_assignment: Optional[Dict[int, Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Build all days of the itinerary from geo clusters.
    Each cluster maps to one day.
    anchor_assignment: {day_number → anchor_poi_dict}
    """
    global _global_used_names
    _global_used_names = set()  # Reset for fresh build
    used_poi_ids = set(exclude_poi_ids or [])
    used_restaurant_ids: Set[int] = set()
    anchor_assignment = anchor_assignment or {}
    days = []

    for day_num in range(1, num_days + 1):
        if clusters:
            cluster_idx = (day_num - 1) % len(clusters)
            day_pois = clusters[cluster_idx]
        else:
            day_pois = []

        day = build_day(
            day_number=day_num,
            pois=day_pois,
            restaurants=restaurants,
            pace=pace,
            used_poi_ids=used_poi_ids,
            used_restaurant_ids=used_restaurant_ids,
            anchor_poi=anchor_assignment.get(day_num),
        )
        days.append(day)

    return days

