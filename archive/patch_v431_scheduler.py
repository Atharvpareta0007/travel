import sys

def patch():
    with open("services/scheduler.py", "r", encoding="utf-8") as f:
        code = f.read()

    # 1. Imports
    target_imports = "import numpy as np"
    replace_imports = "import numpy as np\nfrom services.providers.db_provider import DBProvider"
    if target_imports not in code:
        print("Missing target 1")
    code = code.replace(target_imports, replace_imports)

    # 2. _pick_restaurant -> rank_restaurants
    target_pick_body = """def _pick_restaurant(
    restaurants: List[Dict],
    lat: float, lon: float,
    used_ids: Set[int],
    radius_km: float = 3.0,
    allow_citywide: bool = False
) -> Optional[Dict]:
    valid_rests = []
    fast_food_brands = ["domino", "mcdonald", "pizza hut", "kfc"]
    
    def get_valid(r_km):
        res = []
        for r in restaurants:
            rid = r.get("id")
            name = (r.get("name") or "").lower()
            if rid in used_ids: continue
            if any(brand in name for brand in fast_food_brands): continue
            r_lat = r.get("lat")
            r_lon = r.get("lon")
            if not r_lat or not r_lon: continue
            dist = _haversine(lat, lon, r_lat, r_lon)
            if dist <= r_km:
                dist_score = (1 / dist) if dist > 0.1 else 10.0
                cuisine = (r.get("cuisine") or "").lower()
                local_tag_match = 1.0 if ("local" in cuisine or "indian" in cuisine) else 0.0
                not_chain_bonus = 1.0
                score = (dist_score * 0.5) + (local_tag_match * 0.3) + (not_chain_bonus * 0.2)
                res.append((score, r))
        return res

    valid_rests = get_valid(radius_km)
    
    # Expand to 5km if needed
    if not valid_rests:
        valid_rests = get_valid(5.0)

    if not valid_rests and allow_citywide:
        for r in restaurants:
            rid = r.get("id")
            name = (r.get("name") or "").lower()
            if rid in used_ids or any(brand in name for brand in fast_food_brands):
                continue
            r_lat = r.get("lat")
            r_lon = r.get("lon")
            if not r_lat or not r_lon: continue
            dist = _haversine(lat, lon, r_lat, r_lon)
            dist_score = (1 / dist) if dist > 0.1 else 10.0
            score = (dist_score * 0.5)
            valid_rests.append((score, r))

    if not valid_rests:
        return None

    valid_rests.sort(key=lambda x: x[0], reverse=True)
    return valid_rests[0][1]"""

    replace_rank_body = """def rank_restaurants(
    restaurants: List[Dict],
    reference_lat: float, reference_lon: float,
    interests: List[str]
) -> List[Tuple[float, float, Dict]]:
    interests = [i.lower() for i in (interests or [])]
    ranked = []
    
    nightlife_tags = {"bar", "rooftop", "lounge", "brewery"}
    chains = ["domino", "mcdonald", "pizza hut", "kfc", "burger king"]
    
    for r in restaurants:
        r_lat = r.get("lat")
        r_lon = r.get("lon")
        if not r_lat or not r_lon: continue
        
        dist = _haversine(reference_lat, reference_lon, r_lat, r_lon)
        distance_score = 1.0 / (1.0 + dist)
        
        name = (r.get("name") or "").lower()
        cuisine = (r.get("cuisine") or "").lower()
        cat = (r.get("category") or "").lower()
        combined_text = f"{cuisine} {cat}"
        
        tag_match_score = 0.0
        if "nightlife" in interests and any(t in combined_text for t in nightlife_tags):
            tag_match_score = 1.0
        elif "shopping" in interests and "market" in combined_text:
            tag_match_score = 1.0
        elif "culture" in interests and ("traditional" in combined_text or "local" in combined_text or "indian" in combined_text):
            tag_match_score = 1.0
            
        local_bonus = 1.0 if "local" in combined_text or "indian" in combined_text else 0.0
        
        chain_penalty = 0.0
        if any(c in name for c in chains):
            chain_penalty = -1.0
            
        score = (distance_score * 0.5) + (tag_match_score * 0.3) + (local_bonus * 0.2) + chain_penalty
        ranked.append((score, dist, r))
        
    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked"""
    
    if target_pick_body not in code: print("Missing pick body")
    code = code.replace(target_pick_body, replace_rank_body)

    # 3. generate_schedule 1
    target_gen_1 = """    clean = unique_clean

    if not clean:
        return {"error": "ALL_ATTRACTIONS_BLOCKED", "city": city}

    # SECTION 1: Pre-scheduling Pool Validation"""

    replace_gen_1 = """    clean = unique_clean

    if not clean:
        return {"error": "ALL_ATTRACTIONS_BLOCKED", "city": city}

    # DB Quality Filter for Restaurants
    db_rests = DBProvider().get_restaurants(city, limit=500)
    clean_restaurants = []
    seen_rest_names = set()
    for r in db_rests:
        if not r.get("lat") or not r.get("lon"): continue
        name = (r.get("name") or "").strip()
        if len(name) < 4: continue
        norm_name = name.lower()
        if norm_name in seen_rest_names: continue
        if any(term in norm_name for term in BLOCKED_NAMES): continue
        seen_rest_names.add(norm_name)
        clean_restaurants.append(r)
    
    print(f"Restaurant candidates: {len(clean_restaurants)}")
    restaurants = clean_restaurants

    # SECTION 1: Pre-scheduling Pool Validation"""
    
    if target_gen_1 not in code: print("Missing gen 1")
    code = code.replace(target_gen_1, replace_gen_1)

    # 4. generate_schedule 2
    target_gen_2 = """        for i, cluster in enumerate(sorted_clusters):
            day = build_day(
                day_number=i + 1,
                city=city,
                pois=cluster,
                restaurants=restaurants,
                used_poi_names=used_poi_names,
                used_restaurant_ids=used_restaurant_ids,
            )"""

    replace_gen_2 = """        for i, cluster in enumerate(sorted_clusters):
            day = build_day(
                day_number=i + 1,
                city=city,
                pois=cluster,
                restaurants=restaurants,
                used_poi_names=used_poi_names,
                used_restaurant_ids=used_restaurant_ids,
                interests=interests,
            )"""
            
    if target_gen_2 not in code: print("Missing gen 2")
    code = code.replace(target_gen_2, replace_gen_2)

    # 5. regenerate_day
    target_regen_1 = """    sorted_pois = sort_by_proximity(available[:10], anchors)
    used_names = set(exclude)
    used_rids: Set[int] = set()
    return build_day(day_number, city, sorted_pois, restaurants, used_names, used_rids)"""

    replace_regen_1 = """    sorted_pois = sort_by_proximity(available[:10], anchors)
    used_names = set(exclude)
    used_rids: Set[int] = set()

    # DB Quality Filter for Restaurants
    db_rests = DBProvider().get_restaurants(city, limit=500)
    clean_restaurants = []
    seen_rest_names = set()
    for r in db_rests:
        if not r.get("lat") or not r.get("lon"): continue
        name = (r.get("name") or "").strip()
        if len(name) < 4: continue
        norm_name = name.lower()
        if norm_name in seen_rest_names: continue
        if any(term in norm_name for term in BLOCKED_NAMES): continue
        seen_rest_names.add(norm_name)
        clean_restaurants.append(r)

    restaurants = clean_restaurants

    return build_day(day_number, city, sorted_pois, restaurants, used_names, used_rids, interests)"""
    
    if target_regen_1 not in code:
        print("Missing regen 1 - wait let me check spaces")
        # Retry with partial match or regex if needed
        import re
        code, n = re.subn(r"    sorted_pois = sort_by_proximity.*?return build_day.*?used_rids\)", replace_regen_1, code, flags=re.DOTALL)
        if n == 0: print("Regex failed for regen 1 too.")
    else:
        code = code.replace(target_regen_1, replace_regen_1)

    # 6. build_day sig
    target_bd_sig = """def build_day(
    day_number: int,
    city: str,
    pois: List[Dict],
    restaurants: List[Dict],
    used_poi_names: Set[str],
    used_restaurant_ids: Set[int],
) -> Dict[str, Any]:"""

    replace_bd_sig = """def build_day(
    day_number: int,
    city: str,
    pois: List[Dict],
    restaurants: List[Dict],
    used_poi_names: Set[str],
    used_restaurant_ids: Set[int],
    interests: List[str] = None,
) -> Dict[str, Any]:
    interests = interests or []"""
    
    if target_bd_sig not in code: print("Missing bd sig")
    code = code.replace(target_bd_sig, replace_bd_sig)

    # 7. build_day lunch
    target_bd_lunch = """        local_poi_count = len([a for a in activities if not a.get("is_meal")])
        
        if not lunch_done and current_min >= LUNCH_WINDOW[0] and local_poi_count >= 2:
            lunch = _pick_restaurant(restaurants, c_lat, c_lon, used_restaurant_ids, radius_km=3.0, allow_citywide=False)
            if not lunch:
                logger.warning(f"Day {day_number}: No lunch found within expanded 5km radius. Skipping meal.")
                lunch_done = True
            else:
                meal_start = max(current_min, LUNCH_WINDOW[0])
                if meal_start > LUNCH_WINDOW[1]:
                    meal_start = LUNCH_WINDOW[1] - MEAL_DURATION
                end = meal_start + MEAL_DURATION
                activities.append({
                    "time": _time_str(meal_start),
                    "end_time": _time_str(end),
                    "place_name": lunch["name"],
                    "type": "restaurant", "category": "food",
                    "lat": lunch["lat"], "lon": lunch["lon"],
                    "poi_id": lunch["id"], "is_meal": True,
                })
                used_restaurant_ids.add(lunch["id"])
                current_min = end + TRAVEL_BUFFER
                lunch_done = True"""

    replace_bd_lunch = """        local_poi_count = len([a for a in activities if not a.get("is_meal")])
        
        if not lunch_done and local_poi_count >= 2:
            ref_lat = day_pois_used[-1]["lat"] if day_pois_used else c_lat
            ref_lon = day_pois_used[-1]["lon"] if day_pois_used else c_lon
            
            ranked = rank_restaurants(restaurants, ref_lat, ref_lon, interests)
            valid_rests = [r for r in ranked if r[2].get("id") not in used_restaurant_ids]
            nearby = [r for r in valid_rests if r[1] <= 5.0]
            
            lunch = nearby[0][2] if nearby else (valid_rests[0][2] if valid_rests else None)
            
            if lunch:
                print(f"Selected Lunch: {lunch['name']}")
                meal_start = max(current_min, LUNCH_WINDOW[0])
                if meal_start > LUNCH_WINDOW[1]:
                    meal_start = LUNCH_WINDOW[1] - MEAL_DURATION
                end = meal_start + MEAL_DURATION
                activities.append({
                    "time": _time_str(meal_start),
                    "end_time": _time_str(end),
                    "place_name": lunch["name"],
                    "type": "restaurant", "category": "food",
                    "lat": lunch["lat"], "lon": lunch["lon"],
                    "poi_id": lunch.get("id"), "is_meal": True,
                })
                used_restaurant_ids.add(lunch.get("id"))
                current_min = end + TRAVEL_BUFFER
            lunch_done = True"""
            
    if target_bd_lunch not in code: print("Missing bd lunch")
    code = code.replace(target_bd_lunch, replace_bd_lunch)

    # 8. build_day dinner
    target_bd_dinner = """    if not dinner_done:
        last_lat = day_pois_used[-1]["lat"] if day_pois_used else c_lat
        last_lon = day_pois_used[-1]["lon"] if day_pois_used else c_lon
        dinner = _pick_restaurant(restaurants, last_lat, last_lon, used_restaurant_ids, radius_km=3.0, allow_citywide=True)
        if dinner:
            dinner_start = max(current_min, DINNER_WINDOW[0])
            if dinner_start > DINNER_WINDOW[1]:
                dinner_start = DINNER_WINDOW[1] - MEAL_DURATION
            end = dinner_start + MEAL_DURATION
            activities.append({
                "time": _time_str(dinner_start),
                "end_time": _time_str(end),
                "place_name": dinner["name"],
                "type": "restaurant", "category": "food",
                "lat": dinner["lat"], "lon": dinner["lon"],
                "poi_id": dinner["id"], "is_meal": True,
            })
            used_restaurant_ids.add(dinner["id"])
            dinner_done = True"""

    replace_bd_dinner = """    # Dinner V4.3.1: Always last activity
    if not dinner_done:
        last_lat = day_pois_used[-1]["lat"] if day_pois_used else c_lat
        last_lon = day_pois_used[-1]["lon"] if day_pois_used else c_lon
        
        ranked = rank_restaurants(restaurants, last_lat, last_lon, interests)
        valid_rests = [r for r in ranked if r[2].get("id") not in used_restaurant_ids]
        nearby = [r for r in valid_rests if r[1] <= 5.0]
        
        dinner = nearby[0][2] if nearby else (valid_rests[0][2] if valid_rests else None)
        
        if dinner:
            print(f"Selected Dinner: {dinner['name']}")
            dinner_start = max(current_min, DINNER_WINDOW[0])
            if dinner_start > DINNER_WINDOW[1]:
                dinner_start = DINNER_WINDOW[1] - MEAL_DURATION
            end = dinner_start + MEAL_DURATION
            activities.append({
                "time": _time_str(dinner_start),
                "end_time": _time_str(end),
                "place_name": dinner["name"],
                "type": "restaurant", "category": "food",
                "lat": dinner["lat"], "lon": dinner["lon"],
                "poi_id": dinner.get("id"), "is_meal": True,
            })
            used_restaurant_ids.add(dinner.get("id"))
            dinner_done = True"""
            
    if target_bd_dinner not in code: print("Missing bd dinner")
    code = code.replace(target_bd_dinner, replace_bd_dinner)

    with open("services/scheduler.py", "w", encoding="utf-8") as f:
        f.write(code)

    print("Patched scheduler successfully.")

if __name__ == "__main__":
    patch()
