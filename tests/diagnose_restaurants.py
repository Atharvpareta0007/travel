import asyncio
import json
from services.city_resolver_v14 import resolve_city
from services.osm_fetcher_v14 import fetch_pois, fetch_restaurants_osm

async def diagnose_poi_restaurant_overlap(city_name):
    print(f"--- Diagnosing {city_name} ---")
    city_info = await resolve_city(city_name)
    
    # Simulate Stage 2
    raw_pois = await fetch_pois(city_info["lat"], city_info["lon"], radius_km=10)
    osm_restaurants = await fetch_restaurants_osm(city_info["lat"], city_info["lon"], radius_km=5)
    
    print(f"RAW POIs: {len(raw_pois)}")
    print(f"OSM RESTAURANTS (Dedicated): {len(osm_restaurants)}")
    
    # Check for restaurants in RAW POIs
    pois_tagged_as_rest = [p for p in raw_pois if p.get("category") == "restaurant"]
    print(f"RESTAURANTS IN POI POOL: {len(pois_tagged_as_rest)}")
    
    # Check for overlap
    poi_names = {p["name"].lower().strip() for p in raw_pois}
    rest_names = {r["name"].lower().strip() for r in osm_restaurants}
    
    overlap = poi_names.intersection(rest_names)
    print(f"OVERLAP (Identical Names): {len(overlap)}")
    if overlap:
        print(f"Sample Overlap: {list(overlap)[:3]}")
        
    # Check for POIs that LOOK like restaurants but are categorized as attractions
    false_attractions = [p for p in raw_pois if p.get("category") == "attraction" and any(k in p["name"].lower() for k in ["restaurant", "cafe", "bistro", "dining"])]
    print(f"ATTRACTIONS MASKING AS RESTAURANTS: {len(false_attractions)}")
    if false_attractions:
        print(f"Sample False Attractions: {[p['name'] for p in false_attractions[:3]]}")

if __name__ == "__main__":
    asyncio.run(diagnose_poi_restaurant_overlap("Accra"))
    asyncio.run(diagnose_poi_restaurant_overlap("Paris"))
