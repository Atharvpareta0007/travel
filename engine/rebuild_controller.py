from __future__ import annotations

from typing import List, Dict, Any

from engine.deterministic_v2 import plan_deterministic_itinerary


class InsufficientTourismDataError(Exception):
    pass


def build_with_validation(
    *,
    destination: str,
    num_days: int,
    candidate_pois: List[Dict[str, Any]],
    candidate_restaurants: List[Dict[str, Any]],
    interest_tags: List[str],
) -> Dict[str, Any]:
    """
    Rebuild controller that guarantees:
      - Validation is always executed.
      - At most 2 rebuild attempts.
      - Never returns a weak itinerary; raises on failure.
    """
    plan = plan_deterministic_itinerary(
        destination=destination,
        num_days=num_days,
        candidate_pois=candidate_pois,
        candidate_restaurants=candidate_restaurants,
        interest_tags=interest_tags,
        version="v2",
        max_attempts=2,
    )

    if "error" in plan:
        raise InsufficientTourismDataError(plan.get("error", "INSUFFICIENT_TOURISM_DATA"))

    return plan

