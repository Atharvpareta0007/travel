import duckdb
import logging
from typing import List, Dict
from sqlalchemy.orm import Session
from models import POI, City
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from rapidfuzz import fuzz
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock Iceberg Catalog Connection for DuckDB
# In production, this would use duckdb.connect() with the iceberg extension
# INSTALL iceberg; LOAD iceberg;

class FoursquareWorker:
    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.con = duckdb.connect(database=':memory:')
        
    def fetch_iceberg_data(self, city_name: str) -> List[Dict]:
        """
        Fetches POIs from Foursquare Iceberg dataset using DuckDB.
        """
        logger.info(f"Fetching Foursquare data for {city_name}...")
        
        # Simulating external catalog access
        # queries would look like: 
        # SELECT * FROM iceberg_scan('foursquare_places') WHERE city = ? AND tags && ['tourism']
        
        # Mock data for demonstration
        return [
            {"id": "fs1", "name": "Louvre Museum", "category": "museum", "lat": 48.8606, "lon": 2.3376, "tags": ["tourism", "historic"]},
            {"id": "fs2", "name": "Eiffel Tower", "category": "viewpoint", "lat": 48.8584, "lon": 2.2945, "tags": ["tourism", "landmark"]},
            {"id": "fs3", "name": "Le Bistro", "category": "restaurant", "lat": 48.8610, "lon": 2.3370, "tags": ["dining"]}
        ]

    def score_city_quality(self, city_pois: List[Dict]) -> float:
        """
        Heuristic to score the quality/density of data for a city.
        """
        if not city_pois:
            return 0.0
        tourism_count = sum(1 for p in city_pois if "tourism" in p.get("tags", []))
        return (tourism_count / len(city_pois)) * 10.0

    def deduplicate(self, existing_pois: List[POI], new_poi_data: Dict) -> bool:
        """
        Deduplicates based on location proximity and name similarity.
        """
        threshold = 85
        for ep in existing_pois:
            # Check literal coordinate match or fuzzy name match
            dist_sq = (ep.latitude - new_poi_data['lat'])**2 + (ep.longitude - new_poi_data['lon'])**2
            if dist_sq < 0.000001: # Roughly 10 meters
                return True
            
            if fuzz.ratio(ep.name.lower(), new_poi_data['name'].lower()) > threshold:
                return True
        return False

    def bootstrap_city(self, city_id: int):
        db = self.SessionLocal()
        city = db.query(City).filter(City.id == city_id).first()
        if not city:
            logger.error("City not found")
            return

        raw_data = self.fetch_iceberg_data(city.name)
        
        # Filter for tourism
        tourism_pois = [p for p in raw_data if "tourism" in p.get("tags", [])]
        
        existing_pois = db.query(POI).filter(POI.city_id == city_id).all()
        
        new_entries = 0
        for p_data in tourism_pois:
            if not self.deduplicate(existing_pois, p_data):
                new_poi = POI(
                    city_id=city_id,
                    name=p_data['name'],
                    category=p_data['category'],
                    latitude=p_data['lat'],
                    longitude=p_data['lon'],
                    foursquare_id=p_data['id'],
                    geom=f"POINT({p_data['lon']} {p_data['lat']})"
                )
                db.add(new_poi)
                new_entries += 1
        
        db.commit()
        logger.info(f"Bootstrapped {new_entries} new POIs for {city.name}")
        db.close()

if __name__ == "__main__":
    # Example usage
    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/traveldb")
    worker = FoursquareWorker(DATABASE_URL)
    # worker.bootstrap_city(1)
