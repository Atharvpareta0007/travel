import sqlite3
import pandas as pd
import os
import time
from dotenv import load_dotenv

# Optional: To use the PyIceberg catalog approach
try:
    from pyiceberg.catalog import load_catalog
    HAS_ICEBERG = True
except ImportError:
    HAS_ICEBERG = False
    print("PyIceberg not installed. Please install it to use Iceberg API.")

def get_bbox_for_city(lat, lon, margin=0.05):
    """
    Returns a simple bounding box around a lat/lon point.
    margin of 0.05 degrees is roughly 5.5 km, resulting in a 11x11 km bounding box.
    """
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

def process_all_cities(db_path='hospitality_dataset.db', limit=None):
    load_dotenv()
    
    if not HAS_ICEBERG:
        print("Required dependency pyiceberg is missing. Aborting.")
        return

    conn = sqlite3.connect(db_path)
    # Enable dict rows for easier column access
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # We select cities that have valid lat/lon. Filter out those already set to 'enriched' to allow resuming.
    query = "SELECT name, lat, lon FROM cities WHERE lat IS NOT NULL AND lon IS NOT NULL AND (poi_status != 'enriched' OR poi_status IS NULL)"
    if limit is not None:
        query += f" LIMIT {limit}"
        
    cursor.execute(query)
    cities = cursor.fetchall()
    
    print(f"Found {len(cities)} cities to process.")
    
    try:
        catalog = init_catalog()
        table = catalog.load_table('datasets.places_os')
    except Exception as e:
        print(f"Failed to initialize Iceberg catalog: {e}")
        return

    total_added = 0
    
    for idx, city in enumerate(cities, start=1):
        city_name = city['name']
        lat = city['lat']
        lon = city['lon']
        
        print(f"[{idx}/{len(cities)}] Processing {city_name} (Lat: {lat}, Lon: {lon})...")
        
        bbox = get_bbox_for_city(lat, lon)
        
        try:
            scan = table.scan(
                row_filter=(
                    f"latitude >= {bbox['min_lat']} AND latitude <= {bbox['max_lat']} AND "
                    f"longitude >= {bbox['min_lon']} AND longitude <= {bbox['max_lon']}"
                ),
                limit=100  # Adjust as needed (e.g. 500)
            )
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
                
                # Check for needed columns
                if 'name' not in df.columns or 'category' not in df.columns:
                    print(f"Skipping {city_name}: Missing necessary columns in Iceberg response.")
                    continue
                
                # Filter down to the exact columns to avoid iterrows overhead if needed, 
                # but we'll stick to simple execute bounds as it's safe.
                added_for_city = 0
                for _, row in df.iterrows():
                    # Handle possible missing data gracefully
                    p_name = row.get('name', 'Unknown')
                    p_cat = row.get('category', 'unknown')
                    p_lat = row.get('lat')
                    p_lon = row.get('lon')
                    p_tags = row.get('tags', '{}')
                    
                    try:
                        cursor.execute("""
                            INSERT OR IGNORE INTO pois (city_name, name, category, lat, lon, tags)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (city_name, p_name, p_cat, p_lat, p_lon, p_tags))
                        if cursor.rowcount > 0:
                            added_for_city += 1
                    except sqlite3.Error as e:
                        # Catch potential schema issues
                        print(f"DB Insert error for {p_name} in {city_name}: {e}")
                # Optional: Update the city's poi_status to mark it as enriched
                cursor.execute("UPDATE cities SET poi_status = 'enriched' WHERE name = ?", (city_name,))
                conn.commit()
                
                total_added += added_for_city
                print(f"  -> Added {added_for_city} new POIs.")
            else:
                print(f"  -> No POIs found.")
                # Mark as enriched to avoid infinitely retrying cities with no POIs
                cursor.execute("UPDATE cities SET poi_status = 'enriched' WHERE name = ?", (city_name,))
                conn.commit()
                
        except Exception as e:
            print(f"  -> Error fetching data for {city_name}: {e}")
            
        # Optional: rate limiting / politeness wait
        # time.sleep(1)
        
    conn.close()
    print(f"Done! Added a total of {total_added} new POIs across {len(cities)} cities.")

if __name__ == "__main__":
    # Remove limit to process all 12,000+ cities in the db, or add `limit=N` to test a few at a time
    process_all_cities(db_path='hospitality_dataset.db', limit=None)
