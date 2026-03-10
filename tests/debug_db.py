import sqlite3
import os

DB_PATH = "hospitality_dataset.db"

def check_city_data(city):
    print(f"\n=== DATA CHECK FOR {city.upper()} ===")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    print(f"\n--- RESTAURANTS ---")
    rows = conn.execute("SELECT name, confidence_score FROM restaurants WHERE city_name = ? COLLATE NOCASE", (city,)).fetchall()
    print(f"Total Restaurants: {len(rows)}")
    for r in rows[:10]:
        print(f" - {r['name']} (Conf: {r['confidence_score']})")
        
    print(f"\n--- POIs ---")
    rows = conn.execute("SELECT name, confidence_score FROM pois WHERE city_name = ? COLLATE NOCASE", (city,)).fetchall()
    print(f"Total POIs: {len(rows)}")
    for r in rows[:15]:
        print(f" - {r['name']} (Conf: {r['confidence_score']})")
            
    conn.close()

if __name__ == "__main__":
    import sys
    city = sys.argv[1] if len(sys.argv) > 1 else "Indore"
    check_city_data(city)
