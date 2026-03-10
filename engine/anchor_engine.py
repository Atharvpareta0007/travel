from __future__ import annotations

from typing import List, Dict, Any, Set, Dict as TDict


def select_anchors(pois: List[Dict[str, Any]], trip_days: int) -> List[Dict[str, Any]]:
    """
    Select anchor POIs for a city and trip length.

    Steps:
      1. Sort POIs by wikipedia_pageviews desc.
      2. Take top 5 as anchor candidates.
      3. For trip_days:
           - 1–2 days → 1 anchor
           - 3–5 days → 2 anchors
           - 6+ days  → 3 anchors
      4. Return top `required` anchors (no assignment to days yet).
    """
    sorted_pois = sorted(
        pois,
        key=lambda p: (-(p.get("wikipedia_pageviews") or 0), p.get("id") or 0),
    )
    candidates = sorted_pois[:5]

    if trip_days <= 2:
        required = 1
    elif trip_days <= 5:
        required = 2
    else:
        required = 3

    return candidates[:required]


def assign_anchors_to_days(trip_days: int, anchors: List[Dict[str, Any]]) -> TDict[int, int]:
    """
    Deterministically assign one anchor per required day.
    Ensures:
      - No repeats across days.
      - Anchors used in earliest days first.
    Returns:
      {day_number: anchor_poi_id}
    """
    mapping: TDict[int, int] = {}
    for idx, anchor in enumerate(anchors):
        if idx >= trip_days:
            break
        if "id" not in anchor:
            continue
        mapping[idx + 1] = anchor["id"]
    return mapping

