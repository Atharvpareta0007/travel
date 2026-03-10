# ═══════════════════════════════════════════════════════════════
# B2B Deterministic Planner — 6-Step Spec Implementation
#
# STEP 1: Anchor landmark selection (Wikipedia-first)
# STEP 2: Tourism category whitelist enforcement
# STEP 3: Interest-based prioritization boosts
# STEP 4: Geographic clustering (minimize cross-cluster jumps)
# STEP 5: Day structure (6-8 blocks, diversity, meals)
# STEP 6: ID-only output (descriptions generated separately)
# ═══════════════════════════════════════════════════════════════

from __future__ import annotations
import logging
import math
import os
from typing import List, Dict, Any, Optional, Set, Tuple

from .destination_resolver import resolve_destination, DestinationNotFoundError
from .planning_unit_selector import select_planning_units
from .day_allocator import allocate_days
from .route_optimizer import optimize_route
from itinerary_engine import ItineraryEngine

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════════
# STEP 2 — TOURISM CATEGORY WHITELIST
# ════════════════════════════════════════════════════════════════
TOURISM_WHITELIST: Set[str] = {
    "monument", "heritage", "fort", "palace",
    "museum", "temple", "mosque", "church",
    "archaeological_site", "archaeological site",
    "memorial", "garden", "park", "viewpoint",
    "market", "gallery",
    # aliases commonly returned by Foursquare
    "historic site", "historical site", "ruins",
    "national monument", "world heritage site", "unesco",
    "water body", "lake", "river",
    "attraction",   # allow generic attraction
    "scenic",
    "religious site",
}

# Blocked regardless of anything
BLOCKED_CATEGORIES: Set[str] = {
    "cinema", "movie theater", "movie theatre", "multiplex",
    "film", "drive-in theater", "drive-in theatre",
    "video arcade", "amusement arcade", "casino",
    "nightclub", "bar", "pub", "strip club",
    "adult entertainment", "sex shop",
}

# ════════════════════════════════════════════════════════════════
# STEP 3 — INTEREST BOOST RULES
# ════════════════════════════════════════════════════════════════
INTEREST_BOOSTS: Dict[str, Set[str]] = {
    "heritage": {
        "monument", "fort", "archaeological_site", "archaeological site",
        "museum", "heritage", "unesco", "historic site", "memorial", "palace",
    },
    "photography": {
        "viewpoint", "fort", "monument", "garden", "heritage",
        "scenic", "palace", "water body", "lake", "park",
    },
    "nature": {"garden", "park", "viewpoint", "lake", "river", "scenic"},
    "culture": {"museum", "gallery", "temple", "mosque", "church", "market", "memorial"},
    "spiritual": {"temple", "mosque", "church", "religious site", "memorial"},
    "architecture": {"palace", "fort", "monument", "heritage", "museum"},
    "shopping": {"market", "gallery"},
}

# Traveler-type boosts
TRAVELER_BOOSTS: Dict[str, Set[str]] = {
    "solo":     {"heritage", "museum", "fort", "archaeological_site", "temple"},
    "couples":  {"garden", "scenic", "viewpoint", "park", "palace"},
    "couple":   {"garden", "scenic", "viewpoint", "park", "palace"},
    "family":   {"park", "museum", "garden", "attraction", "memorial"},
    "friends":  {"market", "viewpoint", "heritage", "scenic", "attraction"},
    "business": {"monument", "museum", "heritage", "palace"},
    "luxury":   {"palace", "garden", "viewpoint", "monument", "heritage"},
    "adventure":{"viewpoint", "fort", "park", "scenic"},
    "senior":   {"garden", "museum", "memorial", "heritage", "palace"},
}

# Per-day diversity slots
DIVERSITY_ROLES = ["landmark", "cultural", "scenic", "food_experience"]

ROLE_CATEGORIES: Dict[str, Set[str]] = {
    "landmark":        {"monument", "fort", "palace", "heritage", "memorial", "historic site"},
    "cultural":        {"museum", "gallery", "temple", "mosque", "church", "market", "archaeological_site"},
    "scenic":          {"viewpoint", "garden", "park", "lake", "river", "scenic", "water body"},
    "food_experience": {"market"},   # expanded at runtime if no market
}


# ════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════
def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _norm_cat(raw: str) -> str:
    return (raw or "general").strip().lower().replace("-", "_").replace(" ", "_")


def _time_str(hour: int, minute: int) -> str:
    return f"{hour:02d}:{minute:02d}"


def _add_mins(h: int, m: int, delta: int) -> Tuple[int, int]:
    t = h * 60 + m + delta
    return t // 60, t % 60


# ════════════════════════════════════════════════════════════════
# STEP 1 — Anchor selection
# ════════════════════════════════════════════════════════════════
def select_anchors(pois: List[Dict], num_days: int) -> List[Dict]:
    """
    Wikipedia-first anchor selection.
    Priority: wikipedia_verified=True + highest pageviews, then landmark_score.
    Returns one anchor per day (capped at num_days).
    """
    verified = [p for p in pois if p.get("wikipedia_verified")]
    verified.sort(key=lambda p: int(p.get("wikipedia_pageviews") or 0), reverse=True)

    if not verified:
        # Fall back to highest landmark_score
        unverified = sorted(pois, key=lambda p: float(p.get("landmark_score") or 0), reverse=True)
        anchors = unverified[:num_days]
    else:
        anchors = verified[:num_days]

    # Mark them
    for a in anchors:
        a["_is_anchor"] = True

    return anchors


# ════════════════════════════════════════════════════════════════
# STEP 3 — Interest & traveler scoring
# ════════════════════════════════════════════════════════════════
def compute_interest_score(poi: Dict, interests: List[str], traveler_type: str) -> float:
    cat = _norm_cat(poi.get("category", ""))
    score = 0.0

    # Wikipedia rank (50% weight)
    pv = int(poi.get("wikipedia_pageviews") or 0)
    score += 0.5 * min(pv / 5_000_000, 1.0)

    # Verified bonus
    if poi.get("wikipedia_verified"):
        score += 0.15

    # Interest boosts (25%)
    for interest in interests:
        boost_cats = INTEREST_BOOSTS.get(interest.lower().strip(), set())
        if cat in boost_cats:
            score += 0.25 / max(len(interests), 1)
            break

    # Traveler boost (10%)
    traveler_cats = TRAVELER_BOOSTS.get(traveler_type.lower().strip(), set())
    if cat in traveler_cats:
        score += 0.10

    return round(score, 4)


# ════════════════════════════════════════════════════════════════
# STEP 4 — Geo cluster grouping
# ════════════════════════════════════════════════════════════════
def group_by_cluster(pois: List[Dict]) -> Dict[str, List[Dict]]:
    clusters: Dict[str, List[Dict]] = {}
    for p in pois:
        key = (p.get("area_cluster") or "default").strip()
        clusters.setdefault(key, []).append(p)
    return clusters


def plan_clusters_for_days(clusters: Dict[str, List[Dict]], num_days: int) -> List[List[Dict]]:
    """
    Assign clusters to days to minimize cross-cluster travel.
    Each day focuses on 1-2 nearby clusters.
    Returns list of POI lists per day.
    """
    cluster_list = sorted(clusters.values(), key=len, reverse=True)
    days_pois: List[List[Dict]] = [[] for _ in range(num_days)]
    day_idx = 0
    for cluster in cluster_list:
        days_pois[day_idx % num_days].extend(cluster)
        day_idx += 1
    return days_pois


# ════════════════════════════════════════════════════════════════
# STEP 5 — Diversity enforcement per day
# ════════════════════════════════════════════════════════════════
def fill_diversity_slots(
    day_pois: List[Dict],
    anchor: Optional[Dict],
    used_ids: Set[int],
    max_blocks: int = 8,
) -> List[Dict]:
    """
    Build ordered activity list for a day:
    1. Anchor POI first (always)
    2. Fill landmark, cultural, scenic, food_experience roles
    3. Continue with remaining scored POIs
    """
    remaining = [p for p in day_pois if p.get("id") not in used_ids]
    result: List[Dict] = []
    filled_roles: Set[str] = set()

    # 1. Anchor always first
    if anchor and anchor.get("id") not in used_ids:
        result.append(anchor)
        used_ids.add(anchor["id"])
        filled_roles.add("landmark")

    # 2. Fill diversity slots
    for role in DIVERSITY_ROLES:
        if role in filled_roles:
            continue
        role_cats = ROLE_CATEGORIES.get(role, set())
        candidate = next(
            (p for p in remaining
             if p.get("id") not in used_ids
             and _norm_cat(p.get("category", "")) in role_cats),
            None
        )
        if candidate:
            result.append(candidate)
            used_ids.add(candidate["id"])
            filled_roles.add(role)

    # 3. Fill remaining slots up to max_blocks
    for p in remaining:
        if len(result) >= max_blocks:
            break
        if p.get("id") not in used_ids:
            result.append(p)
            used_ids.add(p["id"])

    return result


# ════════════════════════════════════════════════════════════════
# STEP 5 — Day schedule builder (ID-only output)
# ════════════════════════════════════════════════════════════════
def build_day_schedule(
    day_number: int,
    city: str,
    pois: List[Dict],
    anchor: Optional[Dict],
    restaurants: List[Dict],
    pace: str,
    used_poi_ids: Set[int],
    used_restaurant_ids: Set[int],
) -> Dict:
    """
    Build a single day. Returns schedule with IDs only.
    LLM descriptions are added separately by llm_enhancer.
    """
    PACE_DURATIONS = {"relaxed": 90, "moderate": 75, "energetic": 60}
    PACE_BLOCKS    = {"relaxed": 5, "moderate": 6, "energetic": 8}
    PACE_BUFFER    = {"relaxed": 30, "moderate": 20, "energetic": 15}

    avg_dur = PACE_DURATIONS.get(pace, 75)
    max_blocks = PACE_BLOCKS.get(pace, 6)
    buffer = PACE_BUFFER.get(pace, 20)

    ordered = fill_diversity_slots(pois, anchor, used_poi_ids, max_blocks)

    ref_lat = ref_lon = None
    for p in ordered:
        if p.get("lat") and p.get("lon"):
            ref_lat, ref_lon = float(p["lat"]), float(p["lon"])
            break
    if ref_lat is None:
        ref_lat, ref_lon = 26.9, 75.8  # default fallback

    schedule: List[Dict] = []
    h, m = 8, 0
    lunch_done = dinner_done = False
    day_rest_ids: Set = set()
    day_rest_names: Set[str] = set()

    for poi in ordered:
        current_mins = h * 60 + m

        # Lunch slot ~13:00
        if not lunch_done and h >= 12 and h <= 14:
            rest = _pick_restaurant(restaurants, ref_lat, ref_lon, day_rest_ids, day_rest_names)
            if rest:
                day_rest_ids.add(rest.get("id"))
                day_rest_names.add((rest.get("name") or "").lower())
                used_restaurant_ids.add(rest.get("id"))
                eh, em = _add_mins(h, m, 60)
                schedule.append({
                    "start_time": _time_str(h, m), "end_time": _time_str(eh, em),
                    "poi_id": None,
                    "restaurant_id": rest.get("id"),
                    "activity_name": f"Lunch at {rest['name']}",
                    "category": "meal", "meal_type": "lunch",
                    "notes": f"Cuisine: {rest.get('cuisine', 'Local')}",
                    "is_meal": True,
                })
                h, m = _add_mins(eh, em, buffer)
                lunch_done = True

        # Dinner slot ~19:00
        if not dinner_done and h >= 18 and h <= 20:
            rest = _pick_restaurant(restaurants, ref_lat, ref_lon, day_rest_ids, day_rest_names)
            if rest:
                day_rest_ids.add(rest.get("id"))
                day_rest_names.add((rest.get("name") or "").lower())
                used_restaurant_ids.add(rest.get("id"))
                eh, em = _add_mins(h, m, 60)
                schedule.append({
                    "start_time": _time_str(h, m), "end_time": _time_str(eh, em),
                    "poi_id": None,
                    "restaurant_id": rest.get("id"),
                    "activity_name": f"Dinner at {rest['name']}",
                    "category": "meal", "meal_type": "dinner",
                    "notes": f"Cuisine: {rest.get('cuisine', 'Local')}",
                    "is_meal": True,
                })
                h, m = _add_mins(eh, em, buffer)
                dinner_done = True
                break  # done for the day

        if h >= 21:
            break

        dur = min(int(poi.get("visit_duration_mins") or avg_dur), 120)
        eh, em = _add_mins(h, m, dur)
        if eh >= 21:
            break

        schedule.append({
            "start_time": _time_str(h, m), "end_time": _time_str(eh, em),
            "poi_id": poi["id"],
            "activity_name": poi.get("name", ""),
            "category": _norm_cat(poi.get("category", "")),
            "area_cluster": poi.get("area_cluster", ""),
            "is_anchor": bool(poi.get("_is_anchor")),
            "is_meal": False,
        })
        if poi.get("lat") and poi.get("lon"):
            ref_lat, ref_lon = float(poi["lat"]), float(poi["lon"])
        h, m = _add_mins(eh, em, buffer)

    # Safety net: force meals if not inserted
    if not lunch_done:
        rest = _pick_restaurant(restaurants, ref_lat, ref_lon, day_rest_ids, day_rest_names)
        if rest:
            schedule.append({
                "start_time": "13:00", "end_time": "14:00",
                "poi_id": None, "restaurant_id": rest.get("id"),
                "activity_name": f"Lunch at {rest['name']}",
                "category": "meal", "meal_type": "lunch",
                "notes": f"Cuisine: {rest.get('cuisine', 'Local')}",
                "is_meal": True,
            })

    if not dinner_done:
        rest = _pick_restaurant(restaurants, ref_lat, ref_lon, day_rest_ids, day_rest_names)
        if rest:
            schedule.append({
                "start_time": "19:30", "end_time": "20:30",
                "poi_id": None, "restaurant_id": rest.get("id"),
                "activity_name": f"Dinner at {rest['name']}",
                "category": "meal", "meal_type": "dinner",
                "notes": f"Cuisine: {rest.get('cuisine', 'Local')}",
                "is_meal": True,
            })

    # Sort by start time
    schedule.sort(key=lambda b: b.get("start_time", "00:00"))

    # Derive theme
    cats = [b["category"] for b in schedule if not b.get("is_meal")]
    theme = _derive_theme(cats)

    return {
        "day_number": day_number,
        "city": city,
        "theme": theme,
        "schedule": schedule,
    }


def _pick_restaurant(
    restaurants: List[Dict],
    ref_lat: float, ref_lon: float,
    used_ids: Set, used_names: Set[str],
) -> Optional[Dict]:
    best, best_d = None, float("inf")
    for r in restaurants:
        rid = r.get("id")
        rn  = (r.get("name") or "").lower()
        if rid in used_ids or rn in used_names:
            continue
        rlat, rlon = r.get("lat"), r.get("lon")
        d = _haversine(ref_lat, ref_lon, float(rlat), float(rlon)) if (rlat and rlon) else 999
        if d < best_d:
            best_d, best = d, r
    # fallback: pick any
    if best is None and restaurants:
        best = min(restaurants, key=lambda r: _haversine(
            ref_lat, ref_lon,
            float(r.get("lat") or ref_lat),
            float(r.get("lon") or ref_lon)
        ))
    return best


def _derive_theme(categories: List[str]) -> str:
    counts: Dict[str, int] = {}
    for c in categories:
        counts[c] = counts.get(c, 0) + 1
    if not counts:
        return "Exploration Day"
    top = max(counts, key=counts.get)
    theme_map = {
        "monument": "Heritage & History",
        "fort": "Forts & Fortifications",
        "palace": "Royal Palaces",
        "museum": "Culture & Arts",
        "temple": "Spiritual Journey",
        "mosque": "Islamic Heritage",
        "church": "Christian Heritage",
        "viewpoint": "Scenic Vistas",
        "garden": "Gardens & Nature",
        "market": "Local Markets",
        "park": "Outdoors & Nature",
        "scenic": "Scenic Exploration",
        "archaeological_site": "Archaeological Wonders",
        "gallery": "Art & Gallery",
        "attraction": "City Highlights",
        "heritage": "Heritage Trail",
        "memorial": "Memorials & History",
    }
    return theme_map.get(top, top.title() + " Day")


# ════════════════════════════════════════════════════════════════
# MAIN PLANNER — orchestrates all 6 steps
# ════════════════════════════════════════════════════════════════
def plan_itinerary_v3(
    user_input: str,
    num_days: int,
    interests: List[str],
    traveler_type: str,
    pace: str = "moderate",
) -> Dict:
    """
    Upgraded Deterministic Planner (v3)
    Supports City, State, Country, Region.
    """
    import time
    # 1. Resolve Destination
    try:
        location = resolve_destination(user_input)
    except DestinationNotFoundError:
        return {"error": "DESTINATION_NOT_FOUND", "user_input": user_input}

    dest_type = location["destination_type"]
    loc_id = location["location_id"]
    norm_name = location["normalized_name"]

    # 2. Select Planning Units (Cities)
    cities = select_planning_units(loc_id, dest_type, num_days)
    if not cities:
        # Fallback for cities not in locations hierarchy but in cities table
        if dest_type == 'city':
            cities = [{"id": None, "name": norm_name, "tourism_score": 0.5, "lat": None, "lon": None}]
        else:
            return {"error": "INSUFFICIENT_LOCATIONS_DATA", "destination": norm_name}

    # 3. Route Optimizer
    ordered_cities = optimize_route(cities)

    # 4. Day Allocator
    allocation = allocate_days(ordered_cities, num_days)

    # 5. Iterative Generation
    it_engine = ItineraryEngine()
    total_days = []
    current_day_offset = 0

    for city in ordered_cities:
        city_name = city["name"]
        city_id = city.get("id") or city_name
        city_days = allocation.get(city_id, 1)
        if city_days <= 0: continue

        # Fetch data for this city (optimized: one call)
        candidate_pois = it_engine.get_candidate_pois(city_name, limit=(city_days*10), skip_freshness=True)
        candidate_restaurants = it_engine.get_candidate_restaurants(city_name, limit=(city_days*3))
        
        # Build local itinerary
        city_itinerary = plan_itinerary(
            destination=city_name,
            candidate_pois=candidate_pois,
            candidate_restaurants=candidate_restaurants,
            num_days=city_days,
            interests=interests,
            traveler_type=traveler_type,
            pace=pace
        )

        if "error" in city_itinerary:
            continue

        # Shift day numbers and add city name
        for i, day in enumerate(city_itinerary["days"]):
            day["day_number"] = current_day_offset + i + 1
            day["city"] = city_name
            total_days.append(day)

        current_day_offset += city_days

    # 6. Global Validation
    if not total_days:
        return {"error": "EMPTY_ITINERARY_GENERATED", "destination": norm_name}

    return {
        "destination": norm_name,
        "destination_type": dest_type,
        "version": "v3",
        "num_days": num_days,
        "traveler_type": traveler_type,
        "interests": interests,
        "days": total_days
    }


def plan_itinerary(
    destination: str,
    candidate_pois: List[Dict],
    candidate_restaurants: List[Dict],
    num_days: int,
    interests: List[str],
    traveler_type: str,
    pace: str = "moderate",
) -> Dict:
    """
    Original city-level deterministic planner.
    Keep for backward compatibility and internal use by v3.
    """
    # ── STEP 2: Whitelist filter ───────────────────────────────
    allowed = [
        p for p in candidate_pois
        if _norm_cat(p.get("category", "")) not in BLOCKED_CATEGORIES
        and (
            _norm_cat(p.get("category", "")) in {_norm_cat(c) for c in TOURISM_WHITELIST}
            or p.get("wikipedia_verified")   # always allow verified POIs
        )
    ]

    if not allowed:
        return {"error": "INSUFFICIENT_TOURISM_DATA", "destination": destination}

    # ── STEP 1: Anchor selection (Wikipedia-first) ─────────────
    anchors = select_anchors(allowed, num_days)
    if not anchors:
        return {"error": "NO_LANDMARKS_AVAILABLE", "destination": destination}

    logger.info(f"[Planner] {destination}: {len(allowed)} whitelisted POIs, {len(anchors)} anchors")

    # ── STEP 3: Score all POIs by interest + traveler type ─────
    for p in allowed:
        p["_interest_score"] = compute_interest_score(p, interests, traveler_type)
    allowed.sort(key=lambda p: p["_interest_score"], reverse=True)

    # ── STEP 4: Cluster-aware distribution ─────────────────────
    anchor_ids = {a["id"] for a in anchors}
    non_anchors = [p for p in allowed if p["id"] not in anchor_ids]
    clusters = group_by_cluster(non_anchors)
    day_poi_pools = plan_clusters_for_days(clusters, num_days)

    # ── STEP 5: Build each day ─────────────────────────────────
    used_poi_ids: Set[int] = set(anchor_ids)   # anchors are reserved per-day
    used_restaurant_ids: Set[int] = set()
    days = []

    for day_num in range(1, num_days + 1):
        anchor = anchors[day_num - 1] if day_num <= len(anchors) else None
        pool   = day_poi_pools[day_num - 1] if day_num <= len(day_poi_pools) else []

        # Allow anchor's ID to be placed today
        if anchor:
            used_poi_ids.discard(anchor["id"])

        day_result = build_day_schedule(
            day_number=day_num,
            city=destination,
            pois=pool,
            anchor=anchor,
            restaurants=candidate_restaurants,
            pace=pace,
            used_poi_ids=used_poi_ids,
            used_restaurant_ids=used_restaurant_ids,
        )
        days.append(day_result)

        # After building: re-add anchor ID to block reuse
        if anchor:
            used_poi_ids.add(anchor["id"])

    # ── STEP 6: ID-only output ─────────────────────────────────
    return {
        "destination": destination,
        "num_days": num_days,
        "traveler_type": traveler_type,
        "interests": interests,
        "pace": pace,
        "days": days,
    }
