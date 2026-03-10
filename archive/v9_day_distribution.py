"""
V9 Universal Day Distribution Engine
Provides fair POI allocation across all cities and regions

Rules:
- min_pois_per_day = 4
- ideal_pois_per_day = total_pool // days  
- max_pois_per_day = ideal + 1
- Day 1 cannot consume > 40% of total pool
- No day can have < 3 POIs
"""

from typing import List, Dict, Tuple
import math

def calculate_fair_distribution(total_pois: int, days: int) -> Dict[str, int]:
    """
    Calculate fair POI distribution across days.
    
    Returns:
    {
        'min_per_day': int,
        'ideal_per_day': int, 
        'max_per_day': int,
        'day1_max_cap': int,
        'distribution': List[int]  # POI count per day
    }
    """
    # Base rules
    min_per_day = 3  # Allow 3 minimum for edge cases
    ideal_per_day = max(4, total_pois // days)
    max_per_day = ideal_per_day + 1
    
    # Day 1 cannot consume > 40% of total pool, but must allow minimum
    day1_40_percent = int(total_pois * 0.4)
    day1_max_cap = max(min_per_day, min(max_per_day, day1_40_percent))
    
    # Start with minimum allocation
    distribution = [min_per_day] * days
    remaining_pois = total_pois - sum(distribution)
    
    # Distribute remaining POIs evenly, preferring later days to respect 40% rule
    day_order = list(range(days))
    day_order.reverse()  # Start from last day
    
    for day in day_order:
        if remaining_pois <= 0:
            break
        
        current_day_target = distribution[day]
        max_day_target = max_per_day
        
        if day == 0:  # Day 1 special cap
            max_day_target = day1_max_cap
        
        can_add = min(remaining_pois, max_day_target - current_day_target)
        distribution[day] += can_add
        remaining_pois -= can_add
    
    # If still have remaining (edge case), distribute to any day that can take more
    if remaining_pois > 0:
        for day in range(days):
            if remaining_pois <= 0:
                break
            if distribution[day] < max_per_day:
                can_add = min(remaining_pois, max_per_day - distribution[day])
                distribution[day] += can_add
                remaining_pois -= can_add
    
    return {
        'min_per_day': min_per_day,
        'ideal_per_day': ideal_per_day,
        'max_per_day': max_per_day,
        'day1_max_cap': day1_max_cap,
        'distribution': distribution
    }

def validate_distribution(distribution: List[int], total_pois: int, days: int) -> bool:
    """Validate distribution meets all rules."""
    
    # Rule 1: Total matches
    if sum(distribution) != total_pois:
        return False
    
    # Rule 2: No day < 3 POIs (unless mathematically impossible)
    min_required = 3
    if total_pois >= days * min_required:
        if any(day < min_required for day in distribution):
            return False
    else:
        # For edge cases, allow 2 POIs minimum
        if any(day < 2 for day in distribution):
            return False
    
    # Rule 3: Day 1 not > 40% of total (unless mathematically required)
    day1_40_percent = int(total_pois * 0.4)
    if total_pois > days * 3:  # Only apply if we have enough POIs
        if distribution[0] > day1_40_percent:
            return False
    
    # Rule 4: Fair distribution (no extreme imbalances)
    max_day = max(distribution)
    min_day = min(distribution)
    if max_day - min_day > 2:  # Allow some flexibility
        return False
    
    return True

def print_distribution_summary(distribution_data: Dict[str, any], total_pois: int, days: int):
    """Print distribution summary for debugging."""
    print(f"=== V9 UNIVERSAL DAY DISTRIBUTION ===")
    print(f"Total POIs: {total_pois}")
    print(f"Days: {days}")
    print(f"Min per day: {distribution_data['min_per_day']}")
    print(f"Ideal per day: {distribution_data['ideal_per_day']}")
    print(f"Max per day: {distribution_data['max_per_day']}")
    print(f"Day 1 cap (40% rule): {distribution_data['day1_max_cap']}")
    print(f"Distribution: {distribution_data['distribution']}")
    
    # Validation
    is_valid = validate_distribution(distribution_data['distribution'], total_pois, days)
    print(f"Validation: {'✅ PASS' if is_valid else '❌ FAIL'}")
    print(f"=====================================")

# Test cases
def test_universal_distribution():
    """Test distribution across different scenarios."""
    
    test_cases = [
        (8, 2),   # Varanasi case
        (12, 3),  # Paris case  
        (15, 4),  # Multi-day case
        (6, 2),   # Minimal case
        (20, 5),  # Long trip case
    ]
    
    for total_pois, days in test_cases:
        print(f"\n🧪 Testing: {total_pois} POIs, {days} days")
        dist_data = calculate_fair_distribution(total_pois, days)
        print_distribution_summary(dist_data, total_pois, days)

if __name__ == "__main__":
    test_universal_distribution()
