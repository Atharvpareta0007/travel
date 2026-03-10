import sqlite3

DB_PATH = "hospitality_dataset.db"

def list_delhi_pois():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name, category FROM pois WHERE city_name = 'Delhi' LIMIT 50")
    results = cur.fetchall()
    print("Delhi POIs:")
    for r in results:
        print(f"  - {r}")
    conn.close()

if __name__ == "__main__":
    list_delhi_pois()
