from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional

class ScheduleBlock(BaseModel):
    start: str
    end: str
    activity: str
    category: str
    poi_id: Optional[int] = None
    restaurant_id: Optional[int] = None

class DayBlock(BaseModel):
    day_number: int
    schedule: List[ScheduleBlock]
    meals: Dict[str, Optional[str]]
    redesign_options: List[str]

class ItinerarySchema(BaseModel):
    summary: Dict[str, Any]
    days: List[DayBlock]
    version: int
