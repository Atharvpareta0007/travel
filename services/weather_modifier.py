"""
V9 Weather-Aware Scoring Modifier
Adjusts POI scores based on weather conditions

Rules:
- Rain > 60%: Boost indoor, penalize outdoor
- Temperature > 38°C: Penalize afternoon outdoor, boost morning
- Cool weather: Boost walking tours, markets
"""

from typing import List, Dict, Optional
import math

def apply_weather_modifier(scored_pois: List[Dict], weather_data: Dict) -> List[Dict]:
    """
    Apply weather-based score adjustments.
    
    Args:
        scored_pois: List of POIs with v8_final_score
        weather_data: Dict with temperature, rain_probability, uv_index
        
    Returns:
        Modified POI list with adjusted scores
    """
    if not scored_pois or not weather_data:
        return scored_pois
    
    try:
        temperature = weather_data.get('temperature', 25)  # Celsius
        rain_prob = weather_data.get('rain_probability', 0)  # 0-100
        uv_index = weather_data.get('uv_index', 5)  # 1-11
        
        modified_pois = []
        
        for poi in scored_pois:
            modified_poi = poi.copy()
            original_score = poi.get('v8_final_score', 0) or 0
            
            # Calculate weather modifier
            weather_modifier = calculate_weather_modifier(poi, temperature, rain_prob, uv_index)
            
            # Apply modifier multiplicatively
            new_score = original_score * weather_modifier
            modified_poi['v8_final_score'] = round(new_score, 2)
            modified_poi['weather_modifier'] = round(weather_modifier, 3)
            
            modified_pois.append(modified_poi)
        
        print(f"=== V9 WEATHER MODIFIER ===")
        print(f"Temperature: {temperature}°C")
        print(f"Rain Probability: {rain_prob}%")
        print(f"UV Index: {uv_index}")
        print(f"Modified {len(modified_pois)} POI scores")
        print(f"===========================")
        
        return modified_pois
        
    except Exception as e:
        print(f"❌ Weather modifier failed: {e}")
        return scored_pois  # Fallback to original

def calculate_weather_modifier(poi: Dict, temperature: float, rain_prob: float, uv_index: float) -> float:
    """Calculate weather modifier for a single POI."""
    
    modifier = 1.0
    
    # Get POI characteristics
    is_outdoor = is_outdoor_poi(poi)
    is_indoor = is_indoor_poi(poi)
    is_water_related = is_water_activity(poi)
    has_shade = has_shaded_areas(poi)
    optimal_time = get_optimal_visiting_time(poi)
    
    # Rain adjustments
    if rain_prob > 60:
        if is_indoor:
            modifier *= 1.15  # Boost indoor activities
        elif is_outdoor:
            modifier *= 0.75  # Penalize outdoor activities
        elif is_water_related:
            modifier *= 0.6  # Heavily penalize water activities
    
    # Temperature adjustments
    if temperature > 38:  # Very hot
        if is_outdoor and optimal_time == 'afternoon':
            modifier *= 0.7  # Penalize afternoon outdoor
        elif is_outdoor and optimal_time == 'morning':
            modifier *= 1.1  # Boost morning outdoor
        elif has_shade:
            modifier *= 1.05  # Slight boost for shaded areas
    
    elif temperature < 15:  # Cool weather
        if is_walking_tour(poi):
            modifier *= 1.15  # Boost walking tours
        elif is_market(poi):
            modifier *= 1.1  # Boost markets
        elif is_water_related:
            modifier *= 0.8  # Penalize water activities
    
    # UV index adjustments
    if uv_index > 8:  # Very high UV
        if is_outdoor and not has_shade:
            modifier *= 0.85  # Penalize exposed outdoor areas
        elif is_indoor:
            modifier *= 1.05  # Slight boost for indoor
    
    # Ensure modifier stays in reasonable bounds
    modifier = max(0.5, min(1.5, modifier))
    
    return modifier

def is_outdoor_poi(poi: Dict) -> bool:
    """Check if POI is primarily outdoor."""
    outdoor_keywords = {
        'park', 'garden', 'beach', 'ghat', 'lake', 'mountain', 'fort',
        'monument', 'viewpoint', 'scenic', 'trek', 'hiking', 'outdoor'
    }
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    tags = poi.get('tags', {})
    
    # Check name and category
    if any(keyword in name for keyword in outdoor_keywords):
        return True
    if any(keyword in category for keyword in outdoor_keywords):
        return True
    
    # Check tags
    for tag_value in tags.values():
        if isinstance(tag_value, str) and any(keyword in tag_value.lower() for keyword in outdoor_keywords):
            return True
    
    return False

def is_indoor_poi(poi: Dict) -> bool:
    """Check if POI is primarily indoor."""
    indoor_keywords = {
        'museum', 'palace', 'temple', 'church', 'mosque', 'gallery',
        'mall', 'shopping', 'restaurant', 'cafe', 'hotel', 'indoor'
    }
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return (any(keyword in name for keyword in indoor_keywords) or
            any(keyword in category for keyword in indoor_keywords))

def is_water_activity(poi: Dict) -> bool:
    """Check if POI is water-related."""
    water_keywords = {'beach', 'lake', 'river', 'water', 'swimming', 'boating', 'ghat'}
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return any(keyword in name for keyword in water_keywords) or any(keyword in category for keyword in water_keywords)

def has_shaded_areas(poi: Dict) -> bool:
    """Check if POI has shaded areas."""
    shade_keywords = {'temple', 'mosque', 'church', 'palace', 'fort', 'monument'}
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return any(keyword in name for keyword in shade_keywords) or any(keyword in category for keyword in shade_keywords)

def is_walking_tour(poi: Dict) -> bool:
    """Check if POI is suitable for walking."""
    walking_keywords = {'market', 'bazaar', 'old town', 'heritage', 'walking', 'tour'}
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return any(keyword in name for keyword in walking_keywords) or any(keyword in category for keyword in walking_keywords)

def is_market(poi: Dict) -> bool:
    """Check if POI is a market."""
    market_keywords = {'market', 'bazaar', 'shopping'}
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return any(keyword in name for keyword in market_keywords) or any(keyword in category for keyword in market_keywords)

def get_optimal_visiting_time(poi: Dict) -> str:
    """Determine optimal visiting time for POI."""
    
    # Temples and religious sites: morning
    if is_religious_site(poi):
        return 'morning'
    
    # Forts and monuments: morning/evening for photos
    if is_monument(poi):
        return 'morning'
    
    # Markets: afternoon
    if is_market(poi):
        return 'afternoon'
    
    # Beaches: morning/evening
    if is_water_activity(poi):
        return 'morning'
    
    return 'any'

def is_religious_site(poi: Dict) -> bool:
    """Check if POI is a religious site."""
    religious_keywords = {'temple', 'church', 'mosque', 'gurdwara', 'shrine', 'religious'}
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return any(keyword in name for keyword in religious_keywords) or any(keyword in category for keyword in religious_keywords)

def is_monument(poi: Dict) -> bool:
    """Check if POI is a monument."""
    monument_keywords = {'monument', 'fort', 'palace', 'memorial', 'statue'}
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    return any(keyword in name for keyword in monument_keywords) or any(keyword in category for keyword in monument_keywords)

# Mock weather data for testing
def get_mock_weather_data(city: str, season: str = 'summer') -> Dict:
    """Get mock weather data for testing."""
    
    mock_data = {
        'varanasi': {'temperature': 38, 'rain_probability': 20, 'uv_index': 9},
        'paris': {'temperature': 22, 'rain_probability': 40, 'uv_index': 5},
        'goa': {'temperature': 32, 'rain_probability': 70, 'uv_index': 10},
        'rajasthan': {'temperature': 42, 'rain_probability': 10, 'uv_index': 11},
    }
    
    return mock_data.get(city.lower(), {'temperature': 25, 'rain_probability': 30, 'uv_index': 6})
