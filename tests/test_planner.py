import sys
import logging
logging.basicConfig(level=logging.INFO)

import os
# ensure we are in trvaelbot root
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from engine.planner import plan_itinerary_v3

def test():
    # Attempting to generate an itinerary
    print("Testing plan_itinerary_v3 for Paris (or whichever location is failing)...")
    res = plan_itinerary_v3(
        user_input="Paris",
        num_days=3,
        interests=["heritage"],
        traveler_type="solo",
        pace="moderate",
    )
    print("Result:", res)

if __name__ == "__main__":
    test()
