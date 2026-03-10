import requests
import json

def verify():
    url = "http://localhost:8001/v4/itinerary"
    payload = {
        "destination": "Accra",
        "days": 1,
        "interests": ["Shopping", "Culture"]
    }
    
    r = requests.post(url, json=payload)
    if r.status_code == 200:
        data = r.json()
        print(f"\nTrip Title: {data.get('title')}")
        for day in data.get('days', []):
            print(f"\n{day.get('title')}")
            for act in day.get('activities', []):
                print(f" - {act.get('time')}: {act.get('name')} ({act.get('category')})")
    else:
        print(f"Error {r.status_code}: {r.text}")

if __name__ == "__main__":
    verify()
