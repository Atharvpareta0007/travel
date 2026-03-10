# ═══════════════════════════════════════════════════════════════
# Intent Parser — Structured request parsing + validation
# ═══════════════════════════════════════════════════════════════

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class TripIntent:
    destination: str
    days: int
    traveler_type: str      # solo | couple | family | friends
    pace: str               # relaxed | moderate | energetic
    interests: List[str]
    travelers_count: int = 2
    budget: Optional[int] = None
    # Modification fields
    mode: str = "generate"  # generate | redesign_day | replace_block | theme_override
    target_day: Optional[int] = None
    instruction: Optional[str] = None
    replace_start: Optional[str] = None
    replace_end: Optional[str] = None
    # State
    current_itinerary: Optional[Dict[str, Any]] = None
    version: int = 1
    used_poi_ids: List[int] = field(default_factory=list)


def parse_intent(payload: dict) -> TripIntent:
    """
    Parse raw API request dict into a validated TripIntent.
    Raises ValueError on invalid input.
    """
    destination = (payload.get("city_name") or payload.get("destination", "")).strip()
    if not destination:
        raise ValueError("destination/city_name is required")

    days = int(payload.get("num_days", payload.get("days", 2)))
    if days < 1 or days > 14:
        raise ValueError("days must be between 1 and 14")

    traveler_type = payload.get("traveler_type", "solo").lower().strip()
    if traveler_type not in ("solo", "couple", "family", "friends"):
        traveler_type = "solo"

    pace = payload.get("pace", "moderate").lower().strip()
    if pace not in ("relaxed", "moderate", "energetic"):
        pace = "moderate"

    interests_raw = payload.get("interests", [])
    if isinstance(interests_raw, str):
        interests = [i.strip() for i in interests_raw.split(",") if i.strip()]
    else:
        interests = [str(i).strip() for i in interests_raw if i]

    # Modification
    mode = payload.get("mode", "generate")
    modification = payload.get("modification") or {}
    target_day = modification.get("target_day") or payload.get("target_day")
    instruction = modification.get("instruction") or payload.get("instruction")
    rtb = modification.get("replace_time_block") or {}

    # Extract used POI IDs from current itinerary
    used_poi_ids = []
    current = payload.get("current_itinerary")
    if current and isinstance(current, dict):
        for day in current.get("days", []):
            for block in day.get("schedule", []):
                pid = block.get("poi_id")
                if pid is not None:
                    used_poi_ids.append(int(pid))

    return TripIntent(
        destination=destination,
        days=days,
        traveler_type=traveler_type,
        pace=pace,
        interests=interests,
        travelers_count=int(payload.get("travelers_count", 2)),
        budget=payload.get("budget"),
        mode=mode,
        target_day=int(target_day) if target_day else None,
        instruction=instruction,
        replace_start=rtb.get("start_time"),
        replace_end=rtb.get("end_time"),
        current_itinerary=current,
        version=int(payload.get("version", 1)),
        used_poi_ids=used_poi_ids,
    )
