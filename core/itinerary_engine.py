import sqlite3
import math
import json
from typing import Dict, List, Any, Optional


def haversine(lat1, lon1, lat2, lon2):
    """Calculate the great circle distance between two points in km."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def _derive_area_cluster(lat: Optional[float], lon: Optional[float], category: str) -> str:
    """Derive a rough area_cluster label from coordinates or category."""
    if lat is None or lon is None:
        return category or "General"
    # Simple grid-based clustering (0.02 degree ≈ 2km cells)
    grid_lat = round(lat / 0.02) * 0.02
    grid_lon = round(lon / 0.02) * 0.02
    return f"Zone_{grid_lat:.2f}_{grid_lon:.2f}"


def _parse_themes(tags: Any) -> List[str]:
    """Parse themes list from a tags field (JSON string, list, or None)."""
    if not tags:
        return []
    if isinstance(tags, str):
        try:
            parsed = json.loads(tags)
            if isinstance(parsed, list):
                return [str(t) for t in parsed]
            if isinstance(parsed, dict):
                return list(parsed.keys())
        except (json.JSONDecodeError, TypeError):
            return [t.strip() for t in tags.split(",") if t.strip()]
    if isinstance(tags, list):
        return [str(t) for t in tags]
    return []


class ItineraryEngine:
    def __init__(self, db_path='hospitality_dataset.db'):
        self.db_path = db_path

    BBOX_REGISTRY = {
        "Jaipur": {"min_lat": 26.80, "max_lat": 27.00, "min_lon": 75.70, "max_lon": 75.90},
        "Indore": {"min_lat": 22.60, "max_lat": 22.85, "min_lon": 75.75, "max_lon": 76.00},
        "Mumbai": {"min_lat": 18.90, "max_lat": 19.30, "min_lon": 72.75, "max_lon": 73.00},
        "Delhi":  {"min_lat": 28.40, "max_lat": 28.80, "min_lon": 77.00, "max_lon": 77.30},
    }

    def fetch_data(self, city_name: str, limit_pois: int = 50, limit_restaurants: int = 30):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # POIs — fetch enrichment data
        cursor.execute("""
            SELECT 
                rowid AS id, name, category, lat, lon, tags,
                wikipedia_verified, wikipedia_summary, wikipedia_pageviews,
                serp_verified, landmark_score
            FROM pois
            WHERE city_name = ? COLLATE NOCASE
            LIMIT ?
        """, (city_name, limit_pois))
        pois = [dict(row) for row in cursor.fetchall()]

        # Restaurants
        cursor.execute("""
            SELECT rowid AS id, name, cuisine, category, lat, lon
            FROM restaurants
            WHERE city_name = ? COLLATE NOCASE
            LIMIT ?
        """, (city_name, limit_restaurants))
        restaurants = [dict(row) for row in cursor.fetchall()]

        # Hotels
        cursor.execute("""
            SELECT rowid AS id, name, category, lat, lon, tags
            FROM hotels
            WHERE city_name = ? COLLATE NOCASE
            LIMIT 5
        """, (city_name,))
        hotels = [dict(row) for row in cursor.fetchall()]

        conn.close()
        return {"pois": pois, "restaurants": restaurants, "hotels": hotels}

    def ensure_data_freshness(self, city_name: str):
        """Checks if city has data; if not, triggers Foursquare enrichment."""
        data = self.fetch_data(city_name, limit_pois=5)
        if not data["pois"]:
            print(f"Engine: No data for {city_name}. Triggering Foursquare bridge...")
            bbox = self.BBOX_REGISTRY.get(city_name.capitalize())
            if bbox:
                from sqlite_enricher import enrich_sqlite_from_foursquare
                enrich_sqlite_from_foursquare(city_name.capitalize(), bbox, self.db_path)
            else:
                print(f"Engine Warning: No BBox for {city_name}. Cannot enrich.")

    def get_candidate_pois(self, city_name: str, limit: int = 40, skip_freshness: bool = False) -> List[Dict[str, Any]]:
        """Return POIs in CandidatePOI-compatible format."""
        if not skip_freshness:
            self.ensure_data_freshness(city_name)
        data = self.fetch_data(city_name, limit_pois=limit)

        candidates = []
        for p in data.get("pois", []):
            candidates.append({
                "id": p.get("id"),
                "name": p.get("name", "Unknown"),
                "category": p.get("category", "general"),
                "themes": _parse_themes(p.get("tags")),
                "duration_minutes": 60,  # default
                "wikipedia_summary": p.get("wikipedia_summary", ""),
                "wikipedia_verified": p.get("wikipedia_verified", 0),
                "serp_verified": p.get("serp_verified", 0),
                "landmark_score": p.get("landmark_score", 0.0),
                "area_cluster": _derive_area_cluster(
                    p.get("lat"), p.get("lon"), p.get("category", "")
                ),
            })
        return candidates

    def get_candidate_restaurants(self, city_name: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Return restaurants in CandidateRestaurant-compatible format."""
        data = self.fetch_data(city_name, limit_restaurants=limit)

        candidates = []
        for r in data.get("restaurants", []):
            candidates.append({
                "id": r.get("id"),
                "name": r.get("name", "Unknown"),
                "cuisine": r.get("cuisine"),
                "category": r.get("category"),
                "area_cluster": _derive_area_cluster(
                    r.get("lat"), r.get("lon"), r.get("category", "")
                ),
            })
        return candidates

    def get_candidate_hotels(self, city_name: str) -> List[Dict[str, Any]]:
        """Return hotels in CandidateHotel-compatible format."""
        data = self.fetch_data(city_name)

        candidates = []
        for h in data.get("hotels", []):
            candidates.append({
                "id": h.get("id"),
                "name": h.get("name", "Unknown"),
                "stars": None,  # not stored in current schema
                "area_cluster": _derive_area_cluster(
                    h.get("lat"), h.get("lon"), h.get("category", "")
                ),
            })
        return candidates

    def get_available_data(self, city_name: str, limit_pois: int = 30, limit_restaurants: int = 20) -> Dict[str, Any]:
        """Legacy method — returns flat data for backward compatibility."""
        self.ensure_data_freshness(city_name)
        data = self.fetch_data(city_name, limit_pois, limit_restaurants)
        return {
            "hotels": data.get("hotels", []),
            "pois": [{
                "name": p.get("name"),
                "category": p.get("category"),
                "tags": p.get("tags")
            } for p in data.get("pois", [])],
            "restaurants": [{
                "name": r.get("name"),
                "cuisine": r.get("cuisine"),
                "category": r.get("category")
            } for r in data.get("restaurants", [])],
        }

    def generate_context(self, city_name: str, num_days: int = 3):
        """Legacy context builder."""
        data = self.fetch_data(city_name)
        return {
            "city": city_name,
            "duration": f"{num_days} days",
            "hotel": data["hotels"][0] if data["hotels"] else None,
            "available_pois": data["pois"],
            "available_restaurants": data["restaurants"],
        }
