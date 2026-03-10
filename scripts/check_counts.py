import sqlite3

DB_PATH = "hospitality_dataset.db"

def check_counts():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cities = ['Udaipur', 'Jodhpur', 'Tokyo', 'Kyoto', 'Osaka', 'Mumbai', 'Delhi', 'Bangalore', 'Kolkata']
    print("POI Counts for selected cities:")
    for city in cities:
        cur.execute("SELECT count(*) FROM pois WHERE city_name = ?", (city,))
        count = cur.fetchone()[0]
        print(f"  - {city}: {count}")
    conn.close()

if __name__ == "__main__":
    check_counts()
