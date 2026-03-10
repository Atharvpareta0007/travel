import asyncio
import traceback
import sys
from api.main import generate_v4_itinerary
from pydantic import BaseModel
from typing import List

class V4GenerateRequest(BaseModel):
    destination: str
    days: int
    traveler_type: str = "solo"
    travel_mode: str = "walking"
    budget: str = "medium"
    interests: List[str] = []

async def test():
    req = V4GenerateRequest(
        destination="Paris",
        days=3,
        traveler_type="solo",
        travel_mode="walking",
        interests=["heritage", "adventure", "food", "nightlife"]
    )
    with open("python_log.txt", "w", encoding="utf-8") as f:
        sys.stdout = f
        sys.stderr = f
        try:
            res = await generate_v4_itinerary(req)
            print("Success!", res.keys())
        except Exception as e:
            print("EXCEPTION CAUGHT:")
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
