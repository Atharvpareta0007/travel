from services.scheduler import generate_schedule
import json

def reproduce():
    # Mock data similar to what Accra might have
    pois = [
        {"name": "Osu Castle", "lat": 5.546, "lon": -0.182, "category": "fort", "is_core": True, "authority_score": 90},
        {"name": "Makola Market", "lat": 5.548, "lon": -0.207, "category": "market", "is_core": False, "interest_biased": True, "authority_score": 85},
        {"name": "Kwame Nkrumah Memorial", "lat": 5.544, "lon": -0.203, "category": "monument", "is_core": True, "authority_score": 88},
        {"name": "Independence Square", "lat": 5.549, "lon": -0.192, "category": "monument", "is_core": True, "authority_score": 80},
        {"name": "National Museum", "lat": 5.560, "lon": -0.205, "category": "museum", "is_core": True, "authority_score": 82},
        {"name": "Jamestown Lighthouse", "lat": 5.539, "lon": -0.211, "category": "viewpoint", "is_core": False, "authority_score": 75},
        {"name": "W.E.B. DuBois Centre", "lat": 5.578, "lon": -0.174, "category": "museum", "is_core": False, "authority_score": 70},
    ]
    
    # Mock restaurants
    restaurants = [
        {"name": "Buka Restaurant", "lat": 5.565, "lon": -0.185, "id": 1},
        {"name": "Chez Clarisse", "lat": 5.568, "lon": -0.188, "id": 2},
    ]
    
    try:
        print("Starting generate_schedule...")
        res = generate_schedule(
            city="Accra",
            attractions=pois,
            restaurants=restaurants,
            num_days=1,
            interests=["Shopping"]
        )
        print("Success!")
        print(json.dumps(res, indent=2))
    except Exception as e:
        import traceback
        print("Error caught:")
        traceback.print_exc()

if __name__ == "__main__":
    reproduce()
