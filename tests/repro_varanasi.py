import requests

def test_v49_varanasi_failure():
    print("Reproducing V4.9 Varanasi Generation Failure...")
    
    url = "http://localhost:8002/v4/itinerary"
    payload = {
        "destination": "Varanasi",
        "days": 3,
        "traveler_type": "solo",
        "interests": ["heritage", "nature", "local life"]
    }
    
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code != 200:
            print(f"FAILED: Status {response.status_code}")
            print("Response:", response.text)
            return
            
        data = response.json()
        print(f"Success! Itinerary ID: {data.get('itinerary_id')}")
        
    except Exception as e:
        print(f"Error testing backend: {e}")

if __name__ == "__main__":
    test_v49_varanasi_failure()
