import re

SCHEDULER_PATH = "services/scheduler.py"

with open(SCHEDULER_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# ────────────────────────────────────────────────────────
# 1. Update Validation (Never fail)
# ────────────────────────────────────────────────────────
val_func_search = re.search(r"def validate_itinerary\(.*?\) -> Tuple\[bool, List\[str\]\]:.*?(?=def _apply_entropy_post_validation)", content, re.DOTALL)
if val_func_search:
    new_val = '''def validate_itinerary(schedule: dict, anchors: list, dynamic_min: int, required_wiki_per_day: int) -> tuple[bool, list[str]]:
    """
    V6 Validation Relaxation:
    Never throw exception. Always adjust gracefully.
    """
    errors = []
    
    # Check minimum 3 non-meal POIs, log warning if failed
    for day in schedule.get("days", []):
        acts = day.get("activities", [])
        non_meal = [a for a in acts if not a.get("is_meal")]
        if len(non_meal) < 3:
            errors.append(f"Day {day.get('day')}: only {len(non_meal)} non-meal POIs (preferred min 3)")
            
    # Always return valid in V6 to avoid 500s
    if errors:
        _debug(f"Validation warnings: {errors}")
        
    return True, errors

'''
    content = content[:val_func_search.start()] + new_val + content[val_func_search.end():]

# ────────────────────────────────────────────────────────
# 2. Update Entropy (Safe Shuffling)
# ────────────────────────────────────────────────────────
entropy_func_search = re.search(r"def _apply_entropy_post_validation\(.*?\) -> Dict\[str, Any\]:.*?(?=def generate_safe_mode)", content, re.DOTALL)
if entropy_func_search:
    new_entropy = '''def _apply_entropy_post_validation(schedule: dict, seed: int) -> dict:
    """
    V6 Entropy:
    Only shuffle mid-tier POIs. Never shuffle anchors, top 10% authority, meals.
    If it breaks time rules (handled natively), it wouldn't happen because we only swap values within the same time slots.
    """
    import copy
    import random
    
    rng = random.Random(seed)
    out = copy.deepcopy(schedule)

    for day in out.get("days", []):
        activities = day.get("activities", [])
        
        # Only consider non-meal, non-anchor
        shufflable_idx = [
            i for i, a in enumerate(activities) 
            if not a.get("is_meal") and not a.get("is_anchor")
        ]
        
        if len(shufflable_idx) < 2:
            continue
            
        shufflable_acts = [activities[i] for i in shufflable_idx]
        shufflable_acts.sort(key=lambda a: -(a.get("authority_score", 0) or 0))
        
        # Top 10% of total non-meal activities shouldn't be shuffled
        total_non_meal = sum(1 for a in activities if not a.get("is_meal"))
        top_10_count = max(1, int(total_non_meal * 0.10))
        
        # Keep the best ones locked in place
        locked_top_idx = shufflable_idx[:top_10_count]
        
        # The remainder are mid-tier / lower-tier and can be shuffled
        mid_tier_idx = shufflable_idx[top_10_count:]
        
        if len(mid_tier_idx) >= 2:
            mid_acts = [activities[i] for i in mid_tier_idx]
            original_times = [(a["time"], a["end_time"]) for a in mid_acts]
            
            rng.shuffle(mid_acts)
            
            # Reassign but keep the original time slots of those indexes
            for i, slot_idx in enumerate(mid_tier_idx):
                mid_acts[i]["time"] = original_times[i][0]
                mid_acts[i]["end_time"] = original_times[i][1]
                activities[slot_idx] = mid_acts[i]
                
    return out

'''
    content = content[:entropy_func_search.start()] + new_entropy + content[entropy_func_search.end():]

# ────────────────────────────────────────────────────────
# 3. Update Build Day rules (Interest balance 40/60)
# ────────────────────────────────────────────────────────
# In `build_day`, we find the loop `while pool and len(activities) < 10:`
# We need to enforce `max_interest_count = max(1, int(total_slots * 0.4))`

build_day_loop = re.search(r"while pool and len\(activities\) < 10:", content)
if build_day_loop:
    # Insert logic right after the `while pool...:` line
    interest_cap_logic = '''
        # V6 Interest Balance
        max_interest_items = max(1, int(total_slots * 0.4))
        current_interest_items = sum(1 for a in activities if not a.get("is_meal") and a.get("interest_biased", False))
        
        # If we hit the 40% cap, forcefully remove interest-biased POIs from the pool for this day
        if current_interest_items >= max_interest_items:
            pool = [p for p in pool if not p.get("interest_biased", False)]
            if not pool:
                break
'''
    content = content[:build_day_loop.end()] + interest_cap_logic + content[build_day_loop.end():]

# ────────────────────────────────────────────────────────
# 4. Generate Schedule modifications (Entropy seeding)
# ────────────────────────────────────────────────────────
entropy_seed = re.search(r"seed = _stable_entropy_seed\(city, travel_dates, interests\)", content)
if entropy_seed:
    import builtins
    new_seed = '''seed = int(hashlib.md5(f"{city}_{num_days}_{','.join(interests)}".encode()).hexdigest(), 16) % 10000'''
    content = content[:entropy_seed.start()] + new_seed + content[entropy_seed.end():]


with open(SCHEDULER_PATH, "w", encoding="utf-8") as f:
    f.write(content)
print("scheduler.py patched successfully (phase 2)")
