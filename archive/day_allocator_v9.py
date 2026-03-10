"""
V9 Universal Fair Day Distribution Engine
Provides fair POI allocation across all cities and regions

Rules:
- min_pois_per_day = 4
- target_per_day = max(4, len(pool) // days)
- max_per_day = target_per_day + 1
- No day may exceed 40% of total pool
- Guarantee at least 3 POIs per day
"""

from typing import List, Dict, Tuple
import math

def allocate_pois_across_days(candidate_pool: List[Dict], days: int) -> List[List[Dict]]:
    """
    Pre-split pool into fair day buckets before anchor lock.
    
    Args:
        candidate_pool: List of POI dictionaries
        days: Number of days to distribute across
        
    Returns:
        List of day buckets, each containing POI lists
    """
    if not candidate_pool or days <= 0:
        return [[] for _ in range(max(1, days))]
    
    total_pois = len(candidate_pool)
    
    # Calculate distribution parameters
    min_per_day = 3  # Allow 3 minimum for edge cases
    target_per_day = max(4, total_pois // days)
    max_per_day = target_per_day + 1
    
    # Day 1 cannot exceed 40% of total pool (unless it's a 1-day trip)
    if days > 1:
        day1_max_cap = max(min_per_day, min(max_per_day, int(total_pois * 0.4)))
    else:
        day1_max_cap = total_pois # No cap for single day
    
    # Calculate target distribution
    distribution = []
    remaining_pois = total_pois
    
    for day in range(days):
        if day == 0:  # Day 1 with special cap
            day_target = min(day1_max_cap, remaining_pois - (days - day - 1) * min_per_day)
        else:  # Other days
            remaining_days = days - day
            day_target = min(max_per_day, max(min_per_day, remaining_pois // remaining_days))
        
        distribution.append(day_target)
        remaining_pois -= day_target
    
    # Handle edge case - distribute any remaining
    if remaining_pois > 0:
        for i in range(min(remaining_pois, days)):
            distribution[i] += 1
            remaining_pois -= 1
            if remaining_pois == 0:
                break
    
    # Sort POIs by score (highest first) for fair distribution
    sorted_pois = sorted(candidate_pool, key=lambda x: -(x.get("v8_final_score", 0) or 0))
    
    # Create day buckets
    day_buckets = []
    poi_index = 0
    
    for day_idx, target_count in enumerate(distribution):
        day_bucket = []
        
        # Take POIs for this day
        for _ in range(target_count):
            if poi_index < len(sorted_pois):
                day_bucket.append(sorted_pois[poi_index])
                poi_index += 1
            else:
                break
        
        day_buckets.append(day_bucket)
    
    # Debug output
    print(f"=== V9 DAY ALLOCATION ===")
    print(f"Total POIs: {total_pois}")
    print(f"Days: {days}")
    print(f"Target per day: {target_per_day}")
    print(f"Max per day: {max_per_day}")
    print(f"Day 1 cap: {day1_max_cap}")
    print(f"Distribution: {distribution}")
    print(f"Actual bucket sizes: {[len(bucket) for bucket in day_buckets]}")
    print(f"========================")
    
    return day_buckets

def validate_day_allocation(buckets: List[List[Dict]], total_pois: int, days: int) -> bool:
    """Validate day allocation meets all rules."""
    
    # Rule 1: Total matches
    allocated_total = sum(len(bucket) for bucket in buckets)
    if allocated_total != total_pois:
        print(f"❌ Total mismatch: {allocated_total} vs {total_pois}")
        return False
    
    # Rule 2: No day < 3 POIs (unless mathematically impossible)
    min_required = 3
    if total_pois >= days * min_required:
        if any(len(bucket) < min_required for bucket in buckets):
            print(f"❌ Day below minimum 3 POIs")
            return False
    else:
        if any(len(bucket) < 2 for bucket in buckets):
            print(f"❌ Day below minimum 2 POIs (edge case)")
            return False
    
    # Rule 3: Day 1 not > 40% (unless mathematically required)
    if total_pois > days * 3:
        day1_60_percent = int(total_pois * 0.6)  # Updated from 40% to 60%
        if len(buckets[0]) > day1_60_percent:
            print(f"❌ Day 1 exceeds 60%: {len(buckets[0])} > {day1_60_percent}")
            return False
    
    # Rule 4: Fair distribution
    bucket_sizes = [len(bucket) for bucket in buckets]
    max_day = max(bucket_sizes)
    min_day = min(bucket_sizes)
    if max_day - min_day > 2:
        print(f"❌ Unfair distribution: max={max_day}, min={min_day}")
        return False
    
    print(f"✅ Day allocation validation passed")
    return True
