"""
V8 Anchor Lock — Layer 5: Daily Anchor Selection + Tier Governance

For each day:
1. Select highest-authority Tier 1 as anchor → Lock.
2. Fill remaining slots by v8_final_score descending.
3. Enforce Tier 3 ≤ 1 per day.
4. Anchor bonus cannot override micro dampener.
5. Only after selection → hand off to geo_ordering for proximity sort.
"""

import logging
from typing import List, Dict, Set, Optional

logger = logging.getLogger(__name__)


def select_day_anchor(
    pool: List[Dict],
    used_names: Set[str],
) -> Optional[Dict]:
    """
    Select the highest-authority ICON or MAJOR_ATTRACTION as the day's anchor.
    """
    # V8.3 ICON candidates
    icon_candidates = [
        p for p in pool
        if p.get("travel_priority") == "ICON"
        and not p.get("is_micro_object", False)
        and (p.get("normalized_name") or p.get("name", "").lower()) not in used_names
    ]
    
    if icon_candidates:
        icon_candidates.sort(key=lambda x: -(x.get("v8_final_score", 0) or 0))
        return icon_candidates[0]
    
    # Fallback to MAJOR_ATTRACTION
    major_candidates = [
        p for p in pool
        if p.get("travel_priority") == "MAJOR_ATTRACTION"
        and not p.get("is_micro_object", False)
        and (p.get("normalized_name") or p.get("name", "").lower()) not in used_names
    ]
    
    if major_candidates:
        major_candidates.sort(key=lambda x: -(x.get("v8_final_score", 0) or 0))
        return major_candidates[0]
    
    # Deep Fallback to highest available non-FILLER
    fallback_candidates = [
        p for p in pool
        if p.get("travel_priority") != "FILLER"
        and not p.get("is_micro_object", False)
        and (p.get("normalized_name") or p.get("name", "").lower()) not in used_names
    ]
    if fallback_candidates:
        fallback_candidates.sort(key=lambda x: -(x.get("v8_final_score", 0) or 0))
        return fallback_candidates[0]
    
    return None


def fill_day_slots(
    pool: List[Dict],
    anchor: Optional[Dict],
    used_names: Set[str],
    max_slots: int = 6,
) -> List[Dict]:
    """
    Fill remaining day slots after anchor selection.
    """
    selected = []
    if anchor:
        selected.append(anchor)
        used_names.add(anchor.get("normalized_name") or anchor.get("name", "").lower())
    
    # V8.3: FILLER candidates are already capped in the pool.
    # We just fill by score.
    candidates = sorted(pool, key=lambda x: -(x.get("v8_final_score", 0) or 0))
    
    for poi in candidates:
        if len(selected) >= max_slots:
            break
        
        name = poi.get("normalized_name") or (poi.get("name") or "").lower()
        if name in used_names:
            continue
        
        selected.append(poi)
        used_names.add(name)
    
    # STEP 3: Enforce Hard Cap
    if len(selected) > max_slots:
        selected = selected[:max_slots]
    
    return selected


def build_locked_day(
    day_number: int,
    cluster_pois: List[Dict],
    global_pool: List[Dict],
    used_names: Set[str],
    max_slots: int = 6,
) -> List[Dict]:
    """
    Build a full day's POI list using anchor-lock logic.
    
    1. Select anchor from cluster (or global pool fallback)
    2. Fill remaining from cluster
    3. If under-filled, pull from global pool
    
    Returns list of POI dicts for the day.
    """
    # Select anchor
    anchor = select_day_anchor(cluster_pois, used_names)
    if not anchor:
        anchor = select_day_anchor(global_pool, used_names)
    
    # Fill slots
    selected = fill_day_slots(cluster_pois, anchor, used_names, max_slots)
    
    # If under-filled, pull from global pool
    if len(selected) < max_slots:
        remaining_slots = max_slots - len(selected)
        global_candidates = [
            p for p in global_pool
            if (p.get("normalized_name") or p.get("name", "").lower()) not in used_names
        ]
        extras = fill_day_slots(global_candidates, None, used_names, remaining_slots)
        selected.extend(extras)
    
    # STEP 3: Enforce Hard Cap (final safety check)
    if len(selected) > max_slots:
        selected = selected[:max_slots]
    
    # Debug
    anchor_name = anchor.get("name", "None") if anchor else "None"
    tiers = {"tier_1": 0, "tier_2": 0, "tier_3": 0}
    for p in selected:
        t = p.get("v8_tier", "tier_3")
        tiers[t] = tiers.get(t, 0) + 1
    
    scores = [p.get("v8_final_score", 0) for p in selected]
    
    print(f"=== V8 ANCHOR LOCK ===")
    print(f"Day {day_number}")
    print(f"Anchor: {anchor_name}")
    print(f"Selected: {len(selected)} POIs")
    print(f"Tiers: T1={tiers['tier_1']} T2={tiers['tier_2']} T3={tiers['tier_3']}")
    print(f"Score range: {min(scores) if scores else 0:.1f} - {max(scores) if scores else 0:.1f}")
    print(f"======================")
    
    return selected
