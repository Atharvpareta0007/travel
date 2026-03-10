from __future__ import annotations

from typing import Dict, Any, List

from engine.deterministic_v2 import validate_itinerary as _core_validate


def validate_itinerary(
    itinerary: Dict[str, Any],
    candidate_pois_by_id: Dict[int, Dict[str, Any]],
    anchor_ids: List[int],
) -> bool:
    """
    Facade for the core validation logic.

    Performs the required checks:
      1. All poi_ids exist in candidate_pois_by_id
      2. All categories in whitelist
      3. No duplicate POIs across itinerary
      4. No duplicate restaurant in same day
      5. No same lunch/dinner restaurant
      6. Anchor inclusion rule satisfied
      7. Each day >= 5 non-meal activities (4 allowed only if pool small)
      8. Each day contains at least 1 wikipedia_verified POI
    """
    return _core_validate(itinerary, candidate_pois_by_id, anchor_ids)

