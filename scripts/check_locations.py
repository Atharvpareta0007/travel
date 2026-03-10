import sqlite3

DB_PATH = "hospitality_dataset.db"

def check_locations():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT * FROM locations")
    rows = cur.fetchall()
    print("Locations table contents:")
    for row in rows:
        print(f"  - {row}")
    conn.close()

if __name__ == "__main__":
    check_locations()
