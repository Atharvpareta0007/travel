# ═══════════════════════════════════════════════════════════════
# Anchor Enforcer
# - Separates anchor POIs from regular POIs
# - Validates anchor presence and non-repetition in final itinerary
# - Integrates with day_builder to reserve anchor slots FIRST
# ═══════════════════════════════════════════════════════════════

from typing import List, Dict, Set, Tuple


def required_anchors(num_days: int) -> int:
    """Calculate how many anchor landmarks the itinerary must include."""
    # Spec:
    # - 1–2 days  → at least 1 anchor
    # - 3–5 days  → at least 2 anchors
    # - 6+ days   → at least 3 anchors
    if num_days <= 0:
        return 0
    if num_days <= 2:
        return 1
    if num_days <= 5:
        return 2
    return 3


def split_anchors(
    scored_pois: List[Dict],
    num_days: int,
    used_anchor_ids: Set[int],
) -> Tuple[List[Dict], List[Dict]]:
    """
    Partition scored POIs into:
    - anchors_reserved: top anchors (not yet used), enough for all days
    - regular:          non-anchor POIs
    Returns (anchors_reserved, regular)
    """
    needed  = required_anchors(num_days)
    anchors = [
        p for p in scored_pois
        if p.get("is_anchor_landmark") and p["id"] not in used_anchor_ids
    ]
    regular = [p for p in scored_pois if not p.get("is_anchor_landmark")]
    return anchors[:needed], regular


def assign_anchors_to_days(
    anchors: List[Dict],
    num_days: int,
) -> Dict[int, Dict]:
    """
    Distribute one anchor per day (day 1 gets the top anchor, etc.).
    Returns dict: {day_number → anchor_poi}
    """
    assignment = {}
    for i, anchor in enumerate(anchors[:num_days]):
        assignment[i + 1] = anchor
    return assignment


def validate_anchor_rules(
    days: List[Dict],
    num_days: int,
) -> List[str]:
    """
    Post-build validation of anchor inclusion rules.
    Returns a list of violation strings (empty = valid).
    """
    violations      = []
    seen_anchor_ids = set()
    days_with_anchor = 0

    for day in days:
        day_n = day.get("day_number", "?")
        day_anchors = [
            b for b in day.get("schedule", [])
            if b.get("is_anchor")
        ]
        if day_anchors:
            days_with_anchor += 1

        for b in day_anchors:
            pid = b.get("poi_id")
            if pid in seen_anchor_ids:
                violations.append(
                    f"ANCHOR_REPEAT: poi_id={pid} appears in day {day_n}"
                )
            seen_anchor_ids.add(pid)

    needed = required_anchors(num_days)
    if days_with_anchor < min(needed, len(days)):
        violations.append(
            f"INSUFFICIENT_ANCHORS: found {days_with_anchor}, need {needed}"
        )

    return violations
