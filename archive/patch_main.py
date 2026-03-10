import re

with open("api/main.py", "r", encoding="utf-8") as f:
    content = f.read()

# We need to replace `async def generate_v4_itinerary(req: V4GenerateRequest):` down to `# ── Regenerate Single Day ────────────────────────────────────`

v6_v4_func = '''@router.post("/v4/itinerary")
async def generate_v4_itinerary(req: V4GenerateRequest):
    start_time = time.time()
    try:
        """
        V6 Production Stable Pipeline:
        1. Fetch OSM POIs
        2. Soft Filter & Authority Score
        3. Anchor & Schedule
        4. Validate & Format
        """
        city = req.destination.strip()
        
        # Normalize traveler type
        traveler_type = _TRAVELER_MAP.get(req.traveler_type.lower().strip(), "solo")
        
        # Map frontend interests to backend scoring tags
        mapped_interests = []
        for i in req.interests:
            low_i = i.lower().strip()
            if low_i in _INTEREST_MAP:
                mapped_interests.append(_INTEREST_MAP[low_i])
            else:
                mapped_interests.append(low_i)
        
        if not mapped_interests:
            mapped_interests = ["heritage", "nature"]
        interests = mapped_interests
    
        # 1. Fetch from OSM Overpass
        raw_pois = await fetch_osm_pois(city)
        print("\\n=== V6 PIPELINE DEBUG (API LAYER) ===")
        print(f"Raw OSM Results: {len(raw_pois) if raw_pois else 0}")
        
        if not raw_pois:
            # Fallback will handle it gracefully without 500
            raise ValueError(f"Overpass returned no results for {city}.")
            
        # 2. V6 Scoring & Soft Filtering
        for poi in raw_pois:
            poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
            
        from services.poi_intelligence import filter_noise, apply_city_archetype
        from services.authority_scoring_engine import compute_authority_scores
        
        cleaned_pois = filter_noise(raw_pois)
        scored_pois = compute_authority_scores(cleaned_pois, interests)
        pois = apply_city_archetype(scored_pois)
        
        # V6 Soft Rank Cutoff
        top_n = max(req.days * 6, 20)
        final_pool = pois[:top_n]
        
        # 3. Restaurants (DB Only)
        restaurants = get_all_restaurants(city)
        
        # 4. Build Schedule
        from services.scheduler import generate_schedule
        schedule = generate_schedule(
            city=city,
            attractions=final_pool,
            restaurants=restaurants,
            num_days=req.days,
            interests=interests,
        )
            
        if "error" in schedule:
            raise ValueError(str(schedule))
            
        # 5. Format using LLM wrapper
        formatted = _formatter.format_itinerary(
            schedule=schedule,
            traveler_type=traveler_type,
            interests=interests,
        )
        
        # Store
        itin_id = _store.save_itinerary(city, schedule, formatted)
        
        backend_ms = round((time.time() - start_time) * 1000)
        formatted["itinerary_id"] = itin_id
        formatted["_backend_ms"] = backend_ms
        formatted["_attractions_discovered"] = len(final_pool)
        formatted["version"] = "v6.0-stable"
        
        return formatted

    except Exception as e:
        logger.exception(f"V6 endpoint failure for destination={req.destination}, attempting safe mode. Error: {e}")
        try:
            from services.scheduler import generate_safe_mode
            
            # Fetch minimal restaurants
            restaurants = get_all_restaurants(req.destination)
            
            # Attempt basic fetch if raw_pois wasn't hydrated
            try:
                if 'raw_pois' not in locals() or not raw_pois:
                    raw_pois = await fetch_osm_pois(req.destination)
            except:
                raw_pois = []
                
            for poi in raw_pois:
                if "wikipedia_score" not in poi:
                    poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
            
            from services.poi_intelligence import filter_noise
            from services.authority_scoring_engine import compute_authority_scores
            
            cleaned = filter_noise(raw_pois)
            scored = compute_authority_scores(cleaned, req.interests)
            
            safe_schedule = generate_safe_mode(
                city=req.destination,
                pois=scored,
                restaurants=restaurants,
                num_days=req.days
            )
            
            formatted = _formatter.format_itinerary(
                schedule=safe_schedule,
                traveler_type=req.traveler_type,
                interests=req.interests,
            )
            itin_id = _store.save_itinerary(req.destination, safe_schedule, formatted)
            formatted["itinerary_id"] = itin_id
            formatted["version"] = "v6.0-safe-mode"
            return formatted
            
        except Exception as safe_e:
            logger.exception(f"Safe mode ALSO failed: {safe_e}")
            return {
                "destination": req.destination,
                "version": "v6.0-hard-fallback",
                "summary": {"trip_theme": "Exploration", "total_days": req.days},
                "days": [{"day": i+1, "activities": []} for i in range(req.days)]
            }

'''

# Find the start and end indices for replacement
start_marker = '@router.post("/v4/itinerary")'
end_marker = '# ── Regenerate Single Day ────────────────────────────────────'

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx != -1 and end_idx != -1:
    new_content = content[:start_idx] + v6_v4_func + '\\n\\n' + content[end_idx:]
    with open("api/main.py", "w", encoding="utf-8") as f:
        f.write(new_content)
    print("Patched api/main.py successfully.")
else:
    print("Markers not found!")
