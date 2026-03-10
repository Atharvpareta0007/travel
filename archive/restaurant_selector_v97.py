"""
V9.7 Restaurant Selector - Prefers restaurants matching destination country.
"""

from typing import List, Dict, Optional

# Country-to-cuisine mappings
COUNTRY_CUISINE_MAP = {
    'france': ['french', 'bistro', 'creperie', 'patisserie'],
    'italy': ['italian', 'pizzeria', 'trattoria', 'osteria'],
    'spain': ['spanish', 'tapas', 'paella', 'bar'],
    'japan': ['japanese', 'sushi', 'ramen', 'izakaya'],
    'china': ['chinese', 'dim sum', 'peking duck', 'hot pot'],
    'india': ['indian', 'curry', 'tandoori', 'biryani'],
    'mexico': ['mexican', 'tacos', 'quesadilla', 'cantina'],
    'thailand': ['thai', 'pad thai', 'curry', 'street food'],
    'greece': ['greek', 'mediterranean', 'taverna', 'meze'],
    'turkey': ['turkish', 'kebab', 'meze', 'ottoman'],
    'usa': ['american', 'burger', 'bbq', 'diner'],
    'uk': ['british', 'pub', 'fish and chips', 'roast'],
    'germany': ['german', 'biergarten', 'sausage', 'pretzel'],
    'portugal': ['portuguese', 'seafood', 'bacalhau', 'pastelaria'],
    'netherlands': ['dutch', 'pancake', 'stroopwafel', 'bitterballen'],
    'belgium': ['belgian', 'waffle', 'fries', 'chocolate'],
    'switzerland': ['swiss', 'fondue', 'raclette', 'chocolate'],
    'austria': ['austrian', 'wiener', 'schnitzel', 'strudel'],
    'poland': ['polish', 'pierogi', 'kiełbasa', 'bigos'],
    'russia': ['russian', 'borscht', 'pelmeni', 'blini'],
    'south korea': ['korean', 'bbq', 'kimchi', 'bibimbap'],
    'vietnam': ['vietnamese', 'pho', 'banh mi', 'spring rolls'],
    'morocco': ['moroccan', 'tagine', 'couscous', 'mint tea'],
    'egypt': ['egyptian', 'kebab', 'ful medames', 'koshary'],
    'brazil': ['brazilian', 'churrasco', 'feijoada', 'caipirinha'],
    'argentina': ['argentinian', 'asado', 'empanada', 'malbec'],
    'chile': ['chilean', 'empanada', 'pastel de choclo', 'pisco sour'],
    'peru': ['peruvian', 'ceviche', 'lomo saltado', 'pisco sour'],
    'colombia': ['colombian', 'arepa', 'bandeja paisa', 'aguapanela'],
    'australia': ['australian', 'barbecue', 'meat pie', 'flat white'],
    'new zealand': ['new zealand', 'kiwi', 'pavlova', 'flat white']
}

def get_country_from_city(city: str) -> Optional[str]:
    """
    Get country code from city name.
    
    Args:
        city: City name
        
    Returns:
        Country name or None
    """
    # Simple city-to-country mapping (can be expanded)
    city_country_map = {
        'paris': 'france',
        'london': 'uk',
        'rome': 'italy',
        'madrid': 'spain',
        'barcelona': 'spain',
        'berlin': 'germany',
        'amsterdam': 'netherlands',
        'brussels': 'belgium',
        'vienna': 'austria',
        'prague': 'czech republic',
        'budapest': 'hungary',
        'warsaw': 'poland',
        'moscow': 'russia',
        'athens': 'greece',
        'istanbul': 'turkey',
        'tokyo': 'japan',
        'osaka': 'japan',
        'kyoto': 'japan',
        'beijing': 'china',
        'shanghai': 'china',
        'hong kong': 'china',
        'seoul': 'south korea',
        'bangkok': 'thailand',
        'singapore': 'singapore',
        'mumbai': 'india',
        'new delhi': 'india',
        'jakarta': 'indonesia',
        'manila': 'philippines',
        'kuala lumpur': 'malaysia',
        'ho chi minh city': 'vietnam',
        'mexico city': 'mexico',
        'buenos aires': 'argentina',
        'sao paulo': 'brazil',
        'rio de janeiro': 'brazil',
        'santiago': 'chile',
        'lima': 'peru',
        'bogota': 'colombia',
        'caracas': 'venezuela',
        'new york': 'usa',
        'los angeles': 'usa',
        'chicago': 'usa',
        'miami': 'usa',
        'toronto': 'canada',
        'vancouver': 'canada',
        'montreal': 'canada',
        'sydney': 'australia',
        'melbourne': 'australia',
        'auckland': 'new zealand',
        'wellington': 'new zealand',
        'cairo': 'egypt',
        'casablanca': 'morocco',
        'cape town': 'south africa',
        'dubai': 'uae',
        'tel aviv': 'israel',
        'istanbul': 'turkey',
        'stockholm': 'sweden',
        'copenhagen': 'denmark',
        'oslo': 'norway',
        'helsinki': 'finland',
        'reykjavik': 'iceland',
        'dublin': 'ireland',
        'lisbon': 'portugal',
        'zurich': 'switzerland',
        'geneva': 'switzerland'
    }
    
    return city_country_map.get(city.lower())

def prefer_local_cuisine(restaurants: List[Dict], city: str) -> List[Dict]:
    """
    Prefer restaurants whose cuisine matches destination country.
    Apply score penalty for non-preferred cuisines.
    
    Args:
        restaurants: List of restaurants
        city: City name
        
    Returns:
        Restaurants with local cuisine preference applied
    """
    if not restaurants:
        return restaurants
    
    country = get_country_from_city(city)
    if not country:
        print(f"🍽️ No country mapping found for {city}, using original restaurant order")
        return restaurants
    
    preferred_cuisines = COUNTRY_CUISINE_MAP.get(country.lower(), [])
    if not preferred_cuisines:
        print(f"🍽️ No cuisine preferences found for {country}, using original restaurant order")
        return restaurants
    
    print(f"🍽️ PREFERING LOCAL CUISINE for {city.title()}, {country.title()}")
    print(f"  Preferred cuisines: {preferred_cuisines}")
    
    # Separate restaurants by preference and apply score adjustments
    preferred_restaurants = []
    other_restaurants = []
    
    for restaurant in restaurants:
        # Handle None values safely
        restaurant_name = restaurant.get('name', '') or ''
        restaurant_name = str(restaurant_name).lower()
        
        restaurant_cuisine = restaurant.get('cuisine', '') or ''
        restaurant_cuisine = str(restaurant_cuisine).lower()
        
        restaurant_tags = restaurant.get('tags', {}) or {}
        
        # Check if restaurant matches preferred cuisine
        is_preferred = False
        
        # Check cuisine field
        if restaurant_cuisine:
            for pref_cuisine in preferred_cuisines:
                if pref_cuisine in restaurant_cuisine:
                    is_preferred = True
                    break
        
        # Check name for cuisine keywords
        if not is_preferred:
            for pref_cuisine in preferred_cuisines:
                if pref_cuisine in restaurant_name:
                    is_preferred = True
                    break
        
        # Check tags for cuisine keywords
        if not is_preferred:
            for tag_key, tag_value in restaurant_tags.items():
                if isinstance(tag_value, str):
                    tag_value = tag_value.lower()
                    for pref_cuisine in preferred_cuisines:
                        if pref_cuisine in tag_value:
                            is_preferred = True
                            break
                if is_preferred:
                    break
        
        # Apply score adjustments
        if is_preferred:
            preferred_restaurants.append(restaurant)
            print(f"  ✓ Preferred: {restaurant.get('name', 'Unknown')} ({restaurant_cuisine})")
        else:
            # Apply 0.5 score penalty for non-matching cuisine
            restaurant['score_penalty'] = 0.5
            other_restaurants.append(restaurant)
            print(f"  ⚠️ Non-preferred: {restaurant.get('name', 'Unknown')} ({restaurant_cuisine}) - score penalty applied")
    
    # Combine: preferred restaurants first, then others
    enhanced_restaurants = preferred_restaurants + other_restaurants
    
    print(f"🍽️ Restaurant preference applied: {len(preferred_restaurants)} preferred + {len(other_restaurants)} other = {len(enhanced_restaurants)} total")
    
    return enhanced_restaurants

def select_restaurants_v97(restaurants: List[Dict], city: str, count: int = 10) -> List[Dict]:
    """
    V9.7 Restaurant selection with cuisine preference prioritization.
    
    Args:
        restaurants: List of restaurants with scores
        city: City name
        count: Number of restaurants to select
        
    Returns:
        Selected restaurants with local cuisine preference
    """
    if not restaurants:
        print("🍽️ No restaurants available for selection")
        return []
    
    print(f"🍽️ SELECTING {count} RESTAURANTS for {city.title()}")
    
    # Step 1: Apply local cuisine preference
    preferred_restaurants = prefer_local_cuisine(restaurants, city)
    
    # Step 2: Sort by score (accounting for penalties)
    for restaurant in preferred_restaurants:
        base_score = restaurant.get('score', 0)
        penalty = restaurant.get('score_penalty', 1.0)
        restaurant['final_score'] = base_score * penalty
    
    preferred_restaurants.sort(key=lambda r: r.get('final_score', 0), reverse=True)
    
    # Step 3: Separate preferred and non-preferred restaurants
    country = get_country_from_city(city)
    preferred_cuisines = COUNTRY_CUISINE_MAP.get(country.lower(), [])
    
    preferred_list = []
    non_preferred_list = []
    
    for restaurant in preferred_restaurants:
        cuisine = restaurant.get('cuisine', '') or ''
        cuisine = str(cuisine).lower()
        name = restaurant.get('name', '') or ''
        name = str(name).lower()
        
        # Check if restaurant matches preferred cuisine
        is_preferred = False
        if cuisine:
            for pref_cuisine in preferred_cuisines:
                if pref_cuisine in cuisine:
                    is_preferred = True
                    break
        
        if not is_preferred:
            for pref_cuisine in preferred_cuisines:
                if pref_cuisine in name:
                    is_preferred = True
                    break
        
        if is_preferred:
            preferred_list.append(restaurant)
        else:
            non_preferred_list.append(restaurant)
    
    print(f"🍽️ Restaurant classification:")
    print(f"  Preferred cuisines: {preferred_cuisines}")
    print(f"  Preferred restaurants: {len(preferred_list)}")
    print(f"  Non-preferred restaurants: {len(non_preferred_list)}")
    
    # Step 4: Select restaurants with preference prioritization
    selected = []
    
    # First, select from preferred restaurants
    for restaurant in preferred_list:
        if len(selected) >= count:
            break
        selected.append(restaurant)
        print(f"  ✓ Selected preferred: {restaurant.get('name', 'Unknown')} ({restaurant.get('cuisine', 'Unknown')})")
    
    # If still need more, select from non-preferred restaurants
    if len(selected) < count:
        remaining = count - len(selected)
        print(f"🍽️ Need {remaining} more restaurants from non-preferred list")
        
        for restaurant in non_preferred_list:
            if len(selected) >= count:
                break
            selected.append(restaurant)
            print(f"  ⚠️ Selected non-preferred: {restaurant.get('name', 'Unknown')} ({restaurant.get('cuisine', 'Unknown')})")
    
    print(f"🍽️ Final selection: {len(selected)} restaurants")
    print(f"  Preferred: {sum(1 for r in selected if r in preferred_list)}")
    print(f"  Non-preferred: {sum(1 for r in selected if r in non_preferred_list)}")
    
    return selected

def get_restaurant_selection_stats(restaurants: List[Dict], city: str) -> Dict:
    """
    Get restaurant selection statistics.
    
    Args:
        restaurants: List of restaurants
        city: City name
        
    Returns:
        Dictionary with selection statistics
    """
    country = get_country_from_city(city)
    preferred_cuisines = COUNTRY_CUISINE_MAP.get(country.lower(), []) if country else []
    
    stats = {
        'city': city,
        'country': country,
        'preferred_cuisines': preferred_cuisines,
        'total_restaurants': len(restaurants),
        'preferred_count': 0,
        'other_count': 0,
        'cuisine_breakdown': {}
    }
    
    for restaurant in restaurants:
        restaurant_cuisine = restaurant.get('cuisine', 'unknown').lower()
        
        # Check if preferred
        is_preferred = False
        if preferred_cuisines:
            for pref_cuisine in preferred_cuisines:
                if pref_cuisine in restaurant_cuisine:
                    is_preferred = True
                    break
        
        if is_preferred:
            stats['preferred_count'] += 1
        else:
            stats['other_count'] += 1
        
        # Track cuisine breakdown
        stats['cuisine_breakdown'][restaurant_cuisine] = stats['cuisine_breakdown'].get(restaurant_cuisine, 0) + 1
    
    return stats
