import sqlite3
import pandas as pd
import os
import time
import argparse
from dotenv import load_dotenv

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
        },
    )
    return catalog

def get_remaining_cities(db_path, limit=None):
    try:
        conn = sqlite3.connect(db_path, timeout=60.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        query = "SELECT name, lat, lon FROM cities WHERE lat IS NOT NULL AND lon IS NOT NULL AND (poi_status != 'enriched' OR poi_status IS NULL)"
        if limit is not None:
            query += f" LIMIT {limit}"
        cursor.execute(query)
        cities = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return cities
    except Exception as e:
        print(f"Error reading from {db_path}: {e}")
        return []

def init_output_db(out_path):
    conn = sqlite3.connect(out_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pois (
            city_name TEXT,
            name TEXT,
            category TEXT,
            lat REAL,
            lon REAL,
            tags TEXT,
            UNIQUE(city_name, name, lat, lon)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enriched_cities (
            name TEXT PRIMARY KEY
        )
    """)
    conn.commit()
    conn.close()

def batch_process_cities(db_path='hospitality_dataset.db', out_path='pois_output.db', limit=None, batch_size=50):
    load_dotenv()
    if not HAS_ICEBERG:
        return

    cities = get_remaining_cities(db_path, limit)
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Found {len(cities)} cities remaining to process.")
    
    if not cities:
        print("Nothing left to process.")
        return

    init_output_db(out_path)

    try:
        catalog = init_catalog()
        table = catalog.load_table('datasets.places_os')
    except Exception as e:
        print(f"Failed to initialize Iceberg catalog: {e}")
        return

    total_added = 0
    total_processed = 0

    for i in range(0, len(cities), batch_size):
        batch = cities[i:i+batch_size]
        print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Fetching data for batch {i//batch_size + 1}/{(len(cities) + batch_size - 1)//batch_size} ({len(batch)} cities)...")
        
        filters = []
        for city in batch:
            bbox = get_bbox_for_city(city['lat'], city['lon'])
            filters.append(f"(latitude >= {bbox['min_lat']} AND latitude <= {bbox['max_lat']} AND longitude >= {bbox['min_lon']} AND longitude <= {bbox['max_lon']})")
        
        row_filter = " OR ".join(filters)
        
        try:
            # Single Iceberg scan for the whole batch
            scan = table.scan(row_filter=row_filter, limit=batch_size * 200)
            df = scan.to_pandas()
            
            if not df.empty:
                cat_col = 'main_category' if 'main_category' in df.columns else 'fsq_category_ids'
                df = df.rename(columns={
                    cat_col: 'category', 
                    'latitude': 'lat', 
                    'longitude': 'lon'
                })
                if 'name' not in df.columns or 'category' not in df.columns:
                    print(f"Missing necessary columns in result, skipping batch.")
                    df = pd.DataFrame()
                else:
                    df['category'] = df['category'].astype(str)
                    df['tags'] = '{"source": "foursquare", "enriched": true}'
            
            # Write to Output DB
            conn = sqlite3.connect(out_path, timeout=60.0)
            cursor = conn.cursor()
            cursor.execute("BEGIN TRANSACTION")
            
            batch_added = 0
            for city in batch:
                city_name = city['name']
                bbox = get_bbox_for_city(city['lat'], city['lon'])
                
                if not df.empty:
                    city_df = df[
                        (df['lat'] >= bbox['min_lat']) & (df['lat'] <= bbox['max_lat']) &
                        (df['lon'] >= bbox['min_lon']) & (df['lon'] <= bbox['max_lon'])
                    ]
                    city_df = city_df.head(100)
                    pois = city_df[['name', 'category', 'lat', 'lon', 'tags']].to_dict('records')
                    for p in pois:
                        try:
                            cursor.execute("""
                                INSERT OR IGNORE INTO pois (city_name, name, category, lat, lon, tags)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (city_name, p.get('name', 'Unknown'), p.get('category', 'unknown'), 
                                  p.get('lat'), p.get('lon'), p.get('tags', '{}')))
                            if cursor.rowcount > 0:
                                batch_added += 1
                        except sqlite3.Error:
                            pass
                
                cursor.execute("INSERT OR IGNORE INTO enriched_cities (name) VALUES (?)", (city_name,))
                total_processed += 1
                
            cursor.execute("COMMIT")
            conn.close()
            total_added += batch_added
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Batch complete. Added {batch_added} POIs (Total: {total_added}).")
            
        except Exception as e:
            print(f"Batch Error: {e}")
            # Re-initialize catalog
            try:
                catalog = init_catalog()
                table = catalog.load_table('datasets.places_os')
            except:
                time.sleep(10)
        
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Done! Added a total of {total_added} new POIs across {total_processed} cities.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Update POIs from Foursquare Iceberg to Output DB')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of cities to process')
    parser.add_argument('--batch_size', type=int, default=50, help='Number of cities to scan in one Iceberg query')
    parser.add_argument('--out', type=str, default='pois_output.db', help='Output database path')
    args = parser.parse_args()
    
    batch_process_cities(db_path='hospitality_dataset.db', out_path=args.out, limit=args.limit, batch_size=args.batch_size)
