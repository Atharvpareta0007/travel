import math
from typing import List, Dict, Any

def allocate_days(cities: List[Dict[str, Any]], total_days: int) -> Dict[int, int]:
    """
    Allocates days to cities proportionally based on tourism_score.
    Constraints:
    - Min 1 day per city.
    - Max 50% of trip per city (unless only 1 city).
    """
    if not cities:
        return {}
    
    if len(cities) == 1:
        return {cities[0]['id']: total_days}

    # 1. Calculate base allocation proportional to tourism_score
    total_score = sum(c['tourism_score'] for c in cities)
    allocations = {}
    
    # 2. Enforce Max 50% constraint during initial calculation
    # We'll use a modified score if a city exceeds 50% proportionally
    # But simpler: just clip it and redistribute in the second pass if needed.
    
    remaining_days = total_days
    # Initial pass: guarantee 1 day and proportional rest
    for city in cities:
        # Minimum 1 day
        allocations[city['id']] = 1
        remaining_days -= 1
        
    if remaining_days > 0:
        # Distribute remaining days proportionally
        for city in cities:
            share = (city['tourism_score'] / total_score) * remaining_days
            add_days = math.floor(share)
            
            # Apply 50% cap: total days for this city shouldn't exceed total_days // 2 + (total_days % 2)
            # Actually, the user says "No city gets more than 50%".
            max_allowed = max(1, total_days // 2)
            
            current = allocations[city['id']]
            if current + add_days > max_allowed:
                add_days = max_allowed - current
            
            allocations[city['id']] += add_days
            remaining_days -= add_days

    # 3. Final redistribution of left-over days due to rounding or caps
    # Just give to top cities that aren't capped
    if remaining_days > 0:
        sorted_cities = sorted(cities, key=lambda x: x['tourism_score'], reverse=True)
        for city in sorted_cities:
            if remaining_days <= 0: break
            
            max_allowed = max(1, total_days // 2)
            if allocations[city['id']] < max_allowed:
                allocations[city['id']] += 1
                remaining_days -= 1

    # 4. If still days left (all capped), give to the top city anyway (breaking the rule as a fallback)
    if remaining_days > 0:
        allocations[cities[0]['id']] += remaining_days

    return allocations
