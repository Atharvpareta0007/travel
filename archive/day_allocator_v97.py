"""
V9.7 Day Allocator - Fixed algorithm to prevent negative distributions.
"""

from typing import List, Dict

def allocate_pois_to_days_v97(pois: List[Dict], days: int) -> List[List[Dict]]:
    """
    Allocate POIs to days with fixed algorithm.
    
    Uses: per_day = max(3, total_pois // days)
    
    Args:
        pois: List of POIs to allocate
        days: Number of days
        
    Returns:
        List of POI lists for each day
    """
    if not pois or days <= 0:
        return [[] for _ in range(days)]
    
    total_pois = len(pois)
    
    # Fixed calculation: per_day = max(3, total_pois // days)
    per_day = max(3, total_pois // days)
    
    print(f"📅 DAY ALLOCATION V9.7")
    print(f"Total POIs: {total_pois}")
    print(f"Days: {days}")
    print(f"Per day: {per_day} (max(3, {total_pois}//{days}))")
    
    # Calculate distribution
    distribution = []
    remaining_pois = total_pois
    
    for day in range(days):
        if day == days - 1:
            # Last day gets all remaining POIs
            day_count = remaining_pois
        else:
            # Other days get per_day or remaining, whichever is smaller
            day_count = min(per_day, remaining_pois)
        
        distribution.append(day_count)
        remaining_pois -= day_count
    
    print(f"Distribution: {distribution}")
    print(f"Total allocated: {sum(distribution)}")
    
    # Validate no negative distributions
    if any(count < 0 for count in distribution):
        print("❌ NEGATIVE DISTRIBUTION DETECTED - FIXING")
        # Fallback: distribute evenly
        base_per_day = total_pois // days
        remainder = total_pois % days
        
        distribution = []
        for day in range(days):
            day_count = base_per_day + (1 if day < remainder else 0)
            distribution.append(day_count)
        
        print(f"Fallback distribution: {distribution}")
    
    # Allocate POIs to days
    allocated_days = []
    start_idx = 0
    
    for day, count in enumerate(distribution):
        if count <= 0:
            allocated_days.append([])
            continue
            
        end_idx = start_idx + count
        day_pois = pois[start_idx:end_idx]
        allocated_days.append(day_pois)
        start_idx = end_idx
    
    print(f"✅ Allocated {len(allocated_days)} days")
    for i, day_pois in enumerate(allocated_days):
        print(f"  Day {i+1}: {len(day_pois)} POIs")
    
    return allocated_days

def validate_day_allocation_v97(allocation: List[List[Dict]], days: int) -> Dict:
    """
    Validate day allocation.
    
    Args:
        allocation: List of POI lists for each day
        days: Expected number of days
        
    Returns:
        Dictionary with validation results
    """
    if len(allocation) != days:
        return {
            'valid': False,
            'error': f'Allocation length {len(allocation)} != days {days}'
        }
    
    total_pois = sum(len(day_pois) for day_pois in allocation)
    min_per_day = min(len(day_pois) for day_pois in allocation) if allocation else 0
    
    # Check minimum requirements
    valid = total_pois >= 4 and min_per_day >= 0
    
    return {
        'valid': valid,
        'total_pois': total_pois,
        'days': days,
        'min_per_day': min_per_day,
        'max_per_day': max(len(day_pois) for day_pois in allocation) if allocation else 0,
        'distribution': [len(day_pois) for day_pois in allocation]
    }
