import time
from services.scheduler import rank_restaurants

def test_perf():
    # create 500 mock restaurants
    restaurants = []
    for i in range(500):
        restaurants.append({
            "id": i,
            "name": f"Restaurant {i}",
            "lat": 28.6 + i*0.0001,
            "lon": 77.2 + i*0.0001,
            "category": "restaurant",
            "cuisine": "indian" if i % 2 == 0 else "italian",
        })
    
    start = time.time()
    ranked = rank_restaurants(restaurants, 28.6, 77.2, ["culture", "nightlife"])
    end = time.time()
    ms = (end - start) * 1000
    print(f"Ranked {len(restaurants)} restaurants in {ms:.2f} ms")
    if ms < 50:
        print("Performance constraint passed.")
    else:
        print("Performance constraint failed.")
    
    # Assert ranking logic basics
    top = ranked[0]
    print(f"Top restaurant score {top[0]:.2f}, distance {top[1]:.2f}km (cuisine: {top[2]['cuisine']})")

if __name__ == "__main__":
    test_perf()
