import sqlite3

DB_PATH = "hospitality_dataset.db"

def list_goa_cities():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT city_name FROM pois WHERE city_name LIKE '%Goa%'")
    results = cur.fetchall()
    print("Cities in pois table matching 'Goa':")
    for r in results:
        print(f"  - {r[0]}")
    conn.close()

if __name__ == "__main__":
    list_goa_cities()
