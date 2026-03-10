import asyncio
from services.overpass_provider import fetch_osm_pois

async def test():
    pois = await fetch_osm_pois("Paris")
    print(f"Total POIs: {len(pois)}")
    
    unique_coords = set((p["lat"], p["lon"]) for p in pois)
    print(f"Unique coordinates: {len(unique_coords)}")
    
if __name__ == "__main__":
    asyncio.run(test())
