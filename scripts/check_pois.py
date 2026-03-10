import sqlite3

DB_PATH = "hospitality_dataset.db"

def check_data():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    cities = ["North Goa", "South Goa", "Jaipur", "Tokyo", "Kyoto", "Osaka"]
    for city in cities:
        cur.execute("SELECT count(*) FROM pois WHERE city_name = ?", (city,))
        count = cur.fetchone()[0]
        print(f"POIs for {city}: {count}")
        
        if count > 0:
            cur.execute("SELECT name, category, wikipedia_verified, landmark_score FROM pois WHERE city_name = ? LIMIT 3", (city,))
            samples = cur.fetchall()
            for s in samples:
                print(f"  - {s}")
    
    conn.close()

if __name__ == "__main__":
    check_data()
