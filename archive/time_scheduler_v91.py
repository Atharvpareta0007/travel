"""
V9.1 Time-of-Day Intelligence Layer
Intelligently reorders daily POIs based on time suitability, weather, and prompts

Rules:
- MUST NOT change POI selection
- MUST NOT change scoring  
- MUST NOT remove anchors
- MUST NOT reduce POI count
- MUST ONLY reorder within a day
"""

from typing import List, Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

# Time slot structure
TIME_SLOTS = [
    "morning",
    "late_morning", 
    "afternoon",
    "evening",
    "night"
]

# Slot acceptance mapping
SLOT_ACCEPTANCE = {
    "morning": ["morning"],
    "late_morning": ["morning", "flex"],
    "afternoon": ["afternoon"],
    "evening": ["evening"],
    "night": ["dining"]  # Only for restaurants
}

def classify_time_bucket(poi: Dict) -> str:
    """
    V9.3 Feature 5: Time of Day Intelligence.
    
    Morning: viewpoints, parks, religious sites
    Late morning: museums, heritage sites
    Afternoon: markets, neighborhood exploration
    Evening: waterfront, sunset locations, night markets
    Night: food, entertainment, street markets
    """
    name = (poi.get("name") or "").lower()
    group = (poi.get("travel_group") or "").lower()
    category = (poi.get("category") or "").lower()
    tags = poi.get("tags", {})
    
    # 1. Morning (viewpoints, parks, religious sites)
    if group == "viewpoint" or category == "viewpoint" or tags.get("tourism") == "viewpoint":
        return "morning"
    if group == "nature" or category in ["park", "garden"] or tags.get("tourism") in ["zoo", "theme_park"]:
        return "morning"
    if group == "religious" or poi.get("is_religious"):
        return "morning"
        
    # 2. Late Morning (museums, heritage sites)
    if group == "museum" or category == "museum" or tags.get("tourism") == "museum":
        return "late_morning"
    if group == "landmark" or category in ["palace", "castle", "fort", "monument"] or tags.get("historic"):
        return "late_morning"
        
    # 3. Afternoon (markets, neighborhood exploration)
    if group == "market" or category == "market" or "market" in name:
        return "afternoon"
    if any(word in name for word in ["district", "quarter", "neighborhood", "exploration"]):
        return "afternoon"
        
    # 4. Evening (waterfront, sunset locations, night markets)
    if any(word in name for word in ["ghat", "river", "beach", "waterfront", "promenade", "sunset"]):
        return "evening"
    if "night market" in name:
        return "evening"
        
    # 5. Night (food, entertainment, street markets)
    if category in ["food", "restaurant", "cafe"] or group == "food":
        return "night"
    if any(word in name for word in ["theatre", "entertainment", "club", "bar", "night"]):
        return "night"
        
    # Experience fallback (handle Feature 4 virtual experiences)
    if group == "experience":
        if any(word in name.lower() for word in ["food", "market", "sunset", "ritual", "aarti"]): return "evening"
        if any(word in name.lower() for word in ["ritual", "spiritual", "temple"]): return "morning"
        return "afternoon"
        
    return "flex"

def apply_weather_time_shift(day_pois: List[Dict], weather_data: Dict) -> List[Dict]:
    """
    Adjust POI time preferences based on weather conditions.
    """
    if not weather_data:
        return day_pois
    
    temperature = weather_data.get('temperature', 25)
    rain_prob = weather_data.get('rain_probability', 0)
    
    modified_pois = []
    
    for poi in day_pois:
        modified_poi = poi.copy()
        original_bucket = poi.get("time_bucket", classify_time_bucket(poi))
        
        # Hot weather adjustments
        if temperature > 38:
            if original_bucket == "morning" and is_outdoor_poi(poi):
                # Keep outdoor activities in morning
                modified_poi["time_bucket"] = "morning"
            elif original_bucket == "afternoon" and is_outdoor_poi(poi):
                # Move outdoor to evening if possible
                modified_poi["time_bucket"] = "evening"
            elif is_indoor_poi(poi):
                # Prioritize indoor for afternoon
                modified_poi["time_bucket"] = "afternoon"
        
        # Rain adjustments
        elif rain_prob > 60:
            if is_outdoor_poi(poi) and not has_cover(poi):
                # Demote uncovered outdoor activities
                modified_poi["time_bucket"] = "flex"
            elif is_indoor_poi(poi):
                # Prioritize indoor activities
                if original_bucket == "flex":
                    modified_poi["time_bucket"] = "afternoon"
        
        else:
            modified_poi["time_bucket"] = original_bucket
        
        modified_pois.append(modified_poi)
    
    return modified_pois

def apply_prompt_time_shift(day_pois: List[Dict], user_prompt: str) -> List[Dict]:
    """
    Adjust POI time preferences based on user prompt context.
    """
    if not user_prompt:
        return day_pois
    
    prompt_lower = user_prompt.lower()
    modified_pois = []
    
    for poi in day_pois:
        modified_poi = poi.copy()
        original_bucket = poi.get("time_bucket", classify_time_bucket(poi))
        name = (poi.get("name") or "").lower()
        
        # Romantic prompt
        if "romantic" in prompt_lower or "romance" in prompt_lower:
            if any(word in name for word in ["sunset", "viewpoint", "waterfront", "beach", "river"]):
                modified_poi["time_bucket"] = "evening"
            elif "restaurant" in poi.get("category", "").lower() and any(word in name for word in ["fine", "gourmet"]):
                modified_poi["time_bucket"] = "night"
        
        # Spiritual prompt
        elif "spiritual" in prompt_lower or "meditation" in prompt_lower:
            if is_religious_site(poi):
                # Morning or evening for spiritual sites
                modified_poi["time_bucket"] = "morning" if "morning" in name else "evening"
        
        # Adventure prompt
        elif "adventure" in prompt_lower or "outdoor" in prompt_lower:
            if is_outdoor_poi(poi):
                modified_poi["time_bucket"] = "morning"
        
        # Luxury prompt
        elif "luxury" in prompt_lower or "premium" in prompt_lower:
            if "restaurant" in poi.get("category", "").lower():
                modified_poi["time_bucket"] = "night"
            elif any(word in name for word in ["palace", "heritage", "premium"]):
                modified_poi["time_bucket"] = "late_morning"
        
        else:
            modified_poi["time_bucket"] = original_bucket
        
        modified_pois.append(modified_poi)
    
    return modified_pois

def reorder_day(day_pois: List[Dict], weather_data: Optional[Dict] = None, 
                user_prompt: Optional[str] = None, debug: bool = False) -> List[Dict]:
    """
    Main reordering algorithm for a day's POIs.
    
    Args:
        day_pois: List of POI dictionaries for the day
        weather_data: Weather information for time adjustments
        user_prompt: User preference prompt for time adjustments
        debug: Enable debug logging
        
    Returns:
        Reordered list of POIs
    """
    try:
        if not day_pois:
            return day_pois
        
        # Step 1: Identify and lock anchor
        anchor = find_anchor_poi(day_pois)
        anchor_name = anchor.get("name", "None") if anchor else "None"
        
        # Step 2: Classify time buckets
        for poi in day_pois:
            poi["time_bucket"] = classify_time_bucket(poi)
        
        # Step 3: Apply weather shift
        if weather_data:
            day_pois = apply_weather_time_shift(day_pois, weather_data)
        
        # Step 4: Apply prompt shift
        if user_prompt:
            day_pois = apply_prompt_time_shift(day_pois, user_prompt)
        
        # Step 5: Separate anchor and others
        if anchor:
            anchor_poi = anchor
            other_pois = [p for p in day_pois if p != anchor]
        else:
            anchor_poi = None
            other_pois = day_pois
        
        # Step 6: Create slot buckets
        slot_buckets = {slot: [] for slot in TIME_SLOTS}
        
        # Step 7: Fill slots
        for poi in other_pois:
            bucket = poi.get("time_bucket", "flex")
            placed = False
            
            # Try to place in preferred slots
            for slot in TIME_SLOTS:
                if slot == "night":  # Skip night slot for POIs (only for restaurants)
                    continue
                    
                accepted_buckets = SLOT_ACCEPTANCE.get(slot, [])
                if bucket in accepted_buckets:
                    slot_buckets[slot].append(poi)
                    placed = True
                    break
            
            # If not placed, add to flex (late_morning accepts flex)
            if not placed:
                slot_buckets["late_morning"].append(poi)
        
        # Step 8: Build final order
        final_order = []
        
        # Add anchor first (morning slot)
        if anchor_poi:
            final_order.append(anchor_poi)
        
        # Add POIs from each slot in order
        for slot in TIME_SLOTS:
            if slot == "night":  # Skip night - handled by meal injector
                continue
                
            slot_pois = slot_buckets[slot]
            # Sort by score within each slot
            slot_pois.sort(key=lambda x: x.get("v8_final_score", 0), reverse=True)
            final_order.extend(slot_pois)
        
        # Debug logging
        if debug:
            print("=== V9.1 TIME SCHEDULER ===")
            print(f"Anchor: {anchor_name}")
            print(f"Morning: {len(slot_buckets['morning'])} POIs")
            print(f"Late Morning: {len(slot_buckets['late_morning'])} POIs")
            print(f"Afternoon: {len(slot_buckets['afternoon'])} POIs")
            print(f"Evening: {len(slot_buckets['evening'])} POIs")
            print(f"Final order: {[p.get('name', 'Unknown') for p in final_order]}")
            print("========================")
        
        return final_order
        
    except Exception as e:
        logger.warning(f"V9.1 Time scheduling failed: {e}")
        return day_pois  # Fallback to original order

def find_anchor_poi(day_pois: List[Dict]) -> Optional[Dict]:
    """Find the anchor POI (highest score)."""
    if not day_pois:
        return None
    
    return max(day_pois, key=lambda x: x.get("v8_final_score", 0) or 0)

# Helper functions for classification
def is_outdoor_poi(poi: Dict) -> bool:
    """Check if POI is primarily outdoor."""
    outdoor_keywords = {
        'park', 'garden', 'beach', 'ghat', 'lake', 'mountain', 'fort',
        'monument', 'viewpoint', 'scenic', 'trek', 'outdoor'
    }
    
    name = (poi.get("name") or "").lower()
    category = (poi.get("category") or "").lower()
    
    return any(keyword in name for keyword in outdoor_keywords) or any(keyword in category for keyword in outdoor_keywords)

def is_indoor_poi(poi: Dict) -> bool:
    """Check if POI is primarily indoor."""
    indoor_keywords = {
        'museum', 'palace', 'temple', 'church', 'mosque', 'gallery',
        'mall', 'shopping', 'restaurant', 'cafe', 'indoor'
    }
    
    name = (poi.get("name") or "").lower()
    category = (poi.get("category") or "").lower()
    
    return any(keyword in name for keyword in indoor_keywords) or any(keyword in category for keyword in indoor_keywords)

def has_cover(poi: Dict) -> bool:
    """Check if POI has covered areas."""
    cover_keywords = {'temple', 'mosque', 'church', 'palace', 'fort', 'monument'}
    
    name = (poi.get("name") or "").lower()
    category = (poi.get("category") or "").lower()
    
    return any(keyword in name for keyword in cover_keywords) or any(keyword in category for keyword in cover_keywords)

def is_religious_site(poi: Dict) -> bool:
    """Check if POI is a religious site."""
    religious_keywords = {'temple', 'church', 'mosque', 'gurdwara', 'shrine', 'ashram'}
    
    name = (poi.get("name") or "").lower()
    category = (poi.get("category") or "").lower()
    
    return any(keyword in name for keyword in religious_keywords) or any(keyword in category for keyword in religious_keywords)

# Test function
def test_time_scheduler():
    """Test time scheduler with sample POIs."""
    
    sample_pois = [
        {'name': 'Eiffel Tower', 'category': 'monument', 'v8_final_score': 95},
        {'name': 'Louvre Museum', 'category': 'museum', 'v8_final_score': 90},
        {'name': 'Seine River Cruise', 'category': 'cruise', 'v8_final_score': 85},
        {'name': 'Notre Dame Cathedral', 'category': 'church', 'v8_final_score': 88},
        {'name': 'Champs-Élysées', 'category': 'street', 'v8_final_score': 80},
    ]
    
    print("🧪 Testing V9.1 Time Scheduler")
    
    # Test basic classification
    reordered = reorder_day(sample_pois, debug=True)
    print(f"Basic order: {[p['name'] for p in reordered]}")
    
    # Test with weather
    hot_weather = {'temperature': 40, 'rain_probability': 10}
    reordered_hot = reorder_day(sample_pois, weather_data=hot_weather, debug=True)
    print(f"Hot weather order: {[p['name'] for p in reordered_hot]}")
    
    # Test with prompt
    romantic_prompt = "romantic sunset dinner"
    reordered_romantic = reorder_day(sample_pois, user_prompt=romantic_prompt, debug=True)
    print(f"Romantic order: {[p['name'] for p in reordered_romantic]}")

if __name__ == "__main__":
    test_time_scheduler()
