"""
V9 Prompt-Based Theme Modifier
Adjusts POI scores based on user prompt themes

Supported themes:
- romantic: sunset, riverside, fine dining
- spiritual: religious, ceremonies, meditation
- adventure: parks, treks, water sports
- luxury: 5-star, heritage palaces, fine dining
"""

from typing import List, Dict, Optional
import re

def apply_prompt_modifier(scored_pois: List[Dict], user_prompt: str) -> List[Dict]:
    """
    Apply prompt-based score adjustments.
    
    Args:
        scored_pois: List of POIs with v8_final_score
        user_prompt: User's preference prompt
        
    Returns:
        Modified POI list with adjusted scores
    """
    if not scored_pois or not user_prompt:
        return scored_pois
    
    try:
        # Detect theme from prompt
        theme = detect_theme(user_prompt)
        
        if not theme:
            return scored_pois  # No recognized theme
        
        modified_pois = []
        
        for poi in scored_pois:
            modified_poi = poi.copy()
            original_score = poi.get('v8_final_score', 0) or 0
            
            # Calculate theme modifier
            theme_modifier = calculate_theme_modifier(poi, theme)
            
            # Apply modifier multiplicatively
            new_score = original_score * theme_modifier
            modified_poi['v8_final_score'] = round(new_score, 2)
            modified_poi['theme_modifier'] = round(theme_modifier, 3)
            
            modified_pois.append(modified_poi)
        
        print(f"=== V9 PROMPT MODIFIER ===")
        print(f"Detected Theme: {theme}")
        print(f"Modified {len(modified_pois)} POI scores")
        print(f"========================")
        
        return modified_pois
        
    except Exception as e:
        print(f"❌ Prompt modifier failed: {e}")
        return scored_pois  # Fallback to original

def detect_theme(user_prompt: str) -> Optional[str]:
    """Detect theme from user prompt."""
    
    prompt_lower = user_prompt.lower()
    
    # Theme keywords
    theme_keywords = {
        'romantic': [
            'romantic', 'romance', 'sunset', 'dinner', 'couple', 'honeymoon',
            'date', 'intimate', 'riverside', 'fine dining', 'candlelight'
        ],
        'spiritual': [
            'spiritual', 'meditation', 'temple', 'prayer', 'religious',
            'ceremony', 'ritual', 'peaceful', 'enlightenment', 'yoga'
        ],
        'adventure': [
            'adventure', 'adventurous', 'trek', 'hiking', 'sports',
            'water sports', 'extreme', 'outdoor', 'activity', 'thrill'
        ],
        'luxury': [
            'luxury', 'luxurious', '5-star', 'premium', 'high-end',
            'exclusive', 'fine dining', 'upscale', 'elegant', 'sophisticated'
        ]
    }
    
    # Score each theme
    theme_scores = {}
    
    for theme, keywords in theme_keywords.items():
        score = 0
        for keyword in keywords:
            if keyword in prompt_lower:
                score += 1
        theme_scores[theme] = score
    
    # Return theme with highest score (minimum 1 keyword match)
    best_theme = max(theme_scores.items(), key=lambda x: x[1])
    
    if best_theme[1] >= 1:
        return best_theme[0]
    
    return None

def calculate_theme_modifier(poi: Dict, theme: str) -> float:
    """Calculate theme modifier for a single POI."""
    
    modifier = 1.0
    
    if theme == 'romantic':
        modifier = calculate_romantic_modifier(poi)
    elif theme == 'spiritual':
        modifier = calculate_spiritual_modifier(poi)
    elif theme == 'adventure':
        modifier = calculate_adventure_modifier(poi)
    elif theme == 'luxury':
        modifier = calculate_luxury_modifier(poi)
    
    # Ensure modifier stays in reasonable bounds
    modifier = max(0.8, min(1.5, modifier))
    
    return modifier

def calculate_romantic_modifier(poi: Dict) -> float:
    """Calculate romantic theme modifier."""
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    # Sunset spots
    sunset_keywords = {'sunset', 'viewpoint', 'scenic', 'overlook', 'height', 'hill'}
    if any(keyword in name for keyword in sunset_keywords):
        return 1.25
    
    # Riverside locations
    riverside_keywords = {'river', 'ghat', 'waterfront', 'lake', 'beach'}
    if any(keyword in name for keyword in riverside_keywords):
        return 1.2
    
    # Fine dining
    if 'restaurant' in category and any(keyword in name for keyword in ['fine', 'gourmet', 'upscale']):
        return 1.15
    
    # Gardens and parks
    if 'garden' in name or 'park' in name:
        return 1.1
    
    # Historic/romantic buildings
    romantic_keywords = {'palace', 'castle', 'monument', 'heritage'}
    if any(keyword in name for keyword in romantic_keywords):
        return 1.1
    
    return 1.0

def calculate_spiritual_modifier(poi: Dict) -> float:
    """Calculate spiritual theme modifier."""
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    # Religious sites
    religious_keywords = {
        'temple', 'church', 'mosque', 'gurdwara', 'shrine', 'ashram',
        'monastery', 'spiritual', 'meditation', 'yoga'
    }
    
    if any(keyword in name for keyword in religious_keywords):
        return 1.3
    
    if any(keyword in category for keyword in religious_keywords):
        return 1.25
    
    # Ceremonial/ritual sites
    ceremonial_keywords = {'ceremony', 'ritual', 'prayer', 'worship'}
    if any(keyword in name for keyword in ceremonial_keywords):
        return 1.2
    
    # Peaceful/meditative places
    peaceful_keywords = {'peace', 'quiet', 'meditation', 'garden', 'lake'}
    if any(keyword in name for keyword in peaceful_keywords):
        return 1.1
    
    return 1.0

def calculate_adventure_modifier(poi: Dict) -> float:
    """Calculate adventure theme modifier."""
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    # Natural parks and treks
    adventure_keywords = {
        'park', 'trek', 'hiking', 'trail', 'mountain', 'adventure',
        'sports', 'extreme', 'activity', 'outdoor'
    }
    
    if any(keyword in name for keyword in adventure_keywords):
        return 1.25
    
    if any(keyword in category for keyword in adventure_keywords):
        return 1.2
    
    # Water sports
    water_keywords = {'beach', 'water', 'swimming', 'boating', 'sports'}
    if any(keyword in name for keyword in water_keywords):
        return 1.2
    
    # High places/viewpoints
    if any(keyword in name for keyword in ['viewpoint', 'height', 'peak', 'summit']):
        return 1.15
    
    return 1.0

def calculate_luxury_modifier(poi: Dict) -> float:
    """Calculate luxury theme modifier."""
    
    name = (poi.get('name') or '').lower()
    category = (poi.get('category') or '').lower()
    
    # Luxury accommodations and dining
    luxury_keywords = {
        'luxury', '5-star', 'premium', 'upscale', 'exclusive',
        'fine dining', 'gourmet', 'elegant', 'sophisticated'
    }
    
    if any(keyword in name for keyword in luxury_keywords):
        return 1.3
    
    # Heritage palaces and forts
    heritage_keywords = {'palace', 'fort', 'castle', 'heritage', 'royal'}
    if any(keyword in name for keyword in heritage_keywords):
        return 1.25
    
    # High-end shopping
    if 'shopping' in category and any(keyword in name for keyword in ['mall', 'boutique', 'luxury']):
        return 1.2
    
    # Fine dining restaurants
    if 'restaurant' in category and any(keyword in name for keyword in ['fine', 'gourmet']):
        return 1.2
    
    return 1.0

# Test function
def test_prompt_modifier():
    """Test prompt modifier with sample POIs."""
    
    sample_pois = [
        {'name': 'Sunset Viewpoint', 'category': 'scenic', 'v8_final_score': 80},
        {'name': 'Riverside Restaurant', 'category': 'restaurant', 'v8_final_score': 70},
        {'name': 'Ancient Temple', 'category': 'temple', 'v8_final_score': 90},
        {'name': 'Adventure Park', 'category': 'park', 'v8_final_score': 75},
        {'name': 'Luxury Palace Hotel', 'category': 'hotel', 'v8_final_score': 85},
    ]
    
    test_prompts = [
        "We want a romantic sunset dinner",
        "Looking for spiritual and peaceful places",
        "Need some adventure and outdoor activities",
        "Prefer luxury and fine dining experiences"
    ]
    
    for prompt in test_prompts:
        print(f"\n🧪 Testing prompt: '{prompt}'")
        modified = apply_prompt_modifier(sample_pois, prompt)
        
        for poi in modified:
            if 'theme_modifier' in poi and poi['theme_modifier'] != 1.0:
                print(f"  {poi['name']}: {poi['v8_final_score']} (modifier: {poi['theme_modifier']})")

if __name__ == "__main__":
    test_prompt_modifier()
