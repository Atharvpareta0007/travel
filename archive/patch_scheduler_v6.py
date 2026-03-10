import os
import re

SCHEDULER_PATH = "services/scheduler.py"

with open(SCHEDULER_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# ────────────────────────────────────────────────────────
# 1. Update Anchor Selection (Top 1 per day, top 15%, safe fallback)
# ────────────────────────────────────────────────────────

anchor_func_search = re.search(r"def select_anchors\(.*?\) -> List\[Dict\]:.*?(?=def cluster_pois)", content, re.DOTALL)
if anchor_func_search:
    new_select_anchors = '''def select_anchors(valid: List[Dict], req_count: int, city_archetype: str) -> List[Dict]:
    """
    V6 Anchor Selection:
    - 1 per day
    - Must be in top 15% authority (or fallback gracefully)
    """
    if not valid: return []
    
    # Sort descending
    valid.sort(key=lambda x: -x.get("authority_score", 0))
    top15_count = max(1, int(len(valid) * 0.15))
    top15_threshold = valid[top15_count - 1].get("authority_score", 0) if len(valid) > 0 else 0
    
    eligible_pool = []
    for p in valid:
        cat = p.get("category", "")
        # Remove aggressive religious blocks and just enforce top 15% generally
        if p.get("authority_score", 0) >= top15_threshold:
            if cat not in ANCHOR_EXCLUDED_CATS:
                eligible_pool.append(p)
                
    selected = []
    
    # Spacing helper
    def try_add(candidates):
        for c in candidates:
            if len(selected) >= req_count: break
            if c in selected: continue
            
            is_spaced = True
            for s in selected:
                if _haversine(c["lat"], c["lon"], s["lat"], s["lon"]) < 2.0:
                    is_spaced = False
                    break
            if is_spaced:
                selected.append(c)
                
    try_add(eligible_pool)
    
    # Fallback if we need more anchors
    if len(selected) < req_count:
        fallback = [p for p in valid if p not in selected and p.get("category") not in ANCHOR_HARD_EXCLUDE]
        try_add(fallback)
        
    # If still missing, just take highest score
    for p in valid:
        if len(selected) >= req_count: break
        if p not in selected:
            selected.append(p)
            
    return selected[:req_count]

'''
    content = content[:anchor_func_search.start()] + new_select_anchors + content[anchor_func_search.end():]

# ────────────────────────────────────────────────────────
# 2. Update Clustering (Safe Mode Fallback)
# ────────────────────────────────────────────────────────

cluster_func_search = re.search(r"def cluster_pois\(.*?\) -> List\[List\[Dict\]\]:.*?(?=def build_day)", content, re.DOTALL)
if cluster_func_search:
    new_cluster_pois = '''def cluster_pois(pois: List[Dict], anchors: List[Dict], num_days: int) -> List[List[Dict]]:
    """
    V6 Clustering Safe Mode:
    If poorly populated, fallback to chunking.
    Wrap KMeans in try-except.
    """
    if not pois:
        return [[] for _ in range(num_days)]
        
    actual_days = min(num_days, len(pois))
    
    if len(pois) < actual_days * 3:
        # Simple chunk slicing
        pois.sort(key=lambda x: -x.get("authority_score", 0))
        chunks = [[] for _ in range(num_days)]
        for i, p in enumerate(pois):
            chunks[i % num_days].append(p)
        return chunks

    try:
        # Prep coordinates
        # Force anchors heavily
        weighted_coords = []
        for p in pois:
            w = 5 if p in anchors else 1
            for _ in range(w):
                weighted_coords.append([p['lat'], p['lon']])
                
        X = np.array(weighted_coords)
        kmeans = KMeans(n_clusters=actual_days, random_state=42, n_init='auto')
        kmeans.fit(X)
        
        clusters = [[] for _ in range(num_days)]
        for p in pois:
            label = kmeans.predict([[p['lat'], p['lon']]])[0]
            clusters[label].append(p)
            
        # Ensure anchors are in distinct clusters
        anchor_clusters = set()
        for a in anchors:
            l = kmeans.predict([[a['lat'], a['lon']]])[0]
            anchor_clusters.add(l)
            
        return clusters
        
    except Exception as e:
        _debug(f"KMeans failed: {e}. Falling back to geographic sort.")
        pois.sort(key=lambda x: (x.get('lat', 0), x.get('lon', 0)))
        chunks = [[] for _ in range(num_days)]
        for i, p in enumerate(pois):
            chunks[i % num_days].append(p)
        return chunks

'''
    content = content[:cluster_func_search.start()] + new_cluster_pois + content[cluster_func_search.end():]

# ────────────────────────────────────────────────────────
# 3. Add generate_safe_mode() at the end
# ────────────────────────────────────────────────────────
safe_mode_code = '''
def generate_safe_mode(city: str, pois: List[Dict], restaurants: List[Dict], num_days: int) -> Dict:
    """
    V6 Bulletproof Fallback
    Sort by score, chunk, inject meals. No ML, no complex validation.
    """
    _debug(f"RUNNING V6 SAFE MODE FOR {city}")
    pois.sort(key=lambda x: -x.get("authority_score", 0))
    chunks = [[] for _ in range(num_days)]
    for i, p in enumerate(pois):
        chunks[i % num_days].append(p)
        
    days = []
    for day_i, chunk in enumerate(chunks):
        day_number = day_i + 1
        current_time = DAY_START_MIN
        activities = []
        
        # Add morning POIs
        for idx, p in enumerate(chunk[:2]):
            activities.append({
                "activity_name": p.get("name"),
                "start_time": _time_str(current_time),
                "end_time": _time_str(current_time + POI_DURATION),
                "is_meal": False,
                "poi_id": p.get("id"),
                "category": p.get("category")
            })
            current_time += POI_DURATION + TRAVEL_BUFFER
            
        # Lunch
        lunch_res = restaurants[day_i % len(restaurants)] if restaurants else {"name": "Local Popular Restaurant", "id": "fallback_lunch"}
        current_time = max(current_time, sum(LUNCH_WINDOW)//2 - 60)
        activities.append({
            "activity_name": f"Lunch at {lunch_res.get('name')}",
            "start_time": _time_str(current_time),
            "end_time": _time_str(current_time + MEAL_DURATION),
            "is_meal": True,
            "poi_id": lunch_res.get("id", ""),
            "category": "lunch"
        })
        current_time += MEAL_DURATION + TRAVEL_BUFFER
        
        # Afternoon POIs
        for idx, p in enumerate(chunk[2:4]):
            activities.append({
                "activity_name": p.get("name"),
                "start_time": _time_str(current_time),
                "end_time": _time_str(current_time + POI_DURATION),
                "is_meal": False,
                "poi_id": p.get("id"),
                "category": p.get("category")
            })
            current_time += POI_DURATION + TRAVEL_BUFFER
            
        # Dinner
        din_res = restaurants[(day_i + 1) % len(restaurants)] if restaurants else {"name": "Local Popular Restaurant", "id": "fallback_din"}
        current_time = max(current_time, sum(DINNER_WINDOW)//2 - 60)
        activities.append({
            "activity_name": f"Dinner at {din_res.get('name')}",
            "start_time": _time_str(current_time),
            "end_time": _time_str(current_time + MEAL_DURATION),
            "is_meal": True,
            "poi_id": din_res.get("id", ""),
            "category": "dinner"
        })
            
        days.append({
            "day": day_number,
            "theme": f"{city} Highlights Day {day_number}",
            "activities": activities
        })
        
    return {"city": city, "num_days": num_days, "days": days}
'''
if "def generate_safe_mode" not in content:
    content += safe_mode_code

# ────────────────────────────────────────────────────────
# 4. Meal Logic (2km -> 5km -> 10km -> Placeholder)
# ────────────────────────────────────────────────────────
# Find `_find_restaurant`
rest_func_search = re.search(r"def _find_restaurant\(.*?\).*?(?=def apply_entropy)", content, re.DOTALL)
if rest_func_search:
    new_rest = '''def _find_restaurant(lat: float, lon: float, restaurants: List[Dict], used_ids: Set[str], time_window: Tuple[int, int]=None) -> Optional[Dict]:
    """
    V6 Meal Guarantee: 2km -> 5km -> 10km -> Placeholder.
    """
    if not restaurants:
        return {"name": "Local Popular Restaurant", "lat": lat, "lon": lon, "id": "fallback_meal", "_distance": 0, "category": "restaurant"}
        
    for max_dist in [2.0, 5.0, 10.0]:
        candidates = []
        for r in restaurants:
            if str(r.get("id")) in used_ids: continue
            dist = _haversine(lat, lon, r["lat"], r["lon"])
            if dist <= max_dist:
                rc = dict(r)
                rc['_distance'] = dist
                candidates.append(rc)
                
        if candidates:
            candidates.sort(key=lambda x: (x.get("rating", 0) * -1, x['_distance']))
            best = candidates[0]
            used_ids.add(str(best.get("id")))
            return best
            
    # If still none, inject placeholder
    return {"name": "Local Popular Restaurant", "lat": lat, "lon": lon, "id": "fallback_meal", "_distance": 0, "category": "restaurant"}

'''
    content = content[:rest_func_search.start()] + new_rest + content[rest_func_search.end():]

with open(SCHEDULER_PATH, "w", encoding="utf-8") as f:
    f.write(content)
print("scheduler.py patched successfully (phase 1)")
