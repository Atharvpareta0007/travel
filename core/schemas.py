from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Any, Dict, Union

# ═══════════════════════════════════════════════════════════════
# REQUEST MODELS (ANTIGRAVITY B2B CONTRACT v2)
# ═══════════════════════════════════════════════════════════════

class TripProfile(BaseModel):
    days: int
    traveler_type: str  # solo, couple, family, friends
    travelers_count: int = 2
    pace: str = "moderate"  # relaxed, moderate, energetic
    budget: Optional[int] = None
    interests: List[str] = []

class BackendConstraints(BaseModel):
    daily_start_time: str = "08:00"
    daily_end_time: str = "21:00"
    max_daily_minutes: int = 480

class CandidatePOI(BaseModel):
    id: int
    name: str
    category: str
    themes: List[str] = []
    duration_minutes: int = 60
    area_cluster: str = ""

class CandidateRestaurant(BaseModel):
    id: int
    name: str
    cuisine: Optional[str] = None
    category: Optional[str] = None
    area_cluster: str = ""

class CandidateHotel(BaseModel):
    id: int
    name: str
    stars: Optional[int] = None
    area_cluster: str = ""

class ReplaceTimeBlock(BaseModel):
    day: int
    start_time: str
    end_time: str

class Modification(BaseModel):
    target_day: Optional[int] = None
    instruction: Optional[str] = None
    replace_time_block: Optional[ReplaceTimeBlock] = None

class AntigravityItineraryRequest(BaseModel):
    mode: str = "generate"  # generate | redesign_day | replace_block | theme_override
    destination: str
    trip_profile: TripProfile
    backend_constraints: BackendConstraints = BackendConstraints()
    modification: Optional[Modification] = None
    candidate_pois: List[CandidatePOI] = []
    candidate_restaurants: List[CandidateRestaurant] = []
    candidate_hotels: List[CandidateHotel] = []
    current_itinerary: Optional[Dict[str, Any]] = None
    version: int = 1


# ═══════════════════════════════════════════════════════════════
# RESPONSE MODELS (REQUIRED OUTPUT FORMAT)
# — With coercion validators for LLM output tolerance
# ═══════════════════════════════════════════════════════════════

def _coerce_time(v: Any) -> str:
    """Convert integer/float/string time values to HH:MM format."""
    if isinstance(v, int):
        return f"{v:02d}:00"
    if isinstance(v, float):
        h = int(v)
        m = int((v - h) * 60)
        return f"{h:02d}:{m:02d}"
    if isinstance(v, str):
        v = v.strip()
        if v.isdigit():
            return f"{int(v):02d}:00"
        return v
    return str(v)


class TripSummary(BaseModel):
    trip_theme: str = "Exploration"
    traveler_type: str = "solo"
    pace: str = "moderate"
    total_days: int = 1

class ScheduleBlock(BaseModel):
    start_time: str
    end_time: str
    poi_id: Optional[int] = None
    activity_name: str = "Activity"
    category: str = "general"
    area_cluster: str = ""
    notes: str = ""

    @field_validator('start_time', 'end_time', mode='before')
    @classmethod
    def coerce_time(cls, v):
        return _coerce_time(v)

    @field_validator('poi_id', mode='before')
    @classmethod
    def coerce_poi_id(cls, v):
        if v is None:
            return None
        try:
            return int(v)
        except (ValueError, TypeError):
            return None

class MealEntry(BaseModel):
    time: str = "13:00"
    restaurant_id: Optional[int] = None
    name: str = "Local Restaurant"

    @field_validator('time', mode='before')
    @classmethod
    def coerce_time(cls, v):
        return _coerce_time(v)

    @field_validator('restaurant_id', mode='before')
    @classmethod
    def coerce_restaurant_id(cls, v):
        if v is None:
            return None
        try:
            return int(v)
        except (ValueError, TypeError):
            return None

class Meals(BaseModel):
    lunch: MealEntry = MealEntry(time="13:00", name="Local Restaurant")
    dinner: MealEntry = MealEntry(time="19:00", name="Local Restaurant")

class MasterDay(BaseModel):
    day_number: int = 1
    theme: str = "Exploration"
    schedule: List[ScheduleBlock] = []
    meals: Meals = Meals()
    ai_actions_available: List[str] = []

class MasterItineraryResponse(BaseModel):
    version: int = 1
    destination: str = "Unknown"
    summary: TripSummary = TripSummary()
    days: List[MasterDay] = []
    global_suggestions: List[str] = []
