"""
V9.7 Landmark Injection Layer - Injects iconic landmarks for known cities.
"""

import re
from typing import List, Dict

# Iconic landmarks for major cities
ICONIC_LANDMARKS = {
    'paris': [
        {
            'name': 'Eiffel Tower',
            'category': 'landmark',
            'description': 'Iconic iron lattice tower and symbol of Paris',
            'lat': 48.8584,
            'lon': 2.2945,
            'importance': 1000,
            'authority_score': 1000,
            'tags': {'tourism': 'attraction', 'historic': 'monument'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Louvre Museum',
            'category': 'museum',
            'description': 'World\'s largest art museum and historic monument',
            'lat': 48.8606,
            'lon': 2.3376,
            'importance': 950,
            'authority_score': 950,
            'tags': {'tourism': 'museum', 'historic': 'museum'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Montmartre',
            'category': 'culture',
            'description': 'Historic hilltop neighborhood with artistic heritage',
            'lat': 48.8867,
            'lon': 2.3431,
            'importance': 900,
            'authority_score': 900,
            'tags': {'tourism': 'attraction', 'historic': 'district'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Seine River Walk',
            'category': 'experience',
            'description': 'Scenic walk along the historic Seine River',
            'lat': 48.8566,
            'lon': 2.3522,
            'importance': 850,
            'authority_score': 850,
            'tags': {'tourism': 'attraction', 'waterway': 'river'},
            'source': 'landmark_injection'
        }
    ],
    'london': [
        {
            'name': 'Big Ben',
            'category': 'landmark',
            'description': 'Iconic clock tower and symbol of London',
            'lat': 51.5007,
            'lon': -0.1246,
            'importance': 1000,
            'authority_score': 1000,
            'tags': {'tourism': 'attraction', 'historic': 'monument'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Tower of London',
            'category': 'landmark',
            'description': 'Historic castle and UNESCO World Heritage Site',
            'lat': 51.5081,
            'lon': -0.0759,
            'importance': 950,
            'authority_score': 950,
            'tags': {'tourism': 'attraction', 'historic': 'castle'},
            'source': 'landmark_injection'
        },
        {
            'name': 'British Museum',
            'category': 'museum',
            'description': 'World-famous museum of art and culture',
            'lat': 51.5194,
            'lon': -0.1270,
            'importance': 900,
            'authority_score': 900,
            'tags': {'tourism': 'museum', 'historic': 'museum'},
            'source': 'landmark_injection'
        }
    ],
    'new york': [
        {
            'name': 'Statue of Liberty',
            'category': 'landmark',
            'description': 'Iconic symbol of freedom and democracy',
            'lat': 40.6892,
            'lon': -74.0445,
            'importance': 1000,
            'authority_score': 1000,
            'tags': {'tourism': 'attraction', 'historic': 'monument'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Empire State Building',
            'category': 'landmark',
            'description': 'Iconic Art Deco skyscraper and observation deck',
            'lat': 40.7484,
            'lon': -73.9857,
            'importance': 950,
            'authority_score': 950,
            'tags': {'tourism': 'attraction', 'building': 'skyscraper'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Central Park',
            'category': 'park',
            'description': 'Famous urban park in the heart of Manhattan',
            'lat': 40.7829,
            'lon': -73.9654,
            'importance': 900,
            'authority_score': 900,
            'tags': {'leisure': 'park', 'tourism': 'attraction'},
            'source': 'landmark_injection'
        }
    ],
    'rome': [
        {
            'name': 'Colosseum',
            'category': 'landmark',
            'description': 'Ancient amphitheatre and symbol of Imperial Rome',
            'lat': 41.8902,
            'lon': 12.4922,
            'importance': 1000,
            'authority_score': 1000,
            'tags': {'tourism': 'attraction', 'historic': 'archaeological_site'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Vatican City',
            'category': 'religious',
            'description': 'Independent city-state and Catholic Church headquarters',
            'lat': 41.9029,
            'lon': 12.4534,
            'importance': 950,
            'authority_score': 950,
            'tags': {'tourism': 'attraction', 'amenity': 'place_of_worship'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Trevi Fountain',
            'category': 'landmark',
            'description': 'Iconic Baroque fountain and popular tourist attraction',
            'lat': 41.9009,
            'lon': 12.4833,
            'importance': 900,
            'authority_score': 900,
            'tags': {'tourism': 'attraction', 'historic': 'monument'},
            'source': 'landmark_injection'
        }
    ],
    'tokyo': [
        {
            'name': 'Tokyo Tower',
            'category': 'landmark',
            'description': 'Iconic communications and observation tower',
            'lat': 35.6586,
            'lon': 139.7454,
            'importance': 1000,
            'authority_score': 1000,
            'tags': {'tourism': 'attraction', 'building': 'tower'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Senso-ji Temple',
            'category': 'religious',
            'description': 'Ancient Buddhist temple in Asakusa district',
            'lat': 35.7148,
            'lon': 139.7967,
            'importance': 950,
            'authority_score': 950,
            'tags': {'tourism': 'attraction', 'amenity': 'place_of_worship'},
            'source': 'landmark_injection'
        },
        {
            'name': 'Shibuya Crossing',
            'category': 'experience',
            'description': 'World\'s busiest pedestrian crossing',
            'lat': 35.6598,
            'lon': 139.7006,
            'importance': 900,
            'authority_score': 900,
            'tags': {'tourism': 'attraction', 'highway': 'crossing'},
            'source': 'landmark_injection'
        }
    ]
}

def create_slug(name: str) -> str:
    """Create URL-friendly slug from landmark name."""
    # Convert to lowercase and replace spaces/spaces with hyphens
    slug = re.sub(r'[^\w\s-]', '', name.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug.strip('-')

def inject_iconic_landmarks(pois: List[Dict], city: str) -> List[Dict]:
    """
    Inject iconic landmarks for known cities.
    
    Args:
        pois: Existing POI list
        city: City name (lowercase)
        
    Returns:
        Enhanced POI list with iconic landmarks
    """
    city_lower = city.lower()
    
    # Check if city has iconic landmarks
    if city_lower not in ICONIC_LANDMARKS:
        return pois
    
    landmarks = ICONIC_LANDMARKS[city_lower]
    
    print(f"🏛️ INJECTING ICONIC LANDMARKS for {city.title()}")
    print(f"  Adding {len(landmarks)} iconic landmarks")
    
    # Check if landmarks already exist in POIs
    existing_names = {poi.get('name', '').lower() for poi in pois}
    
    injected_landmarks = []
    for landmark in landmarks:
        if landmark['name'].lower() not in existing_names:
            # Create a copy to avoid modifying the original
            landmark_copy = landmark.copy()
            
            # Assign synthetic ID and remove old 'id' field if present
            slug = create_slug(landmark_copy['name'])
            landmark_copy['poi_id'] = f"iconic_{slug}"
            
            # Remove any 'id' field to ensure only 'poi_id' is used
            if 'id' in landmark_copy:
                del landmark_copy['id']
            
            injected_landmarks.append(landmark_copy)
            print(f"  ✓ Injected: {landmark_copy['name']} (ID: {landmark_copy['poi_id']})")
        else:
            print(f"  ⚠️ Already exists: {landmark['name']}")
    
    # Combine existing POIs with injected landmarks
    enhanced_pois = pois + injected_landmarks
    
    print(f"🏛️ Enhanced POI list: {len(pois)} → {len(enhanced_pois)} POIs")
    
    return enhanced_pois

def get_landmark_injection_stats(city: str) -> Dict:
    """
    Get landmark injection statistics for a city.
    
    Args:
        city: City name
        
    Returns:
        Dictionary with injection statistics
    """
    city_lower = city.lower()
    
    if city_lower not in ICONIC_LANDMARKS:
        return {
            'has_landmarks': False,
            'landmarks_count': 0,
            'city': city
        }
    
    landmarks = ICONIC_LANDMARKS[city_lower]
    
    return {
        'has_landmarks': True,
        'landmarks_count': len(landmarks),
        'city': city,
        'landmarks': [landmark['name'] for landmark in landmarks],
        'categories': list(set(landmark['category'] for landmark in landmarks))
    }
