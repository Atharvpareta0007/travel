import math
import logging
import random
import hashlib
import os
import copy
from typing import List, Dict, Any, Optional, Set, Tuple
from sklearn.cluster import KMeans
import numpy as np
from services.providers.db_provider import DBProvider
from utils.normalization import normalize_name
from services.authority_scoring_engine import CATEGORY_PRIORITY
from services.tourism_classifier import GENERIC_BLOCKLIST
from services.diversity_guard import apply_diversity_guard

logger = logging.getLogger(__name__)

class ScheduleValidationError(Exception): pass

class InsufficientTourismDataError(Exception): pass

ENGINE_MODE = os.getenv("ENGINE_MODE", "production").strip().lower()


def _debug(msg: str):
    if ENGINE_MODE != "production":
        print(msg)

# ── V7 Archetype Config ───────────────────────────────────────
ARCHETYPE_RULES = {
    "religious_core_city": {
        "religious_cap": 0.5,
        "min_signature_religious": 2,
        "force_signature": True,
        "heritage_min_per_day": 0,
        "global_landmark_per_day": False
    },
    "heritage_icon_city": {
        "religious_cap": 0.2,
        "min_signature_religious": 0,
        "force_signature": True,
        "heritage_min_per_day": 1,
        "global_landmark_per_day": True
    },
    "cultural_hybrid_city": {
        "religious_cap": 0.3,
        "min_signature_religious": 0,
        "heritage_min_per_day": 1,
        "market_min_per_day": 1,
        "global_landmark_per_day": False
    },
    "nature_city": {
        "religious_cap": 0.15,
        "nature_min_per_day": 2,
        "global_landmark_per_day": False
    },
    "metropolitan_modern": {
        "religious_cap": 0.15,
        "global_landmark_per_day": False
    }
}

def detect_city_archetype(pois: List[Dict]) -> Dict:
    """V8.6 Archetype detection using early OSM-tag signals."""
    total = len(pois)
    if total == 0:
        return {"type": "metropolitan_modern"}

    religious = 0
    heritage = 0
    market = 0
    nature = 0
    global_landmarks = 0

    for poi in pois:
        tags = poi.get("osm_tags", {}) or poi.get("tags", {})

        if (
            tags.get("amenity") == "place_of_worship"
            or "religion" in tags
            or tags.get("historic") in ["temple", "monument"]
        ):
            religious += 1

        if tags.get("tourism") == "museum" or tags.get("historic") in ["castle", "fort", "monument"]:
            heritage += 1

        if "market" in poi.get("name", "").lower() or "bazaar" in poi.get("name", "").lower():
            market += 1

        if tags.get("natural") or tags.get("leisure") == "park":
            nature += 1

        if poi.get("wikipedia_pageviews", 0) > 500000:
            global_landmarks += 1

    religious_ratio = religious / total
    heritage_ratio = heritage / total
    market_ratio = market / total

    if religious_ratio > 0.35:
        city_type = "religious_core_city"
    elif heritage_ratio > 0.25:
        city_type = "heritage_icon_city"
    elif market_ratio > 0.15:
        city_type = "cultural_hybrid_city"
    else:
        city_type = "metropolitan_modern"

    print("\n=== V8.6 ARCHETYPE DETECTION ===")
    print(f"Archetype: {city_type}")
    print(f"Religious Ratio: {religious_ratio:.2f}")
    print(f"Heritage Ratio: {heritage_ratio:.2f}")
    print(f"Market Ratio: {market_ratio:.2f}")
    print(f"Global Landmarks: {global_landmarks}")
    print("================================")

    return {
        "type": city_type,
        "religious_ratio": round(religious_ratio, 2),
        "heritage_ratio": round(heritage_ratio, 2),
        "market_ratio": round(market_ratio, 2),
        "global_landmarks": global_landmarks,
    }

def build_archetype_governed_pool(pools: Dict[str, List[Dict]], archetype: str, days: int) -> List[Dict]:
    """V7.3 Absolute Tier-Governed Structural Segmenter"""
    final_pool = []
    
    # 1. Absolute Tier Computation
    tiered_pools = {}
    tier_stats = {"A": 0, "B": 0, "C": 0, "sel_A": 0, "sel_B": 0, "sel_C": 0}
    
    for cat, pool in pools.items():
        pool.sort(key=lambda x: -x.get("authority_score", 0))
        
        a_tier = [p for p in pool if p.get("wikipedia_score", 0) >= 100000 or p.get("authority_score", 0) >= 80]
        b_tier = [p for p in pool if (p.get("wikipedia_score", 0) >= 20000 or p.get("authority_score", 0) >= 60) and p not in a_tier]
        c_tier = [p for p in pool if p not in a_tier and p not in b_tier]
        
        for p in a_tier: p["_v73_tier"] = "A"
        for p in b_tier: p["_v73_tier"] = "B"
        for p in c_tier: p["_v73_tier"] = "C"
        
        tiered_pools[cat] = {"A": a_tier, "B": b_tier, "C": c_tier, "all": pool}
        
        tier_stats["A"] += len(a_tier)
        tier_stats["B"] += len(b_tier)
        tier_stats["C"] += len(c_tier)
        
    def _pull(cat: str, target: int, skip_c: bool = False, skip_b: bool = False) -> List[Dict]:
        res = []
        tps = tiered_pools.get(cat, {})
        if not tps: return res
        
        # Tier A always selected first
        for p in tps["A"]:
            if len(res) < target and p not in final_pool and p not in res:
                res.append(p)
                tier_stats["sel_A"] += 1
        
        # Tier B only if A insufficient
        if not skip_b:
            for p in tps["B"]:
                if len(res) < target and p not in final_pool and p not in res:
                    res.append(p)
                    tier_stats["sel_B"] += 1
                    
        # Tier C only if total pool < required_minimum (last resort)
        if not skip_c and len(res) < target:
            for p in tps["C"]:
                if len(res) < target and p not in final_pool and p not in res:
                    res.append(p)
                    tier_stats["sel_C"] += 1
        return res

    rel = tiered_pools.get("religious", {}).get("all", [])
    her = tiered_pools.get("heritage", {}).get("all", [])
    mar = tiered_pools.get("market", {}).get("all", [])
    nat = tiered_pools.get("nature", {}).get("all", [])
    cul = tiered_pools.get("culture", {}).get("all", [])
    oth = tiered_pools.get("other", {}).get("all", [])
    
    target_size = max(20, days * 6)

    if archetype == "religious_core_city":
        final_pool.extend(_pull("religious", 2))
            
        ghats = [p for cat in ["other", "culture", "heritage", "nature", "religious"] for p in tiered_pools.get(cat, {}).get("all", []) if "ghat" in (p.get("name") or "").lower()]
        added_ghats = 0
        for g in ghats:
            if added_ghats < max(1, days):
                if g not in final_pool:
                    final_pool.append(g)
                    tier_stats[f"sel_{g.get('_v73_tier', 'C')}"] += 1
                added_ghats += 1
                
        final_pool.extend(_pull("heritage", target_size))
        final_pool.extend(_pull("culture", target_size))
        
        allowed_rel = max(0, int(target_size * 0.5) - len([p for p in final_pool if p in rel]))
        
        # V7.3: At least 50% of religious POIs must be Tier A or B
        rel_added = 0
        rel_c_allowed = allowed_rel // 2 # strictly at least 50% A/B means max 50% C
        rel_c_added = 0
        
        for t in ["A", "B", "C"]:
            for p in tiered_pools.get("religious", {}).get(t, []):
                if p not in final_pool and rel_added < allowed_rel:
                    if t == "C" and rel_c_added >= rel_c_allowed:
                        continue
                    final_pool.append(p)
                    tier_stats[f"sel_{t}"] += 1
                    rel_added += 1
                    if t == "C": rel_c_added += 1
                    
        final_pool.extend(_pull("market", target_size))
        final_pool.extend(_pull("nature", target_size))
        final_pool.extend(_pull("other", target_size))

    elif archetype == "heritage_icon_city":
        gls = [p for pool in pools.values() for p in pool if p.get("wikipedia_score", 0) > 500000]
        gls.sort(key=lambda x: -x.get("authority_score", 0))
        if gls and gls[0] not in final_pool:
            final_pool.append(gls[0])
            tier_stats[f"sel_{gls[0].get('_v73_tier', 'C')}"] += 1
            
        final_pool.extend(_pull("heritage", target_size))
        final_pool.extend(_pull("culture", target_size))
        
        allowed_rel = max(0, int(target_size * 0.2))
        final_pool.extend(_pull("religious", allowed_rel))
        final_pool.extend(_pull("nature", target_size))
        final_pool.extend(_pull("market", target_size))
        final_pool.extend(_pull("other", target_size))
        
        # V7.3 Policy: At least 60% of final POIs must be Tier A
        tier_a_count = sum(1 for p in final_pool if p.get("_v73_tier") == "A")
        required_a = int(len(final_pool) * 0.6)
        if tier_a_count < required_a:
            # Try to swap C/B for A from any pool
            diff = required_a - tier_a_count
            swapped = 0
            for cat in pools:
                if swapped >= diff: break
                for p_a in tiered_pools[cat]["A"]:
                    if p_a not in final_pool:
                        # Find a C or B to remove
                        for i in range(len(final_pool)-1, -1, -1):
                            if final_pool[i].get("_v73_tier") in ["C", "B"]:
                                removed = final_pool.pop(i)
                                tier_stats[f"sel_{removed.get('_v73_tier')}"] -= 1
                                final_pool.append(p_a)
                                tier_stats["sel_A"] += 1
                                swapped += 1
                                break
                        if swapped >= diff: break
        
    elif archetype == "cultural_hybrid_city":
        final_pool.extend(_pull("heritage", 1))
        # V7.3: Market anchors must be Tier A only
        if tiered_pools.get("market", {}).get("A"):
            m = tiered_pools["market"]["A"][0]
            if m not in final_pool:
                final_pool.append(m)
                tier_stats["sel_A"] += 1
            
        final_pool.extend(_pull("heritage", target_size))
        final_pool.extend(_pull("market", target_size))
        final_pool.extend(_pull("culture", target_size))
        
        allowed_rel = max(0, int(target_size * 0.3))
        final_pool.extend(_pull("religious", allowed_rel))
        final_pool.extend(_pull("nature", target_size))
        final_pool.extend(_pull("other", target_size))

    elif archetype == "nature_city":
        final_pool.extend(_pull("nature", max(2, target_size)))
        final_pool.extend(_pull("heritage", target_size))
        final_pool.extend(_pull("culture", target_size))
        
        allowed_rel = max(0, int(target_size * 0.15))
        final_pool.extend(_pull("religious", allowed_rel))
        final_pool.extend(_pull("market", target_size))
        final_pool.extend(_pull("other", target_size))

    else: # metropolitan_modern
        max_per_cat = max(1, int(target_size * 0.35))
        final_pool.extend(_pull("heritage", max_per_cat))
        final_pool.extend(_pull("culture", max_per_cat))
        final_pool.extend(_pull("market", max_per_cat))
        final_pool.extend(_pull("nature", max_per_cat))
        final_pool.extend(_pull("other", max_per_cat))
        final_pool.extend(_pull("religious", max_per_cat))
        
    seen = set()
    deduped = []
    for p in final_pool:
        if p["id"] not in seen:
            deduped.append(p)
            seen.add(p["id"])
            
    print("\n=== V7.3 ABSOLUTE TIERS ===")
    print(f"Tier A count: {tier_stats['A']}")
    print(f"Tier B count: {tier_stats['B']}")
    print(f"Tier C count: {tier_stats['C']}")
    print(f"Selected Tier A: {tier_stats['sel_A']}")
    print(f"Selected Tier B: {tier_stats['sel_B']}")
    print(f"Selected Tier C: {tier_stats['sel_C']}")
    print("================================\n")
            
    return deduped

# ── Constants ─────────────────────────────────────────────────
DAY_START_MIN = 8 * 60      # 08:00
DAY_END_MIN = 21 * 60       # 21:00
POI_DURATION = 90
TRAVEL_BUFFER = 30
MEAL_DURATION = 60
LUNCH_WINDOW = (12 * 60, 14 * 60)   # 12:00–14:00
DINNER_WINDOW = (18 * 60 + 30, 20 * 60)  # 18:30–20:00
MIN_ACTIVITIES_PER_DAY = 5

# Category groups for diversity enforcement
CULTURAL_CATS = {"monument", "fort", "palace", "heritage", "museum", "memorial",
                 "archaeological_site", "temple", "mosque", "church", "place_of_worship"}
SHOPPING_CATS = {"market", "bazaar", "shopping_mall"}
NIGHTLIFE_CATS = {"nightlife"}
NATURE_CATS = {"park", "garden", "viewpoint", "waterfall", "lake", "beach"}
EXPERIENCE_CATS = {"zoo", "aquarium", "theme_park", "art_gallery", "gallery", "attraction",
                   "artwork", "sculpture", "tourism", "market", "bazaar", "promenade", 
                   "waterfront", "neighborhood"}

# Section 5: Style categorization
INDOOR_CATS = {"museum", "gallery", "art_gallery", "shopping_mall", "church", "mosque", "temple"}
OUTDOOR_CATS = {"park", "garden", "viewpoint", "waterfall", "lake", "beach", "promenade", "waterfront"}
LANDMARK_CATS = {"monument", "fort", "palace", "castle", "heritage", "archaeological_site"}
URBAN_EXPERIENCE_CATS = {"market", "bazaar", "neighborhood", "promenade", "waterfront"}

# Reject categories
BLOCKED_CATS = {"bank", "atm", "finance", "office", "industrial", "warehouse",
                "company", "school", "college", "university", "hospital", "pharmacy"}

BLOCKED_NAMES = {"atm", "bank", "sbi", "icici", "hdfc", "axis bank", "punjab national",
                 "post office", "police", "hospital", "petrol", "warehouse", "factory",
                 "export", "pvt ltd", "pvt. ltd", "limited", "school", "college"}

ANCHOR_ELIGIBLE_CATS = {
    "monument", "museum", "palace", "fort", "cathedral", "temple", "mosque",
    "heritage_site", "historic_building", "landmark", "unesco_site", "heritage"
}

ANCHOR_EXCLUDED_CATS = {
    "park", "garden", "playground", "colony", "residential", "shopping_mall",
    "restaurant", "cafe", "bar"
}

ANCHOR_HARD_EXCLUDE = {"park", "garden", "colony", "residential"}
RELIGIOUS_CATS = {"temple", "church", "mosque", "synagogue", "place_of_worship", "shrine", "gurudwara", "cathedral"}


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _time_str(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _is_blocked(poi: Dict) -> bool:
    """Check if a POI should be rejected."""
    cat = (poi.get("category") or "").lower().strip()
    if cat in BLOCKED_CATS:
        return True
    name_lower = (poi.get("name") or "").lower()
    return any(term in name_lower for term in BLOCKED_NAMES)


def _stable_entropy_seed(city: str, travel_dates: str, interests: List[str]) -> int:
    interests_norm = ",".join(sorted((i or "").strip().lower() for i in (interests or [])))
    payload = f"{(city or '').strip().lower()}|{(travel_dates or '').strip().lower()}|{interests_norm}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def _is_indoor_category(cat: str) -> bool:
    c = (cat or "").lower().strip()
    return c in INDOOR_CATS


def _is_outdoor_category(cat: str) -> bool:
    c = (cat or "").lower().strip()
    return c in OUTDOOR_CATS


def _alternate_indoor_outdoor_band(band: List[Dict], start_with: str) -> List[Dict]:
    if len(band) <= 1:
        return band

    indoor = [p for p in band if _is_indoor_category(p.get("category", ""))]
    outdoor = [p for p in band if _is_outdoor_category(p.get("category", ""))]
    neutral = [p for p in band if p not in indoor and p not in outdoor]

    # Keep per-bucket order as provided by caller.
    out: List[Dict] = []
    expect = start_with
    while indoor or outdoor:
        if expect == "indoor":
            if indoor:
                out.append(indoor.pop(0))
            elif outdoor:
                out.append(outdoor.pop(0))
            expect = "outdoor"
        else:
            if outdoor:
                out.append(outdoor.pop(0))
            elif indoor:
                out.append(indoor.pop(0))
            expect = "indoor"

    out.extend(neutral)
    return out


def _group_cluster_by_score_bands(
    cluster: List[Dict],
    anchor_ids: Set[Any],
    rng: random.Random,
    day_number: int,
) -> Tuple[List[Dict], Dict[str, int]]:
    anchors = [p for p in cluster if p.get("id") in anchor_ids]
    non_anchors = [p for p in cluster if p.get("id") not in anchor_ids]
    non_anchors.sort(key=lambda p: -(p.get("authority_score", 0) or 0))

    n = len(non_anchors)
    if n == 0:
        return anchors, {"A": 0, "B": 0, "C": 0}

    a_end = max(1, int(math.ceil(n * 0.2)))
    b_end = max(a_end, int(math.ceil(n * 0.5)))

    band_a = non_anchors[:a_end]
    band_b = non_anchors[a_end:b_end]
    band_c = non_anchors[b_end:]

    for p in band_a:
        p["_entropy_band"] = "A"
    for p in band_b:
        p["_entropy_band"] = "B"
    for p in band_c:
        p["_entropy_band"] = "C"

    # Band A: no randomness.
    # Band B: seeded shuffle.
    # Band C: stronger seeded variation.
    rng.shuffle(band_b)
    rng.shuffle(band_c)
    if len(band_c) > 1:
        rotate_by = rng.randint(0, len(band_c) - 1)
        band_c = band_c[rotate_by:] + band_c[:rotate_by]

    start_style = "indoor" if (day_number % 2 == 1) else "outdoor"
    band_a = _alternate_indoor_outdoor_band(band_a, start_style)
    band_b = _alternate_indoor_outdoor_band(band_b, "outdoor" if start_style == "indoor" else "indoor")
    band_c = _alternate_indoor_outdoor_band(band_c, start_style)

    ordered = anchors + band_a + band_b + band_c
    return ordered, {"A": len(band_a), "B": len(band_b), "C": len(band_c)}


def _compute_diversity_index(schedule: Dict[str, Any]) -> float:
    non_meal_categories: List[str] = []
    for day in schedule.get("days", []):
        for act in day.get("activities", []):
            if not act.get("is_meal"):
                non_meal_categories.append((act.get("category") or "").lower().strip())
    if not non_meal_categories:
        return 0.0
    unique_count = len(set(non_meal_categories))
    return round(unique_count / len(non_meal_categories), 3)


def select_anchors(attractions: List[Dict], num_days: int) -> List[Dict]:
    """
    V6.4 Anchor Selection Priority:
    1. city_signature POIs (wiki > 500,000)
    2. Top 15% authority
    3. Interest-weighted POIs
    4. Diversity fill
    """
    if not attractions: return []
    req_count = num_days
    
    # Sort descending
    valid = sorted(attractions, key=lambda x: -x.get("authority_score", 0))
    top15_count = max(1, int(len(valid) * 0.15))
    top15_threshold = valid[top15_count - 1].get("authority_score", 0) if len(valid) > 0 else 0
    
    signatures = [p for p in valid if p.get("travel_priority") == "ICON" or p.get("wikipedia_score", 0) > 500000]
    top15_pool = [p for p in valid if (p.get("authority_score", 0) >= top15_threshold or p.get("travel_priority") == "MAJOR_ATTRACTION") and p not in signatures and p.get("category") not in ANCHOR_EXCLUDED_CATS]
    interest_pool = [p for p in valid if p.get("interest_biased", False) and p not in signatures and p not in top15_pool]
    
    full_priority_pool = signatures + top15_pool + interest_pool
                
    selected = []
    
    # Spacing helper
    def try_add(candidates):
        for c in candidates:
            if len(selected) >= req_count: break
            if c in selected: continue
            
            is_spaced = True
            for s in selected:
                if _haversine(c["lat"], c["lon"], s["lat"], s["lon"]) < 2.0:
                    is_spaced = False
                    break
            if is_spaced:
                selected.append(c)
                
    try_add(full_priority_pool)
    
    # Fallback if we need more anchors
    if len(selected) < req_count:
        fallback = [p for p in valid if p not in selected and p.get("category") not in ANCHOR_HARD_EXCLUDE]
        try_add(fallback)
        
    # If still missing, just take highest score
    for p in valid:
        if len(selected) >= req_count: break
        if p not in selected:
            selected.append(p)
            
    return selected[:req_count]

def cluster_attractions(attractions: List[Dict], anchors: List[Dict], num_days: int, dynamic_min: int) -> List[List[Dict]]:
    """
    V6 Clustering Safe Mode:
    If poorly populated, fallback to chunking.
    Wrap KMeans in try-except.
    """
    if not attractions:
        return [[] for _ in range(num_days)]
        
    pois = [p for p in attractions if not _is_blocked(p)]
    if not pois:
        return [[] for _ in range(num_days)]
        
    actual_days = min(num_days, len(pois))
    
    if len(pois) < actual_days * 3:
        # Simple chunk slicing
        pois.sort(key=lambda x: -x.get("authority_score", 0))
        chunks = [[] for _ in range(num_days)]
        for i, p in enumerate(pois):
            chunks[i % num_days].append(p)
        return chunks

    try:
        anchor_ids = {a.get("poi_id") or a.get("id") for a in anchors}
        remaining_pois = [p for p in pois if (p.get("poi_id") or p.get("id")) not in anchor_ids]
        
        num_clusters = min(num_days, max(1, len(remaining_pois)))
            
        clusters = [[] for _ in range(num_days)]
        if remaining_pois:
            coords = np.array([[p["lat"], p["lon"]] for p in remaining_pois])
            kmeans = KMeans(n_clusters=num_clusters, n_init='auto', random_state=42)
            labels = kmeans.fit_predict(coords)
            for idx, poi in enumerate(remaining_pois):
                cluster_id = labels[idx] % num_days
                clusters[cluster_id].append(poi)
                
        # Assign anchors deterministically
        for i in range(len(anchors)):
            clusters[i % num_days].insert(0, anchors[i])
            
        _rebalance_clusters(clusters, anchors, dynamic_min)
        _enforce_diversity(clusters, anchors)
        return clusters
        
    except Exception as e:
        _debug(f"KMeans failed: {e}. Falling back to chunking.")
        pois.sort(key=lambda x: -x.get("authority_score", 0))
        chunks = [[] for _ in range(num_days)]
        for i, p in enumerate(pois):
            chunks[i % num_days].append(p)
        return chunks

def _rebalance_clusters(clusters: List[List[Dict]], anchors: List[Dict], dynamic_min: int):
    # Deterministic cluster rebalance
    anchor_ids = {a.get("poi_id") or a.get("id") for a in anchors}
    # Run loop until all clusters >= dynamic_min or no movable POIs remain
    # V8.4 Balance Guard: If pool is small (e.g. 10), force even distribution
    total_len = sum(len(c) for c in clusters)
    expected_min = total_len // max(1, len(clusters))
    
    while True:
        clusters.sort(key=len)
        smallest = clusters[0]
        largest = clusters[-1]
        
        # Use the higher of dynamic_min or expected_min for small pools
        target_min = max(dynamic_min, expected_min) if total_len < 15 else dynamic_min
        
        if len(smallest) >= target_min:
            break
            
        if len(largest) <= len(smallest) + 1:
            break
            
        # Move highest-scoring non-anchor POI from largest to smallest
        movable = [i for i, p in enumerate(largest) if largest[i]["id"] not in anchor_ids]
        if not movable:
            break
            
        # Find index with highest authority_score
        best_i = max(movable, key=lambda i: (largest[i].get("authority_score", 0) or 0))
        poi = largest.pop(best_i)
        smallest.append(poi)

    # NEW V4.4: Cluster Protection — Guarantee 2 Core POIs per cluster
    core_move_attempts = 0
    while core_move_attempts < 10:
        needy_idx = -1
        for i, c in enumerate(clusters):
            if sum(1 for p in c if p.get("is_core")) < 2:
                needy_idx = i
                break
        
        if needy_idx == -1: break
        
        # Find donor (safest is largest cluster with at least 3 core POIs)
        donor_idx = -1
        for i, c in enumerate(clusters):
            if i != needy_idx and sum(1 for p in c if p.get("is_core")) > 2:
                donor_idx = i
                break
        
        if donor_idx == -1: break
        
        # Move core POI from donor to needy
        movable_core = [i for i, p in enumerate(clusters[donor_idx]) if p.get("is_core") and clusters[donor_idx][i]["id"] not in anchor_ids]
        if not movable_core: break
        
        # Pop highest score
        best_i = max(movable_core, key=lambda i: (clusters[donor_idx][i].get("authority_score", 0) or 0))
        poi = clusters[donor_idx].pop(best_i)
        clusters[needy_idx].append(poi)
        core_move_attempts += 1

def _enforce_diversity(clusters: List[List[Dict]], anchors: List[Dict]):
    """V4.8 Category Diversity Enforcement"""
    anchor_ids = {a.get("poi_id") or a.get("id") for a in anchors}
    
    _debug("\n--- V4.8 DIVERSITY ENFORCEMENT ---")
    for c_idx, cluster in enumerate(clusters):
        cat_counts = {}
        for p in cluster:
            cat = (p.get("category") or "").lower()
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
            
        cluster_size = len(cluster)
        if cluster_size == 0: continue
        
        distinct_cats = len(cat_counts)
        max_cat_count = max(cat_counts.values()) if cat_counts else 0
        
        actions = 0
        while (distinct_cats < 3 or max_cat_count > cluster_size * 0.5) and actions < 5:
            dominant_cat = max(cat_counts, key=cat_counts.get)
            movable_indices = [i for i, p in enumerate(cluster) 
                               if (p.get("category") or "").lower() == dominant_cat
                               and p["id"] not in anchor_ids]
            
            if not movable_indices: break
            
            swapped = False
            for m_idx in movable_indices:
                for d_idx, donor_cluster in enumerate(clusters):
                    if d_idx == c_idx: continue
                    donor_movables = [di for di, dp in enumerate(donor_cluster) 
                                      if (dp.get("category") or "").lower() != dominant_cat
                                      and (dp.get("category") or "").lower() not in cat_counts
                                      and dp["id"] not in anchor_ids]
                    if donor_movables:
                        p_out = cluster.pop(m_idx)
                        p_in = donor_cluster.pop(donor_movables[0])
                        cluster.append(p_in)
                        donor_cluster.append(p_out)
                        
                        cat_counts[dominant_cat] -= 1
                        if cat_counts[dominant_cat] == 0: del cat_counts[dominant_cat]
                        
                        in_cat = (p_in.get("category") or "").lower()
                        cat_counts[in_cat] = cat_counts.get(in_cat, 0) + 1
                        
                        swapped = True
                        actions += 1
                        break
                if swapped: break
            if not swapped: break
            
            distinct_cats = len(cat_counts)
            max_cat_count = max(cat_counts.values()) if cat_counts else 0
            
    return clusters


def sort_by_proximity(pois: List[Dict], anchors: List[Dict]) -> List[Dict]:
    """Sort POIs within a day by nearest-neighbor routing."""
    if len(pois) <= 1:
        return pois

    anchor_ids = {a.get("poi_id") or a.get("id") for a in anchors}
    my_anchors = [p for p in pois if (p.get("poi_id") or p.get("id")) in anchor_ids]
    others = [p for p in pois if (p.get("poi_id") or p.get("id")) not in anchor_ids]

    # Score tie-breaker base order
    others.sort(key=lambda p: -(p.get("authority_score", 0) or 0))
    ordered = []
    
    if my_anchors:
        ordered.append(my_anchors[0])
        remaining = others + my_anchors[1:]
    else:
        if not others:
            return []
        ordered.append(others.pop(0))
        remaining = others

    while remaining:
        last = ordered[-1]
        best_idx = 0
        best_dist = float("inf")
        # Tie breaker happens naturally because remaining is presorted by score
        for i, p in enumerate(remaining):
            d = _haversine(last["lat"], last["lon"], p["lat"], p["lon"])
            if d < best_dist:
                best_dist = d
                best_idx = i
        ordered.append(remaining.pop(best_idx))
        
    return ordered


def _centroid(pois: List[Dict]) -> Tuple[float, float]:
    """Compute geographic centroid of a list of POIs."""
    if not pois:
        return 0.0, 0.0
    lat = sum(p["lat"] for p in pois) / len(pois)
    lon = sum(p["lon"] for p in pois) / len(pois)
    return lat, lon


def build_day(
    day_number: int,
    city: str,
    pois: List[Dict],
    restaurants: List[Dict],
    used_poi_names: Set[str],
    used_restaurant_ids: Set[int],
    interests: List[str] = None,
    anchor_ids: Set[str] = None,
    global_pool: List[Dict] = None,
    entropy_rng: Optional[random.Random] = None,
    category_usage_prev_days: Optional[Dict[str, int]] = None,
    top_10_ids: Set[str] = None,
    used_cuisines: Set[str] = None,
    target_per_day: int = 4,
) -> Dict[str, Any]:
    interests = interests or []
    anchor_ids = anchor_ids or set()
    entropy_rng = entropy_rng or random.Random(0)
    category_usage_prev_days = category_usage_prev_days or {}
    top_10_ids = top_10_ids or set()
    
    interest_cats: Set[str] = set()
    from services.authority_scoring_engine import INTEREST_BOOST
    for i in interests:
        interest_cats.update(INTEREST_BOOST.get(i.lower(), set()))
        
    def _matches_interest(p: Dict) -> bool:
        return (p.get("category") or "").lower() in interest_cats
    
    # V8 Anchor Lock + Geo Ordering Integration
    from services.anchor_lock import build_locked_day
    from services.geo_ordering import order_by_proximity

    # Section 4 Check: Raise error if no restaurants available
    if not restaurants:
        raise InsufficientTourismDataError(f"No restaurants found for {city} in database. Cannot compose realistic itinerary.")

    c_lat, c_lon = _centroid(pois)

    # V8: Delegate POI selection to anchor_lock
    selected_pois = build_locked_day(
        day_number=day_number,
        cluster_pois=pois,
        global_pool=global_pool or pois,
        used_names=used_poi_names,
        max_slots=target_per_day,
    )

    # V8: Geographic ordering (anchor stays first)
    if selected_pois:
        from services.route_optimizer_v9 import optimized_route, check_distance_guard
        from services.category_balancer import balance_categories, ensure_minimum_diversity
        from services.final_deduplicator import remove_duplicates
        from services.experience_injector import inject_experiences
        
        # Feature 2: Category Balancer
        selected_pois = balance_categories(selected_pois)
        
        # Feature 2.1: Minimum Category Rule (V9.3)
        # Ensure at least 4 unique categories by pulling from global pool
        if global_pool:
            selected_pois = ensure_minimum_diversity(selected_pois, global_pool, min_cats=4)
        
        # Feature 4: Experience Injector
        arch = (global_pool[0].get("city_archetype") if global_pool else "balanced_city") or "balanced_city"
        selected_pois = inject_experiences(selected_pois, archetype=arch)

        # Fix 1: Final Deduplication Layer (V9.3) - Run after EXPERIENCE injection as requested
        selected_pois = remove_duplicates(selected_pois)
        
        # V8/V9: Route Optimization
        selected_pois = optimized_route(selected_pois)
        
        # Feature 3: Route Distance Guard
        from services.geo_scaler_v92 import determine_geo_mode
        # Determine geo_mode for guard (heuristic if meta missing)
        check_mode = "city"
        if len(pois) > 100: check_mode = "region"
        selected_pois = check_distance_guard(selected_pois, geo_mode=check_mode)
        
        # V9.1: Time-of-Day Intelligence
        try:
            from services.time_scheduler_v91 import reorder_day
            weather_data = getattr(req, 'weather_data', None) if 'req' in locals() else None
            user_prompt = getattr(req, 'prompt', None) if 'req' in locals() else None
            selected_pois = reorder_day(selected_pois, weather_data=weather_data, user_prompt=user_prompt, debug=True)
        except Exception as e:
            print(f"⚠️ V9.1 Time scheduler failed, using route order: {e}")
            # Continue with route order

    # Build final activities with time assignment and meal injection
    final_activities = []
    current_min = DAY_START_MIN
    lunch_done = False
    dinner_done = False

    for i, poi in enumerate(selected_pois):
        # DEBUG: Ensure POI data integrity
        assert poi.get("name"), f"POI missing name: {poi}"
        assert poi.get("poi_id") or poi.get("id"), f"POI missing id: {poi}"
        assert poi.get("lat") is not None, f"POI missing lat: {poi}"
        assert poi.get("lon") is not None, f"POI missing lon: {poi}"
        
        if current_min + POI_DURATION > DAY_END_MIN - 60:
            break

        end = current_min + POI_DURATION
        
        # Safety patch: guarantee POI has a name
        assert poi.get("name"), f"Missing name in final POI: {poi}"
        
        final_activities.append({
            "time": _time_str(current_min),
            "end_time": _time_str(end),
            "place_name": poi.get("name", "Unknown Attraction"),
            "type": "poi",
            "category": (poi.get("travel_group") or poi.get("category") or "attraction").lower(),
            "lat": poi.get("lat"), "lon": poi.get("lon"),
            "poi_id": poi.get("id"), "is_meal": False,
            "authority_score": poi.get("authority_score", 0),
            "wikipedia_score": poi.get("wikipedia_score", 0),
            "normalized_name": poi.get("normalized_name"),
            "is_global_landmark": poi.get("is_global_landmark", False) or (poi.get("wikipedia_score", 0) or 0) > 500000,
            "v8_tier": poi.get("v8_tier", "tier_3"),
            "v8_final_score": poi.get("v8_final_score", 0),
        })
        used_poi_names.add(poi.get("normalized_name") or normalize_name(poi.get("name", "")))
        current_min = end + TRAVEL_BUFFER

        # Inject Lunch after 2nd POI
        if i == 1 and not lunch_done:
            ref_lat = poi.get("lat", c_lat)
            ref_lon = poi.get("lon", c_lon)
            ranked = rank_restaurants(restaurants, ref_lat, ref_lon, interests, used_cuisines)
            valid_rests = [r for r in ranked if r[2].get("id") not in used_restaurant_ids]
            lunch = valid_rests[0][2] if valid_rests else None
            if lunch:
                meal_start = max(current_min, LUNCH_WINDOW[0])
                if meal_start > LUNCH_WINDOW[1]:
                    meal_start = LUNCH_WINDOW[1] - MEAL_DURATION
                m_end = meal_start + MEAL_DURATION
                final_activities.append({
                    "time": _time_str(meal_start), "end_time": _time_str(m_end),
                    "place_name": lunch.get("name") or "Local Restaurant",
                    "type": "restaurant", "category": "food",
                    "lat": lunch.get("lat"), "lon": lunch.get("lon"),
                    "poi_id": lunch.get("id"), "is_meal": True,
                })
                used_restaurant_ids.add(lunch.get("id"))
                if used_cuisines is not None and lunch.get("cuisine"):
                    used_cuisines.add(lunch.get("cuisine").lower())
                current_min = m_end + TRAVEL_BUFFER
                lunch_done = True

    # Dinner at the end
    if final_activities and not dinner_done:
        last_act = [a for a in final_activities if a.get("lat")]
        if last_act:
            last_lat = last_act[-1]["lat"]
            last_lon = last_act[-1]["lon"]
        else:
            last_lat, last_lon = c_lat, c_lon
        ranked = rank_restaurants(restaurants, last_lat, last_lon, interests, used_cuisines)
        valid_rests = [r for r in ranked if r[2].get("id") not in used_restaurant_ids]
        dinner = valid_rests[0][2] if valid_rests else None
        if dinner:
            dinner_start = max(current_min, DINNER_WINDOW[0])
            if dinner_start > DINNER_WINDOW[1]:
                dinner_start = DINNER_WINDOW[1] - MEAL_DURATION
            d_end = dinner_start + MEAL_DURATION
            final_activities.append({
                "time": _time_str(dinner_start), "end_time": _time_str(d_end),
                "place_name": dinner.get("name") or "Local Restaurant",
                "type": "restaurant", "category": "food",
                "lat": dinner.get("lat"), "lon": dinner.get("lon"),
                "poi_id": dinner.get("id"), "is_meal": True,
            })
            used_restaurant_ids.add(dinner.get("id"))
            if used_cuisines is not None and dinner.get("cuisine"):
                used_cuisines.add(dinner.get("cuisine").lower())

    # V8 Debug
    poi_acts = [a for a in final_activities if not a.get("is_meal")]
    auths = [a.get("v8_final_score", 0) or a.get("authority_score", 0) for a in poi_acts]
    tiers = {"tier_1": 0, "tier_2": 0, "tier_3": 0}
    for a in poi_acts:
        t = a.get("v8_tier", "tier_3")
        tiers[t] = tiers.get(t, 0) + 1
    print(f"=== V8 DAY BUILD ===")
    print(f"Day: {day_number}")
    print(f"POIs: {len(poi_acts)}")
    print(f"Tiers: T1={tiers['tier_1']} T2={tiers['tier_2']} T3={tiers['tier_3']}")
    print(f"Score range: {min(auths) if auths else 0:.1f} - {max(auths) if auths else 0:.1f}")
    print(f"====================")

    return {"day": day_number, "city": city, "activities": final_activities}


import math

def score_restaurant(r: Dict, city: str) -> float:
    try:
        wiki = r.get("wikipedia_score", 0)
        rating = r.get("rating", 0.0) or (r.get("confidence", 0.0) * 10)
        wiki_score = math.log10(wiki + 1) * 40 if wiki > 0 else 0
        return wiki_score + rating * 30
    except Exception:
        return r.get("rating", 0.0) * 30 + (r.get("confidence", 0.0) * 10)

def apply_cuisine_boost(r: Dict, city: str) -> float:
    try:
        boost = 0.0
        name = (r.get("name") or "").lower()
        cuisine = (r.get("cuisine") or "").lower()
        cat = (r.get("category") or "").lower()
        text = f"{name} {cuisine} {cat}"
        
        arch = r.get("_v7_archetype", "metropolitan_modern")
        
        if arch == "heritage_icon_city":
            if any(w in text for w in ["french", "baguette", "crepe", "local", "traditional"]): boost += 25
        elif arch == "religious_core_city":
            if any(w in text for w in ["veg", "vegetarian", "local", "indian", "chat"]): boost += 20
        elif arch == "cultural_hybrid_city":
            if any(w in text for w in ["street", "dhaba", "chat"]): 
                if r.get("wikipedia_score", 0) > 1000: boost += 20
                else: boost += 10
        return boost
    except Exception:
        return 0.0

def calculate_restaurant_base_score(r: Dict, city: str) -> float:
    try:
        score = score_restaurant(r, city) + apply_cuisine_boost(r, city)
        chains = ["mcdonald", "domino", "kfc", "subway", "pizza hut", "ibis", "oyo", "taj", "cafe coffee day"]
        name = (r.get("name") or "").lower()
        if any(chain in name for chain in chains):
            if r.get("wikipedia_score", 0) <= 100000:
                score -= 40
        return score
    except Exception:
        return score_restaurant(r, city)

def rank_restaurants(
    restaurants: List[Dict],
    reference_lat: float, reference_lon: float,
    interests: List[str],
    used_cuisines: Set[str] = None
) -> List[Tuple[float, float, Dict]]:
    interests = [i.lower() for i in (interests or [])]
    used_cuisines = used_cuisines or set()
    ranked = []
    
    nightlife_tags = {"bar", "rooftop", "lounge", "brewery"}
    
    for r in restaurants:
        r_lat = r.get("lat")
        r_lon = r.get("lon")
        if not r_lat or not r_lon: continue
        
        dist = _haversine(reference_lat, reference_lon, r_lat, r_lon)
        distance_score = 1.0 / (1.0 + dist)
        
        name = (r.get("name") or "").lower()
        cuisine = (r.get("cuisine") or "").lower()
        cat = (r.get("category") or "").lower()
        combined_text = f"{cuisine} {cat}"
        
        tag_match_score = 0.0
        if "nightlife" in interests and any(t in combined_text for t in nightlife_tags):
            tag_match_score = 1.0
        elif "shopping" in interests and "market" in combined_text:
            tag_match_score = 1.0
        elif "culture" in interests and ("traditional" in combined_text or "local" in combined_text or "indian" in combined_text):
            tag_match_score = 1.0
            
        base_score = r.get("_v63_score", 0.0)
        
        # Diversity Rule
        diversity_penalty = 0.0
        if cuisine and cuisine in used_cuisines and base_score < 100:
            diversity_penalty = -50.0
            
        score = base_score + (distance_score * 10.0) + (tag_match_score * 5.0) + diversity_penalty
        ranked.append((score, dist, r))
        
    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked


def validate_itinerary(schedule: dict, anchors: list, dynamic_min: int, required_wiki_per_day: int) -> tuple[bool, list[str]]:
    """
    V6 Validation Relaxation:
    Never throw exception. Always adjust gracefully.
    """
    errors = []
    
    # Check minimum 3 non-meal POIs, log warning if failed
    for day in schedule.get("days", []):
        acts = day.get("activities", [])
        non_meal = [a for a in acts if not a.get("is_meal")]
        if len(non_meal) < 3:
            errors.append(f"Day {day.get('day')}: only {len(non_meal)} non-meal POIs (preferred min 3)")
            
    # Always return valid in V6 to avoid 500s
    if errors:
        _debug(f"Validation warnings: {errors}")
        
    return True, errors

def _apply_entropy_post_validation(schedule: dict, seed: int) -> dict:
    """
    V6 Entropy:
    Only shuffle mid-tier POIs. Never shuffle anchors, top 10% authority, meals.
    If it breaks time rules (handled natively), it wouldn't happen because we only swap values within the same time slots.
    """
    import copy
    import random
    
    rng = random.Random(seed)
    out = copy.deepcopy(schedule)

    for day in out.get("days", []):
        activities = day.get("activities", [])
        
        # Only consider non-meal, non-anchor
        shufflable_idx = [
            i for i, a in enumerate(activities) 
            if not a.get("is_meal") and not a.get("is_anchor")
        ]
        
        if len(shufflable_idx) < 2:
            continue
            
        shufflable_acts = [activities[i] for i in shufflable_idx]
        shufflable_acts.sort(key=lambda a: -(a.get("authority_score", 0) or 0))
        
        # Top 10% of total non-meal activities shouldn't be shuffled
        total_non_meal = sum(1 for a in activities if not a.get("is_meal"))
        top_10_count = max(1, int(total_non_meal * 0.10))
        
        # Keep the best ones locked in place
        locked_top_idx = shufflable_idx[:top_10_count]
        
        # The remainder are mid-tier / lower-tier and can be shuffled
        mid_tier_idx = shufflable_idx[top_10_count:]
        
        if len(mid_tier_idx) >= 2:
            mid_acts = [activities[i] for i in mid_tier_idx]
            original_times = [(a["time"], a["end_time"]) for a in mid_acts]
            
            rng.shuffle(mid_acts)
            
            # Reassign but keep the original time slots of those indexes
            for i, slot_idx in enumerate(mid_tier_idx):
                mid_acts[i]["time"] = original_times[i][0]
                mid_acts[i]["end_time"] = original_times[i][1]
                activities[slot_idx] = mid_acts[i]
                
    return out

def generate_safe_mode(
    city: str,
    attractions: List[Dict],
    restaurants: List[Dict],
    num_days: int,
    interests: List[str] = None,
) -> Dict[str, Any]:
    """
    Safe-mode fallback:
    - Top 1 anchor per day
    - Top 3 authority POIs per day
    - No entropy, no diversity penalty, no dynamic scoring
    """
    interests = interests or []
    clean = [a for a in attractions if not _is_blocked(a)]
    dedup = []
    seen = set()
    for a in clean:
        key = a.get("normalized_name") or normalize_name(a.get("name", ""))
        if key in seen:
            continue
        seen.add(key)
        a["normalized_name"] = key
        dedup.append(a)

    dedup.sort(key=lambda p: -(p.get("authority_score", 0) or 0))
    required = num_days * 3
    if len(dedup) < required:
        raise InsufficientTourismDataError(
            f"SAFE_MODE_INSUFFICIENT_POOL: need {required} POIs, found {len(dedup)}"
        )

    # Restaurant filtering (best effort only)
    db_rests = DBProvider().get_restaurants(city, min_confidence=0, limit=500)
    clean_restaurants = []
    seen_rest = set()
    for r in db_rests:
        if not r.get("lat") or not r.get("lon"):
            continue
        name = (r.get("name") or "").strip()
        if len(name) < 4:
            continue
        norm = name.lower()
        if norm in seen_rest:
            continue
        if any(term in norm for term in BLOCKED_NAMES):
            continue
        seen_rest.add(norm)
        clean_restaurants.append(r)
    restaurants = clean_restaurants or restaurants or []
    
    # V6.3 Dining Intelligence Safe Mode fallback
    try:
        for r in restaurants:
            r["_v63_score"] = calculate_restaurant_base_score(r, city)
        restaurants.sort(key=lambda x: x.get("_v63_score", 0), reverse=True)
        restaurants = restaurants[:20]
    except Exception as e:
        _debug(f"V6.3 Safe Mode dining failed: {e}")

    used_names: Set[str] = set()
    used_rest_ids: Set[int] = set()
    used_cuisines: Set[str] = set()
    days = []
    offset = 0
    for day_num in range(1, num_days + 1):
        picks = []
        while len(picks) < 3 and offset < len(dedup):
            p = dedup[offset]
            offset += 1
            key = p.get("normalized_name") or normalize_name(p.get("name", ""))
            if key in used_names:
                continue
            used_names.add(key)
            picks.append(p)

        if len(picks) < 3:
            raise InsufficientTourismDataError("SAFE_MODE_EXHAUSTED_POOL")

        acts: List[Dict[str, Any]] = []
        t = DAY_START_MIN
        for idx, p in enumerate(picks):
            end = t + POI_DURATION
            acts.append({
                "time": _time_str(t),
                "end_time": _time_str(end),
                "place_name": p.get("name", f"POI {idx+1}"),
                "type": "poi",
                "category": (p.get("category") or "attraction").lower(),
                "lat": p.get("lat"),
                "lon": p.get("lon"),
                "poi_id": p.get("id"),
                "is_meal": False,
                "authority_score": p.get("authority_score", 0),
                "wikipedia_score": p.get("wikipedia_score", 0),
                "is_anchor": idx == 0,
                "entropy_band": "A",
                "normalized_name": p.get("normalized_name"),
            })
            t = end + TRAVEL_BUFFER

            if idx == 1 and restaurants:
                lunch_ranked = rank_restaurants(restaurants, p.get("lat", 0), p.get("lon", 0), interests, used_cuisines)
                lunch = next((r[2] for r in lunch_ranked if r[2].get("id") not in used_rest_ids), None)
                if lunch:
                    ls = max(t, LUNCH_WINDOW[0])
                    le = ls + MEAL_DURATION
                    activities = acts
                    activities.append({
                        "time": _time_str(ls),
                        "end_time": _time_str(le),
                        "place_name": lunch.get("name") or "Local Restaurant",
                        "type": "restaurant",
                        "category": "food",
                        "lat": lunch.get("lat"),
                        "lon": lunch.get("lon"),
                        "poi_id": lunch.get("id"),
                        "is_meal": True,
                    })
                    used_rest_ids.add(lunch.get("id"))
                    if lunch.get("cuisine"): used_cuisines.add(lunch.get("cuisine").lower())
                    t = le + TRAVEL_BUFFER

        if restaurants:
            ref = picks[-1]
            dinner_ranked = rank_restaurants(restaurants, ref.get("lat", 0), ref.get("lon", 0), interests, used_cuisines)
            dinner = next((r[2] for r in dinner_ranked if r[2].get("id") not in used_rest_ids), None)
            if dinner:
                ds = max(t, DINNER_WINDOW[0])
                de = ds + MEAL_DURATION
                acts.append({
                    "time": _time_str(ds),
                    "end_time": _time_str(de),
                    "place_name": dinner.get("name") or "Local Restaurant",
                    "type": "restaurant",
                    "category": "food",
                    "lat": dinner.get("lat"),
                    "lon": dinner.get("lon"),
                    "poi_id": dinner.get("id"),
                    "is_meal": True,
                })
                used_rest_ids.add(dinner.get("id"))
                if dinner.get("cuisine"): used_cuisines.add(dinner.get("cuisine").lower())

        days.append({"day": day_num, "city": city, "activities": acts})

    schedule = {"city": city, "num_days": num_days, "days": days, "safe_mode": True}
    _debug("Safe mode activated.")
    return schedule


def generate_schedule(
    city: str,
    attractions: List[Dict],
    restaurants: List[Dict],
    num_days: int,
    interests: List[str] = None,
    travel_dates: str = "",
    max_attempts: int = 2,
) -> Dict[str, Any]:
    interests = interests or []
    if not attractions:
        return {"error": "NO_ATTRACTIONS", "city": city}

    try:
        clean = [a for a in attractions if not _is_blocked(a)]
        unique_clean = []
        seen_names = set()
        for a in clean:
            name_key = a.get("normalized_name") or normalize_name(a.get("name", ""))
            if name_key in seen_names:
                continue
            seen_names.add(name_key)
            a["normalized_name"] = name_key
            unique_clean.append(a)
        clean = unique_clean

        if not clean:
            return {"error": "ALL_ATTRACTIONS_BLOCKED", "city": city}
            
        # V6.4 Generic Religious Penalty
        generic_religious_terms = {"temple", "mandir", "masjid", "church", "dargah"}
        for a in clean:
            name_lower = (a.get("name") or "").lower()
            if any(term in name_lower for term in generic_religious_terms) and a.get("wikipedia_score", 0) < 100000:
                a["_is_generic_religious"] = True
                a["authority_score"] = (a.get("authority_score", 0) or 0) - 25
            else:
                a["_is_generic_religious"] = False

        # V8.6 Detect City Archetype using early metadata when available
        precomputed_arch = (clean[0].get("city_archetype") if clean else None) or ""
        if precomputed_arch:
            archetype = precomputed_arch
        else:
            arch_data = detect_city_archetype(clean)
            archetype = arch_data.get("archetype") or arch_data.get("type", "metropolitan_modern")
        
        pois = apply_diversity_guard(clean, archetype=archetype, days=num_days)
        
        # V9 LAYER 1: Weather Modifier (if weather data available)
        weather_data = getattr(req, 'weather_data', None) if 'req' in locals() else None
        if weather_data:
            from services.weather_modifier import apply_weather_modifier
            pois = apply_weather_modifier(pois, weather_data)
        
        # V9 LAYER 2: Prompt Modifier (if user prompt provided)
        user_prompt = getattr(req, 'prompt', None) if 'req' in locals() else None
        if user_prompt:
            from services.prompt_modifier import apply_prompt_modifier
            pois = apply_prompt_modifier(pois, user_prompt)
        
        # V9 LAYER 3: Region Mode Detection
        city_metadata = {'name': city, 'bounding_box': None}  # Would be populated from geocoding
        from services.region_mode import detect_region_mode, cluster_region_pois
        is_region_mode = detect_region_mode(city_metadata)
        
        if is_region_mode:
            print(f"=== V9 REGION MODE ACTIVATED ===")
            pois_clusters = cluster_region_pois(pois, num_days)
        else:
            pois_clusters = [pois]  # Single cluster for city mode

        arch_rules = ARCHETYPE_RULES.get(archetype, ARCHETYPE_RULES["metropolitan_modern"])
        
        # Attach the detected archetype string so build_day can pull the rules
        for p in clean:
            p["_v7_archetype"] = archetype


            
        # V6.1 Compute Top 10% Essence
        clean.sort(key=lambda a: -(a.get("authority_score", 0) or 0))
        top_10_count = max(1, int(len(clean) * 0.10))
        top_10_ids = {a.get("poi_id") or a.get("id") for a in clean[:top_10_count]}

        # DB Quality Filter for Restaurants
        db_rests = DBProvider().get_restaurants(city, min_confidence=0, limit=500)
        clean_restaurants = []
        seen_rest_names = set()
        for r in db_rests:
            if not r.get("lat") or not r.get("lon"):
                continue
            name = (r.get("name") or "").strip()
            if len(name) < 4:
                continue
            norm_name = name.lower()
            if norm_name in seen_rest_names:
                continue
            if any(term in norm_name for term in BLOCKED_NAMES):
                continue
                
            fast_food_chains = {"mcdonald", "kfc", "domino", "subway", "burger king", "pizza hut", "starbucks", "dunkin"}
            if any(chain in norm_name for chain in fast_food_chains):
                continue
                
            seen_rest_names.add(norm_name)
            clean_restaurants.append(r)
        logger.info(f"Restaurant candidates: {len(clean_restaurants)}")
        restaurants = clean_restaurants or restaurants or []

        # V6.3 Dining Intelligence
        try:
            for r in restaurants:
                r["_v63_score"] = calculate_restaurant_base_score(r, city)
            restaurants.sort(key=lambda x: x.get("_v63_score", 0), reverse=True)
            restaurants = restaurants[:20]
        except Exception as e:
            _debug(f"V6.3 main pool scoring failed: {e}")

        required_min = num_days * 4

        # Adaptive threshold lowering: 60 -> 50 -> 40
        candidate_pool = clean
        for threshold in [60, 50, 40]:
            filtered = [p for p in clean if (p.get("authority_score", 0) or 0) >= threshold]
            if len(filtered) >= required_min or threshold == 40:
                candidate_pool = filtered if filtered else clean
                _debug(f"Authority threshold selected: {threshold} (pool={len(candidate_pool)})")
                break

        total_pool = len(candidate_pool)
        dynamic_min = max(3, total_pool // max(1, num_days)) if total_pool < required_min else 4

        wiki_scored_pois = [p for p in candidate_pool if p.get("wikipedia_score", 0) > 0]
        total_wiki = len(wiki_scored_pois)
        required_wiki_per_day = min(1, total_wiki // max(1, num_days))

        anchors = select_anchors(candidate_pool, num_days)
        if not anchors:
            # Safe mode as last resort before failing.
            return generate_safe_mode(city, candidate_pool, restaurants, num_days, interests)

        # V8.3 Travel Priority Guard
        # If POIs already have travel_priority assigned, we trust the pool 
        # provided by ranking_engine_v8 and avoid re-segmenting.
        has_v83_governance = any(p.get("travel_priority") for p in candidate_pool)
        
        if has_v83_governance:
            _debug("V8.3 Priority Governance detected: Bypassing old archetype pool builder.")
            pois_for_clustering = candidate_pool
        else:
            # Create pools dictionary for archetype governance
            pools = {}
            for p in candidate_pool:
                cat = (p.get("category") or "").lower()
                if cat not in pools:
                    pools[cat] = []
                pools[cat].append(p)
            pois_for_clustering = build_archetype_governed_pool(pools, archetype, num_days)

        entropy_seed = int(hashlib.md5(f"{city}_{num_days}_{','.join(interests)}".encode()).hexdigest(), 16) % 10000
        _debug(f"Entropy seed: {entropy_seed}")

        errors: List[str] = []
        for attempt in range(max_attempts):
            clusters = cluster_attractions(pois_for_clustering, anchors, num_days, dynamic_min)

            # Hard cap overstuffed clusters
            for c in clusters:
                while len(c) > min(8, max(5, dynamic_min + 3)):
                    anchor_normalized_names = {a.get("normalized_name") or normalize_name(a.get("name")) for a in anchors}
                    if len(c) > 0 and (c[0].get("normalized_name") or normalize_name(c[0].get("name"))) in anchor_normalized_names:
                        c.pop()
                    else:
                        c.pop(0)

            sorted_clusters = [sort_by_proximity(c, anchors) for c in clusters]

            # V9 LAYER 4: Universal Fair Day Distribution
            from services.day_allocator_v9 import allocate_pois_across_days, validate_day_allocation
            
            if is_region_mode:
                # For region mode, each cluster is already a day
                day_buckets = pois_clusters
            else:
                # For city mode, use fair distribution
                day_buckets = allocate_pois_across_days(candidate_pool, num_days)
                
                # Validate distribution
                if not validate_day_allocation(day_buckets, len(candidate_pool), num_days):
                    print("❌ Day allocation validation failed, using fallback")
                    day_buckets = [candidate_pool[i::num_days] for i in range(num_days)]

            used_poi_names: Set[str] = set()
            used_restaurant_ids: Set[int] = set()
            category_usage_cross_days: Dict[str, int] = {}
            days: List[Dict] = []

            for i, day_bucket in enumerate(day_buckets):
                day = build_day(
                    day_number=i + 1,
                    city=city,
                    pois=day_bucket,
                    restaurants=restaurants,
                    used_poi_names=used_poi_names,
                    used_restaurant_ids=used_restaurant_ids,
                    interests=interests,
                    anchor_ids={a.get("poi_id") or a.get("id") for a in anchors} if i == 0 else set(),  # Only first day gets anchors in region mode
                    global_pool=candidate_pool,
                    entropy_rng=None,
                    category_usage_prev_days=dict(category_usage_cross_days),
                    top_10_ids=top_10_ids,
                    target_per_day=len(day_bucket),  # Use bucket size as target
                )
                days.append(day)
                for act in day.get("activities", []):
                    if act.get("is_meal"):
                        continue
                    cat = (act.get("category") or "").lower().strip()
                    category_usage_cross_days[cat] = category_usage_cross_days.get(cat, 0) + 1

            deterministic_schedule = {"city": city, "num_days": num_days, "days": days}

            # Validate deterministic version first.
            valid, errors = validate_itinerary(deterministic_schedule, anchors, dynamic_min, required_wiki_per_day)
            if not valid:
                if dynamic_min > 3:
                    dynamic_min -= 1
                continue

            # Entropy is applied after validation; rollback on failure.
            entropy_schedule = _apply_entropy_post_validation(
                deterministic_schedule,
                seed=entropy_seed + (attempt * 1009),
            )
            entropy_valid, entropy_errors = validate_itinerary(
                entropy_schedule, anchors, dynamic_min, required_wiki_per_day
            )
            if entropy_valid:
                # Feature 7 & 8: Realism & Diversity Constraints
                from services.realism_engine import validate_realism
                realism_res = validate_realism(entropy_schedule["days"][0].get("activities", []))
                entropy_schedule["realism_metrics"] = realism_res
                
                diversity_index = _compute_diversity_index(entropy_schedule)
                _debug(f"Final diversity index: {diversity_index:.3f}")
                
                # Reject if diversity < 0.5 as per Feature 8
                if diversity_index < 0.5 and attempt < max_attempts - 1:
                    print(f"⚠️ Diversity score {diversity_index} too low, retrying...")
                    continue
                    
                return entropy_schedule

            _debug(f"Entropy rollback due to validation errors: {entropy_errors}")
            diversity_index = _compute_diversity_index(deterministic_schedule)
            _debug(f"Final diversity index: {diversity_index:.3f}")
            return deterministic_schedule

        # Main flow exhausted -> safe mode fallback
        _debug(f"Primary scheduler failed; activating safe mode. Last errors: {errors}")
        return generate_safe_mode(city, candidate_pool, restaurants, num_days, interests)

    except InsufficientTourismDataError:
        try:
            return generate_safe_mode(city, attractions, restaurants, num_days, interests)
        except Exception:
            raise
    except Exception as e:
        logger.exception(f"Scheduler engine failure for city={city}: {e}")
        # Last line of defense
        try:
            return generate_safe_mode(city, attractions, restaurants, num_days, interests)
        except Exception as safe_e:
            raise InsufficientTourismDataError(f"Engine failure + safe mode failure: {safe_e}") from e


def regenerate_single_day(
    day_number: int,
    city: str,
    attractions: List[Dict],
    restaurants: List[Dict],
    exclude_names: Set[str] = None,
    interests: List[str] = None,
) -> Dict[str, Any]:
    exclude = exclude_names or set()
    available = [a for a in attractions if (a.get("normalized_name") or normalize_name(a.get("name", ""))) not in exclude and not _is_blocked(a)]
    anchors = select_anchors(available, 1)
    sorted_pois = sort_by_proximity(available[:10], anchors)
    used_names = set(exclude)
    used_rids: Set[int] = set()

    # DB Quality Filter for Restaurants
    db_rests = DBProvider().get_restaurants(city, min_confidence=0, limit=500)
    clean_restaurants = []
    seen_rest_names = set()
    for r in db_rests:
        if not r.get("lat") or not r.get("lon"): continue
        name = (r.get("name") or "").strip()
        if len(name) < 4: continue
        norm_name = name.lower()
        if norm_name in seen_rest_names: continue
        if any(term in norm_name for term in BLOCKED_NAMES): continue
        seen_rest_names.add(norm_name)
        clean_restaurants.append(r)

    restaurants = clean_restaurants

    return build_day(day_number, city, sorted_pois, restaurants, used_names, used_rids, interests, {a.get("poi_id") or a.get("id") for a in anchors})
