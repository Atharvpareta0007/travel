from fastapi.testclient import TestClient
from api_service import app
import json

def test_api_repro():
    client = TestClient(app)
    payload = {
        "destination": "Accra",
        "days": 2,
        "interests": ["Shopping", "Culture"],
        "traveler_type": "Solo"
    }
    
    print("Sending POST request to /v4/itinerary...")
    response = client.post("/v4/itinerary", json=payload)
    
    print(f"Status Code: {response.status_code}")
    if response.status_code == 500:
        print("500 Internal Server Error detected.")
    else:
        print(json.dumps(response.json(), indent=2))

if __name__ == "__main__":
    test_api_repro()
