"""
V9.7 Validation Layer - Validates itinerary before returning.
"""

from typing import List, Dict, Optional
from services.poi_selector_v97 import validate_pois_v97

def validate_itinerary_v97(itinerary: Dict, pois: List[Dict]) -> Dict:
    """
    Validate itinerary with new requirements.
    
    Reject itinerary if:
    - POIs < 4
    - unique categories < 3
    
    Args:
        itinerary: Generated itinerary
        pois: POI list used for generation
        
    Returns:
        Dictionary with validation results
    """
    print("🔍 VALIDATION LAYER V9.7")
    
    # Basic structure validation
    if not isinstance(itinerary, dict):
        return {
            'valid': False,
            'error': 'Itinerary is not a dictionary',
            'retry': False
        }
    
    if 'days' not in itinerary:
        return {
            'valid': False,
            'error': 'Itinerary missing days',
            'retry': False
        }
    
    days = itinerary['days']
    if not isinstance(days, list) or len(days) == 0:
        return {
            'valid': False,
            'error': 'Invalid days structure',
            'retry': False
        }
    
    # Count total POIs and activities
    total_activities = 0
    total_pois = 0
    all_categories = set()
    
    for day in days:
        if not isinstance(day, dict) or 'activities' not in day:
            continue
        
        activities = day['activities']
        if not isinstance(activities, list):
            continue
        
        for activity in activities:
            total_activities += 1
            
            # Count POIs (non-meal activities)
            if not activity.get('is_meal', False):
                total_pois += 1
                
                # Track categories
                category = activity.get('category', 'unknown')
                all_categories.add(category)
    
    unique_categories = len(all_categories)
    
    print(f"📊 Validation metrics:")
    print(f"  Total activities: {total_activities}")
    print(f"  Total POIs: {total_pois}")
    print(f"  Unique categories: {unique_categories}")
    print(f"  Categories found: {list(all_categories)}")
    
    # Apply validation requirements
    requirements_met = {
        'min_pois': total_pois >= 4,
        'min_categories': unique_categories >= 3
    }
    
    valid = all(requirements_met.values())
    
    print(f"📊 Requirements:")
    print(f"  POIs >= 4: {requirements_met['min_pois']} ({total_pois})")
    print(f"  Categories >= 3: {requirements_met['min_categories']} ({unique_categories})")
    print(f"  Overall valid: {valid}")
    
    return {
        'valid': valid,
        'total_activities': total_activities,
        'total_pois': total_pois,
        'unique_categories': unique_categories,
        'categories_found': list(all_categories),
        'requirements': requirements_met,
        'retry': not valid and (total_pois >= 3 and unique_categories >= 2)  # Allow retry if close to requirements
    }

def retry_poi_selection_v97(pois: List[Dict], target_count: int, days: int = 1) -> List[Dict]:
    """
    Retry POI selection with adjusted parameters.
    
    Args:
        pois: Original POI list
        target_count: Target number of POIs
        days: Number of days
        
    Returns:
        New POI selection
    """
    print("🔄 RETRYING POI SELECTION WITH ADJUSTED PARAMETERS")
    
    # Try with more relaxed selection
    from services.poi_selector_v97 import select_pois_v97
    
    # Increase target count to get more diversity
    retry_target = max(target_count + 2, 6)
    
    # Select POIs again
    retry_pois = select_pois_v97(pois, retry_target, days)
    
    print(f"🔄 Retry selection: {len(retry_pois)} POIs")
    
    return retry_pois

def create_fallback_itinerary_v97(city: str, days: int, pois: List[Dict]) -> Dict:
    """
    Create fallback itinerary when validation fails.
    
    Args:
        city: City name
        days: Number of days
        pois: Available POIs
        
    Returns:
        Fallback itinerary
    """
    print(f"🛡️ CREATING FALLBACK ITINERARY for {city}")
    
    # Use available POIs even if they don't meet requirements
    fallback_pois = pois[:max(4, days * 2)] if pois else []
    
    # Create basic days structure
    fallback_days = []
    
    for day_num in range(1, days + 1):
        # Distribute POIs evenly
        start_idx = (day_num - 1) * 2
        end_idx = start_idx + 2
        day_pois = fallback_pois[start_idx:end_idx]
        
        activities = []
        
        # Add POIs
        for i, poi in enumerate(day_pois):
            activities.append({
                'time': f"{8 + i * 4}:00 AM",
                'duration': "2 hours",
                'name': poi.get('name', f'Point of Interest {i+1}'),
                'description': f"Explore {poi.get('name', 'this location')} in {city}.",
                'location': city,
                'category': poi.get('category', 'landmark'),
                'poi_id': poi.get('id', f'fallback_{i}'),
                'is_meal': False
            })
        
        # Add meals
        if len(activities) > 0:
            activities.insert(len(activities) // 2, {
                'time': "12:00 PM",
                'duration': "1 hour",
                'name': "Lunch",
                'description': f"Enjoy lunch at a local restaurant in {city}.",
                'location': city,
                'category': "food",
                'is_meal': True
            })
        
        activities.append({
            'time': "7:00 PM",
            'duration': "1.5 hours",
            'name': "Dinner",
            'description': f"Enjoy dinner at a local restaurant in {city}.",
            'location': city,
            'category': "food",
            'is_meal': True
        })
        
        fallback_days.append({
            'day': day_num,
            'title': f"Day {day_num}: Exploration of {city}",
            'theme': "City Exploration",
            'activities': activities
        })
    
    fallback_itinerary = {
        'title': f'{city} Explorer — {days} Days Itinerary',
        'destination': city,
        'tagline': f'A curated {days}-day journey through {city}, tailored for exploration.',
        'overview': f'This {days}-day itinerary covers the highlights of {city}. Every activity is selected to provide the best experience.',
        'bestFor': ['exploration', 'culture'],
        'tips': [
            {'icon': '💡', 'tip': 'Check opening hours before visiting attractions.'},
            {'icon': '🌤️', 'tip': 'Check the weather before planning outdoor activities.'},
            {'icon': '💳', 'tip': 'Carry cash for local vendors.'},
            {'icon': '🗣️', 'tip': 'Learn a few local phrases!'}
        ],
        'days': fallback_days,
        'version': 'v9.7-fallback',
        'itinerary_id': None,
        '_backend_ms': 0,
        '_attractions_discovered': len(fallback_pois)
    }
    
    print(f"🛡️ Fallback itinerary created with {len(fallback_pois)} POIs")
    
    return fallback_itinerary
