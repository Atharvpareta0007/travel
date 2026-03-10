import sys
import os
import json

# Add project root to path
sys.path.append(os.getcwd())
sys.path.append(os.path.join(os.getcwd(), 'engine'))

from engine.planner import plan_itinerary_v3
import logging

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger()

def run_tests():
    test_cases = [
        {"input": "Maharashtra", "days": 5, "label": "Test 1: Maharashtra (State)"},
        {"input": "Japan", "days": 7, "label": "Test 2: Japan (Country)"},
        {"input": "Rajasthan", "days": 6, "label": "Test 3: Rajasthan (State)"},
        {"input": "Unknown Place 123", "days": 3, "label": "Test 4: Unknown Destination"},
    ]

    for tc in test_cases:
        print(f"\n{'='*60}")
        print(f"RUNNING {tc['label']} - {tc['input']}")
        print(f"{'='*60}")
        
        result = plan_itinerary_v3(
            user_input=tc['input'],
            num_days=tc['days'],
            interests=["culture", "nature"],
            traveler_type="friends"
        )
        
        if "error" in result:
            print(f"RESULT: Error - {result['error']}")
            continue
            
        print(f"DESTINATION: {result['destination']} ({result['destination_type']})")
        print(f"VERSION: {result['version']}")
        print(f"TOTAL DAYS: {len(result['days'])}")
        
        # Check city distribution
        city_counts = {}
        for day in result['days']:
            city = day.get('city', 'Unknown')
            city_counts[city] = city_counts.get(city, 0) + 1
        
        print(f"CITY DISTRIBUTION: {city_counts}")
        
        # Sample check
        if result['days']:
            first_day = result['days'][0]
            print(f"Day 1 ({first_day['city']}): {len(first_day['schedule'])} items")

def benchmark():
    import time
    start = time.time()
    plan_itinerary_v3("Maharashtra", 5, ["culture"], "friends")
    end = time.time()
    print(f"\nPLANNING TIME: {(end - start) * 1000:.2f}ms")

if __name__ == "__main__":
    run_tests()
    benchmark()
