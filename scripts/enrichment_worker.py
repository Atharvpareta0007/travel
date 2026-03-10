import os
import duckdb
import psycopg2
from pyiceberg.catalog import load_catalog
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

class EnrichmentWorker:
    def __init__(self, db_config=None):
        self.db_config = db_config or {
            "dbname": "travel_ai",
            "user": "postgres",
            "password": "password",
            "host": "localhost",
            "port": "5432"
        }
        self.catalog = self._init_catalog()
    def _init_catalog(self):
        """Initialize PyIceberg catalog for Foursquare."""
        token = os.getenv("FOURSQUARE_TOKEN")
        if not token:
            raise ValueError("FOURSQUARE_TOKEN not found in environment")
            
        return load_catalog("default", **{
            "warehouse": "places",
            "uri": "https://catalog.h3-hub.foursquare.com/iceberg",
            "token": token,
            "header.content-type": "application/vnd.api+json",
            "rest-metrics-reporting-enabled": "false",
        })

    def run_enrichment(self, city_name, bbox):
        """
        Main entry point for city enrichment using official PyIceberg config.
        """
        print(f"Starting enrichment for {city_name} via PyIceberg...")
        
        # 1. Load Iceberg Table
        table = self.catalog.load_table("datasets.places_os")
        
        # 2. Filter using PyIceberg Scan
        scan = table.scan(
            row_filter=(
                f"latitude >= {bbox['min_lat']} AND latitude <= {bbox['max_lat']} AND "
                f"longitude >= {bbox['min_lon']} AND longitude <= {bbox['max_lon']}"
            )
        )
        
        # 3. Process with DuckDB
        con = duckdb.connect()
        con.register("fsq_raw", scan.to_arrow())
        
        enriched_df = con.execute("""
            SELECT 
                fsq_place_id as foursquare_id,
                name,
                fsq_category_labels[1] as main_category,
                latitude,
                longitude,
                rating,
                popularity
            FROM fsq_raw
        """).df()
        
        print(f"Fetched {len(enriched_df)} potential POIs. Normalizing...")
        
        # 4. Upsert to PostGIS
        self._upsert_to_db(enriched_df)
        print(f"Enrichment for {city_name} completed.")

    def _upsert_to_db(self, df):
        """Perform bulk upsert into PostGIS."""
        # Note: In production, use psycopg2.extras.execute_values for performance
        try:
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor()
            
            for index, row in df.iterrows():
                # Simple category mapping
                internal_cat = self._map_category(row['main_category'])
                
                cursor.execute("""
                    INSERT INTO pois (foursquare_id, name, category, geom, rating, popularity)
                    VALUES (%s, %s, %s, ST_SetSRID(ST_Point(%s, %s), 4326), %s, %s)
                    ON CONFLICT (foursquare_id) DO UPDATE SET
                        rating = EXCLUDED.rating,
                        popularity = EXCLUDED.popularity,
                        last_enriched_at = NOW();
                """, (
                    row['foursquare_id'], 
                    row['name'], 
                    internal_cat,
                    row['longitude'], 
                    row['latitude'], 
                    row['rating'], 
                    row['popularity']
                ))
            
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"Database error during upsert: {e}")

    def _map_category(self, fsq_cat):
        mapping = {
            'Museum': 'sightseeing',
            'Historical Site': 'history',
            'Park': 'recreation',
            'Zoo': 'recreation',
            'Restaurant': 'dining',
            'Cafe': 'dining'
        }
        return mapping.get(fsq_cat, 'other')

if __name__ == "__main__":
    # Example usage for Jaipur bounding box
    worker = EnrichmentWorker()
    jaipur_bbox = {
        "min_lat": 26.8, "max_lat": 27.0,
        "min_lon": 75.7, "max_lon": 75.9
    }
    # worker.run_enrichment("Jaipur", jaipur_bbox)
