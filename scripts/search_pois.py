import sqlite3

DB_PATH = "hospitality_dataset.db"

def search_pois():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    cities = ["Delhi", "Indore"]
    targets = ["Red Fort", "Qutub Minar", "Humayun's Tomb", "India Gate", "Rajwada Palace", "Khajrana Ganesh Temple"]
    
    print("Searching for target POIs...")
    for city in cities:
        print(f"\nCity: {city}")
        for target in targets:
            cur.execute("SELECT name, category, wikipedia_verified FROM pois WHERE city_name = ? AND name LIKE ? COLLATE NOCASE", (city, f"%{target}%"))
            rows = cur.fetchall()
            if rows:
                for r in rows:
                    print(f"  - FOUND: {r}")
            else:
                print(f"  - MISSING: {target}")
    
    conn.close()

if __name__ == "__main__":
    search_pois()
