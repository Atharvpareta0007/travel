import sqlite3
import time
import os
import sys

def monitor_progress(db_path='hospitality_dataset.db', interval=5):
    """Monitors the SQLite database and prints progress."""
    print(f"Starting monitor for {db_path}...")
    print("Press Ctrl+C to stop.")
    
    try:
        while True:
            if not os.path.exists(db_path):
                print(f"Waiting for database {db_path} to be created...")
                time.sleep(interval)
                continue
                
            try:
                # Use URI to allow read-only access while other processes write
                uri = f"file:{os.path.abspath(db_path)}?mode=ro"
                conn = sqlite3.connect(uri, uri=True)
                cursor = conn.cursor()
                
                # Check cities progress accurately
                cursor.execute("SELECT COUNT(DISTINCT city_name) FROM pois")
                total_cities = cursor.fetchone()[0]
                
                # A city is "done" if all its POIs are enriched
                cursor.execute("""
                    SELECT COUNT(*) FROM (
                        SELECT city_name 
                        FROM pois 
                        GROUP BY city_name 
                        HAVING SUM(CASE WHEN wikipedia_enriched_at IS NULL THEN 1 ELSE 0 END) = 0
                    )
                """)
                enriched_cities = cursor.fetchone()[0]
                
                # Check POIs count
                cursor.execute("SELECT COUNT(*) FROM pois")
                total_pois = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM pois WHERE wikipedia_enriched_at IS NOT NULL")
                enriched_pois = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM pois WHERE serp_verified = 1")
                serp_boosted = cursor.fetchone()[0]
                
                city_pct = (enriched_cities / total_cities * 100) if total_cities > 0 else 0
                poi_pct = (enriched_pois / total_pois * 100) if total_pois > 0 else 0
                
                # Clear line and print updated stats
                status = f"Cities: {enriched_cities}/{total_cities} ({city_pct:.1f}%) | POIs: {enriched_pois}/{total_pois} ({poi_pct:.1f}%) | SERP: {serp_boosted}"
                sys.stdout.write(f"\r[{time.strftime('%H:%M:%S')}] {status}    ")
                sys.stdout.flush()
                
                conn.close()
                
            except sqlite3.OperationalError as e:
                # DB might be locked momentarily
                pass
                
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print("\nMonitoring stopped.")

if __name__ == "__main__":
    monitor_progress()
