"""
V14 Landmark Seeds — Curated city landmarks database.

Guarantees must-see landmarks appear in itineraries even if OSM
data is incomplete. The pipeline injects these after OSM fetch.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

# ── City → landmark list ──
# Each landmark has name, category, and approximate coordinates.
_LANDMARK_DB: Dict[str, List[Dict[str, Any]]] = {
    "indore": [
        {"name": "Rajwada Palace", "category": "palace", "lat": 22.7197, "lon": 75.8577, "wiki_score": 42},
        {"name": "Lal Bagh Palace", "category": "palace", "lat": 22.7133, "lon": 75.8474, "wiki_score": 38},
        {"name": "Sarafa Bazaar", "category": "market", "lat": 22.7193, "lon": 75.8565, "wiki_score": 30},
        {"name": "Chappan Dukan", "category": "market", "lat": 22.7230, "lon": 75.8810, "wiki_score": 25},
        {"name": "Central Museum Indore", "category": "museum", "lat": 22.7196, "lon": 75.8579, "wiki_score": 22},
        {"name": "Ralamandal Wildlife Sanctuary", "category": "park", "lat": 22.6560, "lon": 75.7820, "wiki_score": 20},
        {"name": "Khajrana Ganesh Temple", "category": "temple", "lat": 22.7290, "lon": 75.9100, "wiki_score": 28},
    ],
    "jaipur": [
        {"name": "Amber Fort", "category": "fort", "lat": 26.9855, "lon": 75.8513, "wiki_score": 60},
        {"name": "Hawa Mahal", "category": "monument", "lat": 26.9239, "lon": 75.8267, "wiki_score": 65},
        {"name": "City Palace Jaipur", "category": "palace", "lat": 26.9260, "lon": 75.8236, "wiki_score": 55},
        {"name": "Jantar Mantar Jaipur", "category": "monument", "lat": 26.9248, "lon": 75.8244, "wiki_score": 45},
        {"name": "Nahargarh Fort", "category": "fort", "lat": 26.9372, "lon": 75.8150, "wiki_score": 35},
        {"name": "Albert Hall Museum", "category": "museum", "lat": 26.9117, "lon": 75.8154, "wiki_score": 30},
    ],
    "delhi": [
        {"name": "Red Fort", "category": "fort", "lat": 28.6562, "lon": 77.2410, "wiki_score": 80},
        {"name": "Qutub Minar", "category": "monument", "lat": 28.5245, "lon": 77.1855, "wiki_score": 75},
        {"name": "India Gate", "category": "monument", "lat": 28.6129, "lon": 77.2295, "wiki_score": 70},
        {"name": "Humayun Tomb", "category": "monument", "lat": 28.5933, "lon": 77.2507, "wiki_score": 50},
        {"name": "Lotus Temple", "category": "temple", "lat": 28.5535, "lon": 77.2588, "wiki_score": 45},
        {"name": "Chandni Chowk", "category": "market", "lat": 28.6506, "lon": 77.2334, "wiki_score": 30},
    ],
    "mumbai": [
        {"name": "Gateway of India", "category": "monument", "lat": 18.9220, "lon": 72.8347, "wiki_score": 72},
        {"name": "Chhatrapati Shivaji Terminus", "category": "monument", "lat": 18.9401, "lon": 72.8355, "wiki_score": 50},
        {"name": "Marine Drive", "category": "viewpoint", "lat": 18.9432, "lon": 72.8234, "wiki_score": 45},
        {"name": "Elephanta Caves", "category": "monument", "lat": 18.9633, "lon": 72.9315, "wiki_score": 48},
        {"name": "Juhu Beach", "category": "attraction", "lat": 19.0988, "lon": 72.8266, "wiki_score": 30},
    ],
    "varanasi": [
        {"name": "Dashashwamedh Ghat", "category": "monument", "lat": 25.3109, "lon": 83.0107, "wiki_score": 45},
        {"name": "Kashi Vishwanath Temple", "category": "temple", "lat": 25.3109, "lon": 83.0107, "wiki_score": 50},
        {"name": "Sarnath", "category": "monument", "lat": 25.3814, "lon": 83.0228, "wiki_score": 40},
        {"name": "Assi Ghat", "category": "monument", "lat": 25.2871, "lon": 83.0007, "wiki_score": 25},
        {"name": "Ramnagar Fort", "category": "fort", "lat": 25.2876, "lon": 83.0330, "wiki_score": 22},
    ],
    "goa": [
        {"name": "Basilica of Bom Jesus", "category": "monument", "lat": 15.5009, "lon": 73.9116, "wiki_score": 42},
        {"name": "Aguada Fort", "category": "fort", "lat": 15.4924, "lon": 73.7735, "wiki_score": 38},
        {"name": "Calangute Beach", "category": "attraction", "lat": 15.5439, "lon": 73.7553, "wiki_score": 30},
        {"name": "Dudhsagar Falls", "category": "waterfall", "lat": 15.3144, "lon": 74.3143, "wiki_score": 32},
    ],
    "hyderabad": [
        {"name": "Charminar", "category": "monument", "lat": 17.3616, "lon": 78.4747, "wiki_score": 55},
        {"name": "Golconda Fort", "category": "fort", "lat": 17.3833, "lon": 78.4011, "wiki_score": 48},
        {"name": "Hussain Sagar Lake", "category": "attraction", "lat": 17.4239, "lon": 78.4738, "wiki_score": 25},
        {"name": "Salar Jung Museum", "category": "museum", "lat": 17.3714, "lon": 78.4804, "wiki_score": 35},
    ],
    "kolkata": [
        {"name": "Victoria Memorial", "category": "monument", "lat": 22.5448, "lon": 88.3426, "wiki_score": 55},
        {"name": "Howrah Bridge", "category": "monument", "lat": 22.5851, "lon": 88.3468, "wiki_score": 40},
        {"name": "Indian Museum", "category": "museum", "lat": 22.5580, "lon": 88.3510, "wiki_score": 35},
        {"name": "Dakshineswar Kali Temple", "category": "temple", "lat": 22.6548, "lon": 88.3574, "wiki_score": 30},
    ],
}


def get_landmarks(city_name: str) -> List[Dict[str, Any]]:
    """
    Get curated landmarks for a city.

    Returns empty list if city not in database.
    """
    key = city_name.lower().strip()
    landmarks = _LANDMARK_DB.get(key, [])
    if landmarks:
        logger.info(f"[LANDMARK_SEEDS] Found {len(landmarks)} curated landmarks for {city_name}")
    return [lm.copy() for lm in landmarks]


def inject_missing_landmarks(
    pois: List[Dict],
    city_name: str,
) -> List[Dict]:
    """
    Inject curated landmarks that are missing from the POI list.

    Compares by normalized name. Injected landmarks get a boost flag.
    """
    landmarks = get_landmarks(city_name)
    if not landmarks:
        return pois

    existing_names = {p["name"].lower().strip() for p in pois if p.get("name")}

    injected = 0
    for lm in landmarks:
        lm_name_lower = lm["name"].lower().strip()
        if lm_name_lower not in existing_names:
            lm["_landmark_injected"] = True
            lm["semantic_score"] = 0.8  # High default relevance
            lm.setdefault("osm_tags", {})
            pois.insert(0, lm)  # Prepend for priority
            existing_names.add(lm_name_lower)
            injected += 1

    if injected:
        logger.info(f"[LANDMARK_SEEDS] Injected {injected} missing landmarks for {city_name}")

    return pois
