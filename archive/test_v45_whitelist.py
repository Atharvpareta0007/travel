import requests
import json

def test_v45_whitelist():
    url = "http://localhost:8001/v4/itinerary"
    # Delhi is prone to statue/chowk noise
    payload = {
        "destination": "Delhi",
        "days": 1,
        "interests": ["🏛️ Culture & Art"],
        "traveler_type": "Solo"
    }
    
    print(f"Sending request to {url} for V4.5 Whitelist test...")
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print("\nV4.5 Filtering Results:")
            for day in data.get('days', []):
                for act in day.get('activities', []):
                    if not act.get('is_meal'):
                        print(f"  - {act.get('name')} (Category: {act.get('category')})")
            
            print("\nCheck backend terminal for V4.5 Whitelist Diagnostics printout.")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_v45_whitelist()
