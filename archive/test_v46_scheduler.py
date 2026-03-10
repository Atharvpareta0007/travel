import requests
import json

def test_v46_composition():
    url = "http://localhost:8001/v4/itinerary"
    # Testing for 2 days to see composition and meals
    payload = {
        "destination": "Accra",
        "days": 2,
        "interests": ["🏛️ Culture & Art", "🛍️ Shopping & Markets"],
        "traveler_type": "Solo"
    }
    
    print(f"Sending request to {url} for V4.6 Composition test...")
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            for day in data.get('days', []):
                print(f"\nDay {day['day']} Activities:")
                acts = day.get('activities', [])
                for i, act in enumerate(acts):
                    style = "Meal" if act.get('is_meal') else act.get('category', 'attraction')
                    print(f"  Slot {i+1}: {act.get('name')} ({style})")
                
                # Check for Lunch (typically 12 PM or 1 PM)
                lunch_present = any(a.get('is_meal') and any(t in a.get('time') for t in ['12:', '01:', '13:']) for a in acts)
                # Check for Dinner (last)
                dinner_present = acts[-1].get('is_meal') if acts else False
                
                print(f"  > Lunch Present: {lunch_present}")
                print(f"  > Dinner Present: {dinner_present}")
                
            print("\nCheck backend terminal for V4.6 Composition Diagnostics printout.")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_v46_composition()
