import sqlite3
import pandas as pd
import os
import time
import math
import argparse
from dotenv import load_dotenv
from concurrent.futures import ProcessPoolExecutor, as_completed

try:
    from pyiceberg.catalog import load_catalog
    HAS_ICEBERG = True
except ImportError:
    HAS_ICEBERG = False
    print("PyIceberg not installed. Please install it to use Iceberg API.")

def get_bbox_for_city(lat, lon, margin=0.05):
    return {
        "min_lat": lat - margin,
        "max_lat": lat + margin,
        "min_lon": lon - margin,
        "max_lon": lon + margin
    }

def init_catalog():
    token = os.getenv("FOURSQUARE_TOKEN")
    if not token:
        raise ValueError("FOURSQUARE_TOKEN not found in environment")
    catalog = load_catalog(
        "default",
        **{
            "warehouse": "places",
            "uri": "https://catalog.h3-hub.foursquare.com/iceberg",
            "token": token,
            "header.content-type": "application/vnd.api+json",
            "rest-metrics-reporting-enabled": "false",
            "s3.connect-timeout": "10",
            "s3.socket-timeout": "15",
            "http.connect-timeout": "10",
        },
    )
    return catalog

def process_city(city, table):
    """Worker function to process a single city."""
    city_name = city['name']
    lat = city['lat']
    lon = city['lon']
    bbox = get_bbox_for_city(lat, lon)
    
    # Table must be initialized per process to avoid serialization issues
    try:
        catalog = init_catalog()
        table = catalog.load_table('datasets.places_os')
    except Exception as e:
        return city_name, None, f"Init error: {str(e)}"

    try:
        scan = table.scan(
            row_filter=(
                f"latitude >= {bbox['min_lat']} AND latitude <= {bbox['max_lat']} AND "
                f"longitude >= {bbox['min_lon']} AND longitude <= {bbox['max_lon']}"
            ),
            limit=100
        )
        # Using pyarrow directly or pandas - Iceberg converts it 
        df = scan.to_pandas()
        
        if not df.empty:
            cat_col = 'main_category' if 'main_category' in df.columns else 'fsq_category_ids'
            df = df.rename(columns={
                cat_col: 'category', 
                'latitude': 'lat', 
                'longitude': 'lon'
            })
            df['category'] = df['category'].astype(str)
            df['tags'] = '{"source": "foursquare", "enriched": true}'
            
            if 'name' not in df.columns or 'category' not in df.columns:
                return city_name, 0, "Missing necessary columns"
                
            # Keep only necessary columns to minimize memory
            pois = df[['name', 'category', 'lat', 'lon', 'tags']].to_dict('records')
            return city_name, pois, "Success"
        else:
            return city_name, [], "No POIs found"
            
    except Exception as e:
        return city_name, None, str(e)

def batch_process_cities(db_path='hospitality_dataset.db', limit=None, workers=4, batch_size=50):
    load_dotenv()
    if not HAS_ICEBERG:
        return

    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = "SELECT name, lat, lon FROM cities WHERE lat IS NOT NULL AND lon IS NOT NULL AND (poi_status != 'enriched' OR poi_status IS NULL)"
    if limit is not None:
        query += f" LIMIT {limit}"
        
    cursor.execute(query)
    # Convert sqlite3.Row to standard dicts so they can be pickled by multiprocessing
    cities = [dict(row) for row in cursor.fetchall()]
    
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Found {len(cities)} cities remaining to process.")
    if not cities:
        print("Nothing left to process.")
        return

    try:
        catalog = init_catalog()
        table = catalog.load_table('datasets.places_os')
    except Exception as e:
        print(f"Failed to initialize Iceberg catalog: {e}")
        return

    total_added = 0
    total_processed = 0

    # Process in chunks to flush to DB periodically
    for i in range(0, len(cities), batch_size):
        batch = cities[i:i+batch_size]
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Processing batch {i//batch_size + 1}/{(len(cities) + batch_size - 1)//batch_size} ({len(batch)} cities)...")
        
        results = []
        with ProcessPoolExecutor(max_workers=workers) as executor:
            # We no longer pass `table` since it's initialized inside the worker
            future_to_city = {executor.submit(process_city, city, None): city for city in batch}
            for future in as_completed(future_to_city):
                city = future_to_city[future]
                try:
                    # Impose a 60-second absolute timeout per city to prevent hanging permanently
                    city_name, pois, status = future.result(timeout=60)
                except Exception as e:
                    city_name = city['name']
                    pois = []
                    status = f"Timeout or fatal error: {str(e)}"
                    print(f"\nWorker error for {city_name}: {status}")

                results.append((city_name, pois, status))

        # Write results to DB as a single transaction
        cursor.execute("BEGIN TRANSACTION")
        for city_name, pois, status in results:
            if pois is not None and isinstance(pois, list) and len(pois) > 0:
                # Insert POIs
                for p in pois:
                    try:
                        cursor.execute("""
                            INSERT OR IGNORE INTO pois (city_name, name, category, lat, lon, tags)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (city_name, p.get('name', 'Unknown'), p.get('category', 'unknown'), 
                              p.get('lat'), p.get('lon'), p.get('tags', '{}')))
                    except sqlite3.Error as e:
                        pass # Ignore individual insert errors
                
                total_added += len(pois)
            
            # Update status regardless of success/fail to avoid getting stuck on bad cities
            cursor.execute("UPDATE cities SET poi_status = 'enriched' WHERE name = ?", (city_name,))
            total_processed += 1
            
        cursor.execute("COMMIT")
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Batch complete. Added {total_added} POIs so far.")
        
    conn.close()
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Done! Added a total of {total_added} new POIs across {total_processed} cities.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Update POIs from Foursquare Iceberg')
    parser.add_argument('--workers', type=int, default=8, help='Number of concurrent workers')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of cities to process')
    args = parser.parse_args()
    
    batch_process_cities(db_path='hospitality_dataset.db', limit=args.limit, workers=args.workers)
