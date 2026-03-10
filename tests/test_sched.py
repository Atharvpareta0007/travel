import time
from services.scheduler import generate_schedule
# Create dummy data for testing
attractions = [
    {"id": f"poi_{i}", "name": f"Attraction {i}", "lat": 48.85+i*0.01, "lon": 2.35+i*0.01, "category": "monument", "authority_score": 100-i, "wikipedia_score": 10 if i<5 else 0}
    for i in range(20)
]
restaurants = [
    {"id": f"rest_{i}", "name": f"Local Restaurant {i}", "lat": 48.85+i*0.005, "lon": 2.35+i*0.005, "category": "restaurant", "cuisine": "local indian"}
    for i in range(10)
]
restaurants.append({"id": "fast", "name": "McDonalds", "lat": 48.85, "lon": 2.35, "category": "restaurant"})

start = time.time()
try:
    sched = generate_schedule("Paris", attractions, restaurants, num_days=2)
    elapsed = time.time() - start
    print(f"Generated successfully in {elapsed:.2f}s")
    
    for i, day in enumerate(sched.get("days", [])):
        print(f"Day {day['day']}: {len(day['activities'])} activities")
        for a in day["activities"]:
            print(f"  {a['time']}-{a['end_time']} | {a.get('place_name')} | {a.get('type')}")
except Exception as e:
    import traceback
    traceback.print_exc()
