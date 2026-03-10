import sqlite3

DB_PATH = "hospitality_dataset.db"

def list_cities():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM cities LIMIT 20")
    cities = cur.fetchall()
    print("Available cities (sample):")
    for c in cities:
        print(f"  - {c[0]}")
    
    cur.execute("SELECT count(*) FROM pois")
    print(f"\nTotal POIs in DB: {cur.fetchone()[0]}")
    
    cur.execute("SELECT city_name, count(*) as c FROM pois GROUP BY city_name ORDER BY c DESC LIMIT 10")
    top_cities = cur.fetchall()
    print("\nTop cities by POI count:")
    for city, count in top_cities:
        print(f"  - {city}: {count}")
        
    conn.close()

if __name__ == "__main__":
    list_cities()
