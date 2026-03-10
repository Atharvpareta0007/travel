import asyncio
import json
import sys
import os

# Add root to path
sys.path.append(os.getcwd())

from services.pipeline_v14 import generate_itinerary_v14
from engine.llm_enhancer import EntityLockedLLMWrapper

async def comparison_test():
    city = "Varanasi"
    print(f"Comparing V14 vs V2 for {city}...")
    
    # 1. Generate V14 (Template)
    print("\n[V14] Generating...")
    try:
        v14_itin = await generate_itinerary_v14(destination=city, days=1)
        # Simplify for comparison
        v14_sample = v14_itin["days"][0]["activities"][0]
        print(f"V14 Head: {v14_sample['name']}")
        print(f"V14 Desc: {v14_sample['description']}")
    except Exception as e:
        print(f"V14 Failed: {e}")
        v14_itin = None

    # 2. Generate V2 (LLM-Enhanced) logic
    # V2 usually works on a deterministic plan, let's try to simulate the enhancement
    print("\n[V2] Generating Enhancement...")
    try:
        from engine.planner import plan_itinerary_v3
        v3_plan = plan_itinerary_v3(user_input=city, num_days=1)
        
        enhancer = EntityLockedLLMWrapper(db_path="hospitality_dataset.db")
        enhanced_day = enhancer.enhance_day(
            day=v3_plan["days"][0],
            destination=city,
            traveler_type="solo",
            interests=["heritage"]
        )
        
        v2_sample = enhanced_day["schedule"][0]
        print(f"V2 Head: {v2_sample['activity_name']}")
        print(f"V2 Desc: {v2_sample['description']}")
    except Exception as e:
        print(f"V2 Failed: {e}")

if __name__ == "__main__":
    asyncio.run(comparison_test())
