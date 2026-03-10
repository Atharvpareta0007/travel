"""
V8 Ranking Engine — Layer 3: Central Scoring Orchestrator

Computes the final authority score for every POI using:
- Wikipedia Authority (wiki_score_v8)
- OSM Category Weights
- Anchor Bonus
- Experience Boost
- Multiplicative Dampeners (micro-object, duplicate theme, density outlier)

Formula:
    authority_component  = wiki_score * 4
    category_component   = osm_weight * 2
    anchor_component     = anchor_bonus * 4
    experience_component = experience_bonus * 3

    raw_score = sum of components

    Apply dampeners AFTER:
        micro_object   → × 0.6
        duplicate_theme → × 0.7
        outside_cluster → × 0.85

    final_score = round(raw_score * dampeners, 2)
"""

import math
import logging
from typing import List, Dict, Set, Optional
from collections import Counter

logger = logging.getLogger(__name__)

# ── OSM Category Weights ─────────────────────────────────────
OSM_WEIGHTS = {
    "attraction": 5,
    "museum": 4,
    "monument": 4,
    "gallery": 3,
    "castle": 4,
    "fort": 4,
    "palace": 5,
    "archaeological_site": 3,
    "zoo": 3,
    "theme_park": 3,
    "viewpoint": 2,
    "market": 3,
    "bazaar": 3,
    "heritage": 3,
    "park": 2,
    "garden": 2,
    "nature_reserve": 2,
    "waterfall": 2,
    "peak": 2,
    "beach": 2,
    "place_of_worship": 2,
    "artwork": -3,
    "memorial": -2,
    "ruins": 1,
    "tomb": 0,
    "wayside_cross": -3,
    "wayside_shrine": -3,
}

# ── Experience Keywords ───────────────────────────────────────
EXPERIENCE_KEYWORDS = {
    "aarti", "cruise", "bazaar", "night market", "heritage walk",
    "food street", "ghat", "boat ride", "safari", "cooking class",
    "walking tour", "street food", "sound and light", "light show"
}


def _get_osm_weight(poi: Dict) -> int:
    """Get the OSM category weight for a POI."""
    cat = (poi.get("category") or "").lower().strip()
    weight = OSM_WEIGHTS.get(cat, 0)
    
    # Also check raw tags for additional signal
    tags = poi.get("tags", {})
    tourism = tags.get("tourism", "").lower()
    historic = tags.get("historic", "").lower()
    natural = tags.get("natural", "").lower()
    
    if tourism and tourism in OSM_WEIGHTS:
        weight = max(weight, OSM_WEIGHTS[tourism])
    if historic and historic in OSM_WEIGHTS:
        weight = max(weight, OSM_WEIGHTS[historic])
    if natural == "water":
        weight = max(weight, 2)
    
    return weight


def _get_experience_bonus(poi: Dict) -> float:
    """Detect experiential POIs via keyword map."""
    name = (poi.get("name") or "").lower()
    tags_str = str(poi.get("tags", {})).lower()
    combined = name + " " + tags_str
    
    for keyword in EXPERIENCE_KEYWORDS:
        if keyword in combined:
            return 3.0
    return 0.0


def _detect_duplicate_themes(pois: List[Dict]) -> Dict[str, int]:
    """Count category occurrences to detect duplicate themes."""
    cat_counts = Counter()
    for p in pois:
        cat = (p.get("category") or "").lower().strip()
        if cat:
            cat_counts[cat] += 1
    return dict(cat_counts)


    return dict(cat_counts)


# ── V8.4 CONTROLLED SLOT ALLOCATION — Blueprints ──
# Sightseeing slots target = 10 for 2-day period
SLOT_BLUEPRINTS = {
    "heritage_icon_city": {
        "ICON": 4,
        "MAJOR_ATTRACTION": 3,
        "SIGNATURE_EXPERIENCE": 2,
        "CULTURAL_AREA": 1
    },
    "religious_core_city": {
        "ICON": 2, # Expected Temples
        "SIGNATURE_EXPERIENCE": 2, # Aarti/Rituals
        "CULTURAL_AREA": 2, # Markets/Chowks
        "MAJOR_ATTRACTION": 4 # Ghats/Major Shrines
    },
    "cultural_hybrid_city": {
        "MAJOR_ATTRACTION": 4, # Palace/Heritage
        "CULTURAL_AREA": 2, # Market/Food
        "SIGNATURE_EXPERIENCE": 2, # Experiences
        "ICON": 2 # Global Landmarks
    },
    "metropolitan_modern": {
        "ICON": 2,
        "MAJOR_ATTRACTION": 4,
        "SIGNATURE_EXPERIENCE": 2,
        "CULTURAL_AREA": 2
    }
}

MICRO_LEAKAGE_KEYWORDS = {
    "statue", "fountain", "grille", "gate", "wing", "section", "zone", "serre", 
    "collection", "trompe", "pond", "square", "tower"
}

def assign_travel_priority(poi: Dict) -> str:
    """
    V8.3: Categorize POI into its Travel Priority slot.
    """
    wiki_views = poi.get("wikipedia_score", 0) or 0
    auth_score = poi.get("v8_final_score", 0) or poi.get("authority_score", 0) or 0
    tags = poi.get("tags", {})
    name_lower = (poi.get("name") or "").lower()
    cat = (poi.get("category") or "").lower().strip()
    
    # 1. ICON (Global Landmark)
    # wiki > 500k OR authority > 150
    if wiki_views > 500000 or auth_score > 150:
        return "ICON"
    
    # 2. MAJOR_ATTRACTION
    # wiki > 100k OR museum/monument/castle/palace
    if (wiki_views > 100000 
        or tags.get("tourism") == "museum" 
        or cat == "museum"
        or tags.get("historic") == "monument"
        or cat in ("monument", "castle", "palace", "fort")):
        return "MAJOR_ATTRACTION"
        
    # 3. SIGNATURE_EXPERIENCE
    # cruise, aarti, bazaar, heritage walk, river
    sig_keywords = {"cruise", "aarti", "bazaar", "heritage walk", "river", "boat", "safari"}
    if any(k in name_lower for k in sig_keywords):
        return "SIGNATURE_EXPERIENCE"
        
    # 4. CULTURAL_AREA
    # neighborhood, market, square
    if (cat in ("market", "bazaar") 
        or "market" in name_lower 
        or "neighborhood" in name_lower 
        or "square" in name_lower 
        or "chowk" in name_lower):
        return "CULTURAL_AREA"
        
    # 5. FILLER
    return "FILLER"


def rank_pois(
    pois: List[Dict],
    anchor_ids: Set[str] = None,
    interests: List[str] = None,
    num_days: int = 2,
) -> List[Dict]:
    """
    V8 Central Ranking Engine.
    
    Computes final_score for each POI using the V8 formula
    with multiplicative dampening and hierarchical consolidation.
    """
    anchor_ids = anchor_ids or set()
    interests = interests or []
    
    # Layer 2.5: Parent Consolidation (V8.1)
    from services.poi_classifier import consolidate_sub_features
    pois = consolidate_sub_features(pois, num_days=num_days)

    if not pois:
        return []

    # Pre-compute duplicate theme counts
    theme_counts = _detect_duplicate_themes(pois)
    
    for poi in pois:
        # === Component Scores ===
        wiki_score = poi.get("wiki_score_v8", 0) or 0
        osm_weight = _get_osm_weight(poi)
        experience_bonus = _get_experience_bonus(poi)
        
        # Anchor bonus: +4 if this POI is a pre-selected anchor
        anchor_bonus = 4.0 if poi.get("id") in anchor_ids else 0.0
        
        # Interest match bonus
        interest_cats = set()
        from services.authority_scoring_engine import INTEREST_BOOST
        for i in interests:
            interest_cats.update(INTEREST_BOOST.get(i.lower(), set()))
        interest_match = 1.0 if (poi.get("category") or "").lower() in interest_cats else 0.0
        
        # === Raw Score ===
        authority_component = wiki_score * 4
        category_component = osm_weight * 2
        anchor_component = anchor_bonus * 4
        experience_component = experience_bonus * 3
        interest_component = interest_match * 10
        
        raw_score = (authority_component 
                     + category_component 
                     + anchor_component 
                     + experience_component 
                     + interest_component)
        
        # === Multiplicative Dampeners ===
        dampener = 1.0
        dampener_reasons = []
        
        # Micro-object dampening
        if poi.get("is_micro_object", False):
            dampener *= 0.6
            dampener_reasons.append("micro×0.6")
        
        # Duplicate theme dampening
        cat = (poi.get("category") or "").lower().strip()
        if cat and theme_counts.get(cat, 0) > 3:
            dampener *= 0.7
            dampener_reasons.append(f"dup_theme×0.7({cat})")
        
        # Note: outside_density_cluster × 0.85 is applied during day-building
        # since it requires geographic context
        
        v8_final_score = round(raw_score * dampener, 2)
        poi["v8_final_score"] = v8_final_score
        poi["authority_score"] = v8_final_score # Sync for scheduler backward-compat
        poi["v8_raw_score"] = round(raw_score, 2)
        poi["v8_dampener"] = round(dampener, 2)
        poi["v8_dampener_reasons"] = dampener_reasons
        poi["v8_experience_bonus"] = experience_bonus
        poi["v8_osm_weight"] = osm_weight
    
    # Sort by final score descending
    pois.sort(key=lambda x: -x.get("v8_final_score", 0))

    # Layer 3.5: Destination Worthiness Filter (V8.2)
    from services.poi_classifier import is_destination_worthy
    worthy_pois = []
    rejected_worthy = 0
    for poi in pois:
        is_worthy, reason = is_destination_worthy(poi)
        if is_worthy:
            worthy_pois.append(poi)
        else:
            rejected_worthy += 1
    
    # Layer 3.6: Dynamic Authority Floor (Rule 6)
    if worthy_pois:
        city_top_score = max(p.get("v8_final_score", 0) for p in worthy_pois)
        floor = city_top_score * 0.35
        floor_filtered = [p for p in worthy_pois if p.get("v8_final_score", 0) >= floor]
        rejected_floor = len(worthy_pois) - len(floor_filtered)
        
        # Fallback Safety: preserve at least num_days * 5 POIs if possible
        min_pool = num_days * 5
        if len(floor_filtered) < min_pool and len(worthy_pois) >= min_pool:
            print(f"!!! V8.2 FLOOR RELAXED: {len(floor_filtered)} < {min_pool}")
            pois = worthy_pois
        else:
            pois = floor_filtered
            if rejected_floor > 0:
                 print(f"V8.2 Authority Floor rejected: {rejected_floor} POIs (Floor: {floor:.2f})")
    else:
        pois = worthy_pois

    # Final Sort
    pois.sort(key=lambda x: -x.get("v8_final_score", 0))

    # Layer 4.0: Progressive Relaxation Slot Allocation (V8.5)
    # Use pre-computed archetype from early pipeline instead of recomputing
    archetype = "metropolitan_modern"
    if pois and pois[0].get("city_archetype"):
        archetype = pois[0].get("city_archetype")
    
    blueprint = SLOT_BLUEPRINTS.get(archetype, SLOT_BLUEPRINTS["metropolitan_modern"])

    for p in pois:
        p["travel_priority"] = assign_travel_priority(p)

    # 1. Initialize Master Pool & Floor (Rule 1)
    # Filter candidates by 40% city top score floor
    city_top_score = pois[0].get("v8_final_score", 0) if pois else 0
    min_floor_strict = city_top_score * 0.40
    
    # We keep the full list for relaxation but mark those above initial floor
    master_ranked = sorted(pois, key=lambda x: -x.get("v8_final_score", 0))
    pool_strict = [p for p in master_ranked if p.get("v8_final_score", 0) >= min_floor_strict]

    selected = []
    used_ids = set()

    # 2. Strict Slot Fill (Step 3)
    # Use pool_strict for archetype targets
    by_priority_strict = {prio: [p for p in pool_strict if p["travel_priority"] == prio] for prio in ["ICON", "MAJOR_ATTRACTION", "SIGNATURE_EXPERIENCE", "CULTURAL_AREA"]}
    
    for prio, target in blueprint.items():
        pool = by_priority_strict.get(prio, [])
        found = 0
        for p in pool:
            if found >= target: break
            if p.get("id") not in used_ids:
                selected.append(p)
                used_ids.add(p.get("id", ""))
                found += 1

    # 3. Progressive Relaxation (Step 4)
    sightseeing_target = 10
    
    # Phase 1: Authority >= 35%, No Fillers, No Micro
    if len(selected) < sightseeing_target:
        floor_p1 = city_top_score * 0.35
        p1_candidates = [p for p in master_ranked if p["v8_final_score"] >= floor_p1 and p.get("id") not in used_ids and p["travel_priority"] != "FILLER"]
        for p in p1_candidates:
            if len(selected) >= sightseeing_target: break
            name_low = (p.get("name") or "").lower()
            if not any(kw in name_low for kw in MICRO_LEAKAGE_KEYWORDS):
                selected.append(p)
                used_ids.add(p.get("id", ""))

    # Phase 2: Authority >= 30%, Tier B, No Micro
    if len(selected) < sightseeing_target:
        floor_p2 = city_top_score * 0.30
        p2_candidates = [p for p in master_ranked if p["v8_final_score"] >= floor_p2 and p.get("id") not in used_ids]
        for p in p2_candidates:
            if len(selected) >= sightseeing_target: break
            name_low = (p.get("name") or "").lower()
            if not any(kw in name_low for kw in MICRO_LEAKAGE_KEYWORDS):
                selected.append(p)
                used_ids.add(p.get("id"))

    # Phase 3: Final Backfill with Strict Micro Blacklist
    if len(selected) < sightseeing_target:
        p3_candidates = [p for p in master_ranked if p.get("id") not in used_ids]
        for p in p3_candidates:
            if len(selected) >= sightseeing_target: break
            name_low = (p.get("name") or "").lower()
            wiki_score = p.get("wikipedia_score", 0) or 0
            
            is_noise = False
            if any(kw in name_low for kw in MICRO_LEAKAGE_KEYWORDS):
                if wiki_score < 250000:
                    is_noise = True
                    
            if not is_noise:
                selected.append(p)
                used_ids.add(p.get("id"))

    # 4. Religious City Safeguard (Step 5)
    if archetype == "religious_core_city" and len(selected) < sightseeing_target:
        # Backfill non-religious first
        extra_non_rel = [p for p in master_ranked if p.get("id") not in used_ids and (p.get("category") or "").lower() != "place_of_worship"]
        for p in extra_non_rel:
            if len(selected) >= sightseeing_target: break
            selected.append(p)
            used_ids.add(p.get("id"))
            
    # 5. Final Sanity Filter (Step 6)
    final_pool = []
    final_floor = city_top_score * 0.30
    for p in selected:
        name_low = (p.get("name") or "").lower()
        wiki_views = p.get("wikipedia_score", 0) or 0
        score = p.get("v8_final_score", 0)
        
        is_bad = False
        if any(kw in name_low for kw in MICRO_LEAKAGE_KEYWORDS) and wiki_views < 200000:
            is_bad = True
        if score < final_floor and wiki_views < 100000: # Slightly relaxed for icons
            is_bad = True
            
        if not is_bad:
            final_pool.append(p)
        else:
            used_ids.discard(p.get("id"))

    # Re-backfill if sanity filter dropped items
    if len(final_pool) < sightseeing_target:
        last_pool = [p for p in master_ranked if p.get("id") not in used_ids]
        for p in last_pool:
            if len(final_pool) >= sightseeing_target: break
            name_l = (p.get("name") or "").lower()
            wiki_l = p.get("wikipedia_score", 0) or 0
            if not any(kw in name_l for kw in MICRO_LEAKAGE_KEYWORDS) or wiki_l > 500000:
                final_pool.append(p)
                used_ids.add(p.get("id"))

    # Re-sort for stability and sync for scheduler
    priority_map = {"ICON": 0, "MAJOR_ATTRACTION": 1, "SIGNATURE_EXPERIENCE": 2, "CULTURAL_AREA": 3, "FILLER": 4}
    final_pool.sort(key=lambda x: (priority_map.get(x["travel_priority"], 99), -x.get("v8_final_score", 0)))
    
    # Critical: Sync scores for scheduler compatibility
    for p in final_pool:
        p["authority_score"] = p.get("v8_final_score", 0)
    
    print(f"=== V8.5 RELAXATION REPORT ===")
    print(f"  Target: {sightseeing_target}")
    print(f"  Result: {len(final_pool)}")
    print(f"  Top Score: {city_top_score:.1f}")
    print(f"==============================")

    return final_pool
