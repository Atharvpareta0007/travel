"""
V9.6 Global Landmark Index with Fuzzy Matching
Uses rapidfuzz for better landmark detection across languages and naming variations.
"""

from typing import List, Dict
import json
import os

# Try to import rapidfuzz, fallback to thefuzz if not available
try:
    from rapidfuzz import fuzz
    print("Using rapidfuzz for landmark matching")
except ImportError:
    try:
        from thefuzz import fuzz
        print("⚠️ rapidfuzz not available, using thefuzz")
    except ImportError:
        print("❌ Neither rapidfuzz nor thefuzz available, landmark matching disabled")
        fuzz = None

# Global landmark database with multilingual variations
GLOBAL_LANDMARKS = {
    "eiffel_tower": {
        "names": ["eiffel tower", "tour eiffel", "eiffelturm", "torre eiffel"],
        "pageviews": 2500000,
        "boost": 120,
        "location": "paris"
    },
    "louvre_museum": {
        "names": ["louvre", "musée du louvre", "louvre museum", "museo del louvre"],
        "pageviews": 2000000,
        "boost": 100,
        "location": "paris"
    },
    "notre_dame": {
        "names": ["notre-dame", "cathédrale notre-dame de paris", "notre dame cathedral"],
        "pageviews": 1800000,
        "boost": 90,
        "location": "paris"
    },
    "taj_mahal": {
        "names": ["taj mahal", "ताज महल", "تاج محل"],
        "pageviews": 1500000,
        "boost": 120,
        "location": "agra"
    },
    "colosseum": {
        "names": ["colosseum", "colosseo", "coliseo"],
        "pageviews": 1400000,
        "boost": 110,
        "location": "rome"
    },
    "statue_of_liberty": {
        "names": ["statue of liberty", "liberty enlightening the world", "statue de la liberté"],
        "pageviews": 1200000,
        "boost": 100,
        "location": "new york"
    },
    "machu_picchu": {
        "names": ["machu picchu", "machupicchu"],
        "pageviews": 1000000,
        "boost": 95,
        "location": "peru"
    },
    "great_wall": {
        "names": ["great wall of china", "great wall", "万里长城"],
        "pageviews": 900000,
        "boost": 85,
        "location": "china"
    },
    "petra": {
        "names": ["petra", "البتراء"],
        "pageviews": 800000,
        "boost": 80,
        "location": "jordan"
    },
    "angkor_wat": {
        "names": ["angkor wat", "អង្គរវត្ត"],
        "pageviews": 750000,
        "boost": 75,
        "location": "cambodia"
    },
    "sydney_opera_house": {
        "names": ["sydney opera house", "opera house"],
        "pageviews": 700000,
        "boost": 70,
        "location": "sydney"
    },
    "golden_gate_bridge": {
        "names": ["golden gate bridge", "golden gate"],
        "pageviews": 650000,
        "boost": 65,
        "location": "san francisco"
    },
    "big_ben": {
        "names": ["big ben", "elizabeth tower", "clock tower"],
        "pageviews": 600000,
        "boost": 60,
        "location": "london"
    },
    "burj_khalifa": {
        "names": ["burj khalifa", "برج خليفة"],
        "pageviews": 550000,
        "boost": 85,
        "location": "dubai"
    },
    "sagrada_familia": {
        "names": ["sagrada família", "sagrada familia", "temple expiatori de la sagrada família"],
        "pageviews": 500000,
        "boost": 75,
        "location": "barcelona"
    }
}

def fuzzy_match_landmark(poi_name: str, landmark_names: List[str], threshold: int = 85) -> tuple:
    """
    Fuzzy match POI name against landmark name variations.
    Returns (best_score, best_match_name)
    """
    if not fuzz:
        return (0, "")
    
    poi_lower = poi_name.lower()
    best_score = 0
    best_match = ""
    
    for landmark_name in landmark_names:
        landmark_lower = landmark_name.lower()
        
        # Try different fuzzy matching methods
        scores = [
            fuzz.partial_ratio(poi_lower, landmark_lower),
            fuzz.token_sort_ratio(poi_lower, landmark_lower),
            fuzz.token_set_ratio(poi_lower, landmark_lower)
        ]
        
        max_score = max(scores)
        
        if max_score > best_score:
            best_score = max_score
            best_match = landmark_name
    
    return (best_score, best_match)

def apply_global_landmarks_v96(pois: List[Dict]) -> List[Dict]:
    """
    V9.6: Apply global landmark detection with fuzzy matching.
    """
    
    if not pois or not fuzz:
        return pois
    
    print(f"🌍 GLOBAL LANDMARK INDEX V9.6")
    print(f"Input count: {len(pois)}")
    
    landmarks_found = 0
    
    for poi in pois:
        poi_name = poi.get("name", "")
        if not poi_name:
            continue
        
        best_landmark = None
        best_score = 0
        
        # Check against all landmarks
        for landmark_id, landmark_data in GLOBAL_LANDMARKS.items():
            score, match_name = fuzzy_match_landmark(
                poi_name, 
                landmark_data["names"], 
                threshold=80  # Slightly lower threshold for better coverage
            )
            
            if score > best_score and score >= 80:  # Minimum threshold
                best_score = score
                best_landmark = landmark_id
        
        # Apply landmark boost if found
        if best_landmark:
            landmark_data = GLOBAL_LANDMARKS[best_landmark]
            poi["authority_score"] = poi.get("authority_score", 0) + landmark_data["boost"]
            poi["is_global_landmark"] = True
            poi["landmark_id"] = best_landmark
            poi["landmatch_score"] = best_score
            landmarks_found += 1
            
            print(f"  ✨ {poi_name} → {best_landmark} (score: {best_score})")
        else:
            poi["is_global_landmark"] = False
    
    # Sort by authority score after landmark boosting
    pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
    
    print(f"Promoted count: {landmarks_found}")
    print(f"Output count: {len(pois)}")
    print(f"==========================")
    
    return pois

def get_landmark_stats() -> Dict:
    """Get statistics about the landmark database."""
    
    return {
        "total_landmarks": len(GLOBAL_LANDMARKS),
        "total_name_variations": sum(len(data["names"]) for data in GLOBAL_LANDMARKS.values()),
        "average_boost": sum(data["boost"] for data in GLOBAL_LANDMARKS.values()) / len(GLOBAL_LANDMARKS),
        "fuzz_library": "rapidfuzz" if fuzz else "none"
    }

def test_landmark_matching():
    """Test landmark matching with various name formats."""
    
    test_names = [
        "Eiffel Tower",
        "Tour Eiffel", 
        "Louvre Museum",
        "Musée du Louvre",
        "Taj Mahal",
        "Colosseum",
        "Colosseo",
        "Big Ben",
        "Statue of Liberty",
        "Burj Khalifa"
    ]
    
    print("🧪 TESTING LANDMARK MATCHING")
    print("=" * 40)
    
    for name in test_names:
        best_landmark = None
        best_score = 0
        
        for landmark_id, landmark_data in GLOBAL_LANDMARKS.items():
            score, match_name = fuzzy_match_landmark(name, landmark_data["names"])
            
            if score > best_score:
                best_score = score
                best_landmark = landmark_id
        
        status = "✅" if best_score >= 80 else "❌"
        print(f"{status} {name} → {best_landmark or 'None'} ({best_score})")
    
    print("=" * 40)
