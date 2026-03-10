import sqlite3
import os
import time

DB_PATH = "hospitality_dataset.db"

def optimize():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Checking indexes...")
    
    # 1. Index for POIs by city_name (with NOCASE for index usage)
    cur.execute("DROP INDEX IF EXISTS idx_pois_city_name")
    cur.execute("CREATE INDEX idx_pois_city_name ON pois(city_name COLLATE NOCASE)")
    
    # 2. Index for Restaurants by city_name
    cur.execute("CREATE INDEX IF NOT EXISTS idx_restaurants_city_name ON restaurants(city_name)")
    
    # 3. Index for Locations by parent_id
    cur.execute("CREATE INDEX IF NOT EXISTS idx_locations_parent_id ON locations(parent_id)")

    # 4. Index for Locations by name (for resolver)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_locations_name ON locations(name)")

    conn.commit()
    print("Optimization complete.")
    conn.close()

if __name__ == "__main__":
    optimize()
