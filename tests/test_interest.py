import asyncio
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
        destination="Goa",
        days=3,
        interests=["nightlife", "culture", "shopping", "food", "nature", "history"]
    )
    try:
        res = await generate_v4_itinerary(req)
        print("Success for Goa (broad)!", res.keys())
    except Exception as e:
        print("Exception caught for Goa (broad):", e)
        
    req2 = V4GenerateRequest(
        destination="Jaipur",
        days=3,
        interests=["nightlife", "culture", "shopping", "food"]
    )
    try:
        res2 = await generate_v4_itinerary(req2)
        print("Success for Jaipur!", res2.keys())
    except Exception as e:
        print("Exception caught for Jaipur:", e)

if __name__ == "__main__":
    asyncio.run(test())
