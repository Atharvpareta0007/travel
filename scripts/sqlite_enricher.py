import sqlite3
import pandas as pd
from enrichment_worker import EnrichmentWorker

def enrich_sqlite_from_foursquare(city_name, bbox, sqlite_db='hospitality_dataset.db'):
    """
    Local Bridge: Fetches data from Foursquare Iceberg and injects it into the local SQLite DB.
    This allows testing the new data source within the existing prototype.
    """
    print(f"Bridges: Enriching {sqlite_db} for {city_name} from Foursquare...")
    
    # 1. Initialize the Worker (Production Logic)
    worker = EnrichmentWorker()
    
    # 2. Fetch data (this uses PyIceberg as designed)
    try:
        from pyiceberg.catalog import load_catalog
        import os
        from dotenv import load_dotenv
        load_dotenv()
        
        token = os.getenv("FOURSQUARE_TOKEN")
        catalog = load_catalog(
            "default",
            **{
                "warehouse": "places",
                "uri": "https://catalog.h3-hub.foursquare.com/iceberg",
                "token": token,
                "header.content-type": "application/vnd.api+json",
                "rest-metrics-reporting-enabled": "false",
            },
        )
        
        table = catalog.load_table('datasets.places_os')
        scan = table.scan(
            row_filter=(
                f"latitude >= {bbox['min_lat']} AND latitude <= {bbox['max_lat']} AND "
                f"longitude >= {bbox['min_lon']} AND longitude <= {bbox['max_lon']}"
            ),
            limit=50
        )
        
        df = scan.to_pandas()
        print(f"DEBUG: Dataframe Columns: {df.columns.tolist()}")
        
        # Mapping logic based on observed columns
        if not df.empty:
            # We use 'fsq_category_ids' if 'main_category' is missing
            cat_col = 'main_category' if 'main_category' in df.columns else 'fsq_category_ids'
            
            # Simple rename mapping
            df = df.rename(columns={
                cat_col: 'category', 
                'latitude': 'lat', 
                'longitude': 'lon'
            })
            
            # Ensure 'category' is a string (fsq_category_ids might be a list or numeric)
            df['category'] = df['category'].astype(str)
            df['tags'] = '{"source": "foursquare", "enriched": true}'
        
        if df.empty:
            print("No new POIs found for this area.")
            return

        # 3. Inject into SQLite (Prototype DB)
        conn = sqlite3.connect(sqlite_db)
        cursor = conn.cursor()
        
        for _, row in df.iterrows():
            cursor.execute("""
                INSERT OR IGNORE INTO pois (city_name, name, category, lat, lon, tags)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (city_name, row['name'], row['category'], row['lat'], row['lon'], row['tags']))
            
        conn.commit()
        added_count = conn.total_changes
        conn.close()
        
        print(f"Successfully injected {added_count} Foursquare POIs into {sqlite_db} for {city_name}.")

    except Exception as e:
        print(f"Enrichment Bridge Failed: {e}")

if __name__ == "__main__":
    # Example: Enrich Jaipur in the local SQLite DB
    jaipur_bbox = {
        "min_lat": 26.88, "max_lat": 26.95,
        "min_lon": 75.78, "max_lon": 75.85
    }
    enrich_sqlite_from_foursquare("Jaipur", jaipur_bbox)
