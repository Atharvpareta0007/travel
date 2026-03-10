import sqlite3
import os

DB_PATH = "hospitality_dataset.db"

def migrate():
    if not os.path.exists(DB_PATH):
        print(f"Error: {DB_PATH} not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    print("Creating locations table...")
    cur.execute("DROP TABLE IF EXISTS locations")
    cur.execute("""
        CREATE TABLE locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            type TEXT NOT NULL CHECK(type IN ('city', 'state', 'country', 'region')),
            parent_id INTEGER,
            country_code TEXT,
            lat FLOAT,
            lon FLOAT,
            tourism_score FLOAT DEFAULT 0.0,
            FOREIGN KEY(parent_id) REFERENCES locations(id)
        )
    """)

    # 1. Seed Countries
    countries = [
        ('India', 'country', None, 'IN', 20.5937, 78.9629, 0.9),
        ('Japan', 'country', None, 'JP', 36.2048, 138.2529, 0.95),
        ('Italy', 'country', None, 'IT', 41.8719, 12.5674, 0.92),
    ]
    for name, ltype, p_id, c_code, lat, lon, t_score in countries:
        cur.execute("INSERT OR IGNORE INTO locations (name, type, parent_id, country_code, lat, lon, tourism_score) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (name, ltype, p_id, c_code, lat, lon, t_score))
    
    conn.commit()
    
    # Get IDs
    cur.execute("SELECT id FROM locations WHERE name = 'India'")
    india_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM locations WHERE name = 'Japan'")
    japan_id = cur.fetchone()[0]

    # 2. Seed States
    states = [
        ('Maharashtra', 'state', india_id, 'IN', 19.7515, 75.7139, 0.9),
        ('Rajasthan', 'state', india_id, 'IN', 27.0238, 74.2179, 0.88),
        ('Goa', 'state', india_id, 'IN', 15.2993, 74.1240, 0.95),
    ]
    for name, ltype, p_id, c_code, lat, lon, t_score in states:
        cur.execute("INSERT OR IGNORE INTO locations (name, type, parent_id, country_code, lat, lon, tourism_score) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (name, ltype, p_id, c_code, lat, lon, t_score))
    
    conn.commit()

    # 3. Seed Cities
    cur.execute("SELECT id FROM locations WHERE name = 'Maharashtra'")
    maha_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM locations WHERE name = 'Rajasthan'")
    rajasthan_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM locations WHERE name = 'Goa'")
    goa_id = cur.fetchone()[0]

    cities = [
        # Maharashtra Cities
        ('Mumbai', 'city', maha_id, 'IN', 19.0760, 72.8777, 0.95),
        ('Pune', 'city', maha_id, 'IN', 18.5204, 73.8567, 0.85),
        ('Nagpur', 'city', maha_id, 'IN', 21.1458, 79.0882, 0.8),
        # Rajasthan Cities
        ('Jaipur', 'city', rajasthan_id, 'IN', 26.9124, 75.7873, 0.9),
        ('Udaipur', 'city', rajasthan_id, 'IN', 24.5854, 73.7125, 0.85),
        ('Jodhpur', 'city', rajasthan_id, 'IN', 26.2389, 73.0243, 0.8),
        # Japan Cities
        ('Tokyo', 'city', japan_id, 'JP', 35.6762, 139.6503, 0.95),
        ('Kyoto', 'city', japan_id, 'JP', 35.0116, 135.7681, 0.92),
        ('Osaka', 'city', japan_id, 'JP', 34.6937, 135.5023, 0.88),
        # Goa Cities (Aligned with DB strings)
        ('Panjim', 'city', goa_id, 'IN', 15.4909, 73.8278, 0.9),
        ('South Goa', 'city', goa_id, 'IN', 15.2736, 73.9581, 0.8),
    ]
    for name, ltype, p_id, c_code, lat, lon, t_score in cities:
        cur.execute("INSERT OR IGNORE INTO locations (name, type, parent_id, country_code, lat, lon, tourism_score) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (name, ltype, p_id, c_code, lat, lon, t_score))

    # 4. Regions
    regions = [
        ('Europe', 'region', None, None, 54.5260, 15.2551, 0.95),
        ('South India', 'region', None, 'IN', 10.8505, 76.2711, 0.9),
    ]
    for name, ltype, p_id, c_code, lat, lon, t_score in regions:
        cur.execute("INSERT OR IGNORE INTO locations (name, type, parent_id, country_code, lat, lon, tourism_score) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (name, ltype, p_id, c_code, lat, lon, t_score))

    conn.commit()
    print("Migration complete.")
    conn.close()

if __name__ == "__main__":
    migrate()
