import asyncio
import sys
import os

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from services.overpass_provider import fetch_osm_pois

async def test():
    # Test a city that likely uses Nominatim resolution (doesn't exactly map to area name)
    city = "San Francisco"
    print(f"Testing {city}...")
    pois = await fetch_osm_pois(city)
    print(f"Found {len(pois)} POIs for {city}")

    # Also test "New York City" - to avoid cache we can delete from db first
    import sqlite3
    try:
        conn = sqlite3.connect("hospitality_dataset.db")
        conn.execute("DELETE FROM overpass_cache WHERE city='New York City'")
        conn.commit()
        conn.close()
    except Exception as e:
        print("Could not clear cache", e)

    city2 = "New York City"
    print(f"Testing {city2}...")
    pois2 = await fetch_osm_pois(city2)
    print(f"Found {len(pois2)} POIs for {city2}")

if __name__ == "__main__":
    asyncio.run(test())
