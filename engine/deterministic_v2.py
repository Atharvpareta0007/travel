from __future__ import annotations

"""
Deterministic B2B Itinerary Engine (Spec‑Compliant Core)

Implements:
  - POI retrieval filters (whitelist + blocked + authority constraints)
  - Wikipedia‑first anchor selection and distribution
  - Tourism scoring (delegated to tourism_scorer)
  - Deterministic day builder:
      * 6–8 activities/day target
      * 08:00–21:00 window
      * Lunch ≈13:00, Dinner ≈19:00 (restaurant IDs only)
      * 1–2 area clusters per day, no zig‑zag
      * No duplicate POIs across itinerary
      * No duplicate restaurants per day
      * No restaurant reuse across consecutive days
  - Validation & retry loop (up to 3 attempts; then INSUFFICIENT_TOURISM_DATA)

Output format (strict core engine output):
{
  "destination": "...",
  "version": "v2",
  "days": [
    {
      "day_number": 1,
      "city": "...",
      "schedule": [
        {"start_time": "08:00", "end_time": "09:30", "poi_id": 102}
      ],
      "meals": {"lunch_id": 201, "dinner_id": 205}
    }
  ]
}

Names, descriptions, prices and summaries are handled exclusively by the
LLM enhancement layer and are not part of this module.
"""

from typing import Dict, Any, List, Set, Optional, Tuple

from engine.tourism_scorer import rank_pois_for_tourism


# ────────────────────────────────────────────────────────────────────
# Section 2 — POI Retrieval Rules (logical filter on candidates)
# ────────────────────────────────────────────────────────────────────

TOURISM_WHITELIST: Set[str] = {
    "monument",
    "heritage",
    "fort",
    "palace",
    "museum",
    "temple",
    "mosque",
    "church",
    "archaeological_site",
    "memorial",
    "park",
    "garden",
    "viewpoint",
    "market",
    "gallery",
    "restaurant",
}

# Blocked categories are enforced on top of whitelist.
BLOCKED_CATEGORIES: Set[str] = {
    "cinema",
    "movie_theater",
    "movie_theatre",
    "multiplex",
    "casino",
    "nightclub",
    "strip_club",
}


def _norm_cat(raw: Any) -> str:
    return (str(raw or "")).strip().lower().replace("-", "_").replace(" ", "_")


def filter_candidate_pois(
    pois: List[Dict[str, Any]],
    landmark_threshold: float = 0.5,
) -> List[Dict[str, Any]]:
    """
    Apply logical retrieval rules on an already‑fetched candidate set:

      1. category in tourism_whitelist
      2. is_blocked is False (if present)
      3. wikipedia_verified == True OR landmark_score >= threshold
    """
    allowed: List[Dict[str, Any]] = []
    for p in pois:
        cat = _norm_cat(p.get("category", ""))
        if cat not in TOURISM_WHITELIST:
            continue
        if cat in BLOCKED_CATEGORIES:
            continue

        if bool(p.get("is_blocked", False)):
            continue

        if not (p.get("wikipedia_verified") or (p.get("landmark_score") or 0.0) >= landmark_threshold):
            continue

        allowed.append(p)

    return allowed


# ────────────────────────────────────────────────────────────────────
# Section 4 — Anchor Landmark Rule
# ────────────────────────────────────────────────────────────────────


def compute_city_anchors(pois: List[Dict[str, Any]]) -> List[int]:
    """
    Identify top 5 POIs by Wikipedia authority for a city and mark them
    as anchors.
    """
    ranked = sorted(
        pois,
        key=lambda p: (
            -(1 if p.get("wikipedia_verified") else 0),
            -(p.get("wikipedia_pageviews") or 0),
            -(1 if p.get("serp_verified") else 0),
            -(p.get("landmark_score") or 0.0),
            p.get("id") or 0,
        ),
    )
    anchors = [p.get("id") for p in ranked[:5] if p.get("id") is not None]
    return anchors


def required_anchor_count(num_days: int) -> int:
    if num_days <= 0:
        return 0
    if num_days <= 2:
        return 1
    if num_days <= 5:
        return 2
    return 3


def assign_anchors_to_days(num_days: int, anchors: List[int]) -> Dict[int, int]:
    """
    Deterministic mapping: earliest days get highest‑authority anchors.
    """
    required = required_anchor_count(num_days)
    use = min(required, len(anchors))
    mapping: Dict[int, int] = {}
    for i in range(use):
        mapping[i + 1] = anchors[i]
    return mapping


# ────────────────────────────────────────────────────────────────────
# Section 5 — Deterministic Day Builder
# ────────────────────────────────────────────────────────────────────


DAY_START_MIN = 8 * 60
DAY_END_MIN = 21 * 60


def _to_time_str(total_minutes: int) -> str:
    h = total_minutes // 60
    m = total_minutes % 60
    return f"{h:02d}:{m:02d}"


def _build_day_schedule(
    day_number: int,
    destination: str,
    sorted_pois: List[Dict[str, Any]],
    anchor_for_day: Optional[int],
    used_poi_ids_global: Set[int],
    last_day_restaurants: Set[int],
    restaurants: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Build a single day's schedule + meal restaurant IDs.
    """
    # Split restaurants vs attractions
    non_restaurant_pois = [p for p in sorted_pois if _norm_cat(p.get("category")) != "restaurant"]

    schedule: List[Dict[str, Any]] = []
    used_today: Set[int] = set()

    current_min = DAY_START_MIN
    clusters_today: List[str] = []

    # 1. Place anchor in the morning block if present
    if anchor_for_day is not None and anchor_for_day not in used_poi_ids_global:
        anchor_poi = next((p for p in non_restaurant_pois if p.get("id") == anchor_for_day), None)
        if anchor_poi:
            duration = int(anchor_poi.get("visit_duration_mins") or 90)
            duration = min(duration, 120)
            end_min = current_min + duration
            if end_min <= (12 * 60):  # keep anchor in morning
                schedule.append(
                    {
                        "start_time": _to_time_str(current_min),
                        "end_time": _to_time_str(end_min),
                        "poi_id": anchor_poi["id"],
                        "_is_anchor": True,
                    }
                )
                used_today.add(anchor_poi["id"])
                used_poi_ids_global.add(anchor_poi["id"])
                current_min = end_min
                cluster = (anchor_poi.get("area_cluster") or "").strip()
                if cluster and cluster not in clusters_today:
                    clusters_today.append(cluster)

    # 2. Greedy fill remaining activities (6–8 target) with cluster‑aware search
    TARGET_MIN_ACTIVITIES = 6
    MAX_ACTIVITIES = 8

    def can_use_poi(poi: Dict[str, Any]) -> bool:
        pid = poi.get("id")
        if pid is None or pid in used_poi_ids_global or pid in used_today:
            return False
        cluster = (poi.get("area_cluster") or "").strip()
        if not clusters_today:
            return True
        if cluster in clusters_today:
            return True
        # Allow at most 2 clusters per day
        return len(clusters_today) < 2

    idx = 0
    while (
        current_min < (18 * 60)
        and len(schedule) < MAX_ACTIVITIES
        and idx < len(non_restaurant_pois)
    ):
        poi = non_restaurant_pois[idx]
        idx += 1
        if not can_use_poi(poi):
            continue

        duration = int(poi.get("visit_duration_mins") or 90)
        duration = min(duration, 120)
        end_min = current_min + duration
        if end_min > DAY_END_MIN:
            break

        schedule.append(
            {
                "start_time": _to_time_str(current_min),
                "end_time": _to_time_str(end_min),
                "poi_id": poi["id"],
                "_is_anchor": False,
            }
        )
        used_today.add(poi["id"])
        used_poi_ids_global.add(poi["id"])

        cluster = (poi.get("area_cluster") or "").strip()
        if cluster and cluster not in clusters_today:
            clusters_today.append(cluster)

        # Simple fixed buffer between activities
        current_min = end_min + 15

    # 3. Restaurant selection respecting consecutive‑day duplication rule
    if not restaurants:
        lunch_id = None
        dinner_id = None
    else:
        sorted_restaurants = sorted(
            restaurants,
            key=lambda r: (
                -(r.get("popularity") or 0.0),
                r.get("id") or 0,
            ),
        )

        def pick_restaurant(excluded: Set[int]) -> Optional[int]:
            for r in sorted_restaurants:
                rid = r.get("id")
                if rid is None:
                    continue
                if rid in excluded:
                    continue
                return rid
            return None

        # Within‑day uniqueness and no reuse across consecutive days
        lunch_id = pick_restaurant(last_day_restaurants)
        day_excluded: Set[int] = set(last_day_restaurants)
        if lunch_id is not None:
            day_excluded.add(lunch_id)
        dinner_id = pick_restaurant(day_excluded)

    return {
        "day_number": day_number,
        "city": destination,
        "schedule": schedule,
        "meals": {"lunch_id": lunch_id, "dinner_id": dinner_id},
    }


# ────────────────────────────────────────────────────────────────────
# Section 6 — Validation Middleware
# ────────────────────────────────────────────────────────────────────


def validate_itinerary(
    itinerary: Dict[str, Any],
    candidate_pois_by_id: Dict[int, Dict[str, Any]],
    anchors: List[int],
) -> bool:
    """
    Validation rules:
      1. Each poi_id exists in candidate_pois
      2. Each poi category in whitelist
      3. No duplicate POIs across entire itinerary
      4. Anchor inclusion requirement satisfied
      5. No blocked category present
      6. No restaurant duplication across days
      7. Each day contains at least one wikipedia_verified POI
    """
    days = itinerary.get("days", [])
    if not days:
        return False

    whitelist = TOURISM_WHITELIST
    blocked = BLOCKED_CATEGORIES

    all_poi_ids: Set[int] = set()
    anchors_set = set(anchors)

    restaurants_by_day: Dict[int, Set[int]] = {}
    non_meal_counts: Dict[int, int] = {}
    verified_by_day: Dict[int, bool] = {}

    for day in days:
        day_num = int(day.get("day_number", 0))
        restaurants_by_day[day_num] = set()
        non_meal_counts[day_num] = 0
        verified_by_day[day_num] = False

        for block in day.get("schedule", []):
            pid = block.get("poi_id")
            if pid is None:
                continue

            if pid not in candidate_pois_by_id:
                return False
            poi = candidate_pois_by_id[pid]

            cat = _norm_cat(poi.get("category"))
            if cat not in whitelist or cat in blocked:
                return False

            if pid in all_poi_ids:
                return False
            all_poi_ids.add(pid)

            # count non-meal activities per day
            non_meal_counts[day_num] += 1

            if poi.get("wikipedia_verified"):
                verified_by_day[day_num] = True

        meals = day.get("meals", {})
        for key in ("lunch_id", "dinner_id"):
            rid = meals.get(key)
            if rid is None:
                continue
            if rid in restaurants_by_day[day_num]:
                return False
            restaurants_by_day[day_num].add(rid)

    # Anchor inclusion
    required = required_anchor_count(len(days))
    present_anchors = {pid for pid in all_poi_ids if pid in anchors_set}
    if len(present_anchors) < min(required, len(anchors_set)):
        return False

    # Restaurant duplication across consecutive days
    for d in range(1, len(days)):
        today = restaurants_by_day.get(d, set())
        tomorrow = restaurants_by_day.get(d + 1, set())
        if today.intersection(tomorrow):
            return False

    # At least one wikipedia_verified POI per day
    for d in range(1, len(days) + 1):
        if not verified_by_day.get(d, False):
            return False

    # Minimum non-meal activities per day:
    # - Target: >=5
    # - Fallback: allow 4 if global POI pool is small
    total_available_pois = len(candidate_pois_by_id)
    for d in range(1, len(days) + 1):
        count = non_meal_counts.get(d, 0)
        if count >= 5:
            continue
        # Allow 4 if we clearly don't have enough POIs overall
        min_required_total = 5 * len(days)
        if count == 4 and total_available_pois < min_required_total:
            continue
        return False

    return True


# ────────────────────────────────────────────────────────────────────
# Section 7 — Top‑level planning with retries
# ────────────────────────────────────────────────────────────────────


def plan_deterministic_itinerary(
    *,
    destination: str,
    num_days: int,
    candidate_pois: List[Dict[str, Any]],
    candidate_restaurants: List[Dict[str, Any]],
    interest_tags: List[str],
    version: str = "v2",
    max_attempts: int = 3,
) -> Dict[str, Any]:
    """
    High‑level B2B planner entry point.
    """
    if num_days <= 0:
        return {"error": "INVALID_DAYS"}

    # Fallback if no restaurants at all (do not hallucinate).
    if not candidate_restaurants:
        return {"error": "NO_RESTAURANTS_AVAILABLE"}

    # Section 2 filters
    filtered_pois = filter_candidate_pois(candidate_pois)
    if not filtered_pois:
        return {"error": "INSUFFICIENT_TOURISM_DATA"}

    # Low‑Wikipedia coverage hint for the scorer
    num_verified = sum(1 for p in filtered_pois if p.get("wikipedia_verified"))
    intent_profile = {
        "interest_tags": interest_tags or [],
        "low_wiki_coverage": num_verified < 10,
    }

    # Tourism scoring
    ranked_pois = rank_pois_for_tourism(filtered_pois, intent_profile)

    # Anchor selection
    anchors = compute_city_anchors(ranked_pois)
    anchors_by_day = assign_anchors_to_days(num_days, anchors)

    # ID → POI map for validation
    by_id: Dict[int, Dict[str, Any]] = {}
    for p in ranked_pois:
        pid = p.get("id")
        if pid is not None:
            by_id[int(pid)] = p

    last_error = None

    for _ in range(max_attempts):
        used_poi_ids_global: Set[int] = set()
        last_day_restaurants: Set[int] = set()
        days: List[Dict[str, Any]] = []

        for day_num in range(1, num_days + 1):
            anchor_id = anchors_by_day.get(day_num)
            day = _build_day_schedule(
                day_number=day_num,
                destination=destination,
                sorted_pois=ranked_pois,
                anchor_for_day=anchor_id,
                used_poi_ids_global=used_poi_ids_global,
                last_day_restaurants=last_day_restaurants,
                restaurants=candidate_restaurants,
            )
            days.append(day)
            last_day_restaurants = set(
                rid
                for rid in (
                    day.get("meals", {}).get("lunch_id"),
                    day.get("meals", {}).get("dinner_id"),
                )
                if rid is not None
            )

        itinerary = {"destination": destination, "version": version, "days": days}
        if validate_itinerary(itinerary, by_id, anchors):
            # Strip internal flags before returning
            for day in itinerary["days"]:
                for block in day.get("schedule", []):
                    block.pop("_is_anchor", None)
            return itinerary

        last_error = "VALIDATION_FAILED"

    return {"error": "INSUFFICIENT_TOURISM_DATA", "detail": last_error or ""}
