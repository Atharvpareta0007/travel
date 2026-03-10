import requests
import json

def test_v4_api():
    url = "http://localhost:8001/v4/itinerary"
    payload = {
        "destination": "Delhi",
        "days": 2,
        "interests": ["🏛️ Culture & Art", "🍜 Food & Dining"],
        "traveler_type": "Couple"
    }
    
    print(f"Sending request to {url}...")
    try:
        response = requests.post(url, json=payload, timeout=30)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print("Successfully received itinerary!")
            print(f"Title: {data.get('title')}")
            print(f"Days: {len(data.get('days', []))}")
            for i, day in enumerate(data.get('days', [])):
                print(f"  Day {i+1}: {day.get('title')}")
                for act in day.get('activities', []):
                    if act.get('category') == 'food':
                        print(f"    - [MEAL] {act.get('name')} ({act.get('time')})")
                    else:
                        print(f"    - {act.get('name')} ({act.get('time')})")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_v4_api()
