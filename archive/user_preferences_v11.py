"""
V11.0 User Preference Engine
Personalizes itineraries based on traveler type.
"""

from typing import Dict, List, Any

class UserPreferenceEngine:
    """
    Applies traveler-specific preferences to POI scoring.
    """
    
    def __init__(self):
        self.preference_weights = {
            "solo": {
                "museum": 1.0,
                "landmark": 1.2,
                "heritage": 1.1,
                "culture": 1.0,
                "nature": 0.8,
                "market": 0.9,
                "restaurant": 1.0,
                "nightlife": 1.1,
                "shopping": 0.7
            },
            "couple": {
                "museum": 1.1,
                "landmark": 1.3,
                "heritage": 1.2,
                "culture": 1.1,
                "nature": 0.9,
                "market": 1.0,
                "restaurant": 1.2,
                "nightlife": 0.8,
                "shopping": 0.8
            },
            "family": {
                "museum": 1.2,  # +20%
                "landmark": 1.0,
                "heritage": 1.1,
                "culture": 0.9,
                "nature": 1.3,  # +30%
                "park": 1.3,   # +30%
                "market": 1.1,
                "restaurant": 0.9,
                "nightlife": 0.5,  # -50%
                "shopping": 1.0
            },
            "backpacker": {
                "museum": 0.8,
                "landmark": 1.0,
                "heritage": 0.9,
                "culture": 1.1,
                "nature": 1.0,
                "market": 1.3,  # +30%
                "street_food": 1.4,  # +40%
                "local_experience": 1.2,
                "nightlife": 1.1,
                "shopping": 1.3
            },
            "luxury": {
                "museum": 0.7,
                "landmark": 1.1,
                "heritage": 0.8,
                "culture": 0.9,
                "nature": 0.6,
                "market": 0.8,
                "restaurant": 1.5,
                "nightlife": 1.2,
                "shopping": 1.4,
                "spa": 1.8,
                "fine_dining": 1.6
            }
        }
    
    def get_preference_weights(self, traveler_type: str) -> Dict[str, float]:
        """
        Get preference weights for a traveler type.
        
        Args:
            traveler_type: Type of traveler
            
        Returns:
            Dictionary of category weights
        """
        traveler_type = traveler_type.lower()
        return self.preference_weights.get(traveler_type, self.preference_weights["solo"])
    
    def apply_preferences(self, pois: List[Dict[str, Any]], traveler_type: str) -> List[Dict[str, Any]]:
        """
        Apply user preferences to POI scoring.
        
        Args:
            pois: List of POIs
            traveler_type: Type of traveler
            
        Returns:
            POIs with preference-adjusted scores
        """
        weights = self.get_preference_weights(traveler_type)
        
        print(f"👥 Applying {traveler_type} preferences:")
        for category, weight in weights.items():
            if weight != 1.0:
                change = (weight - 1.0) * 100
                if change > 0:
                    print(f"  📈 {category}: +{change:.0f}%")
                else:
                    print(f"  📉 {category}: {change:.0f}%")
        
        # Apply preferences to each POI
        adjusted_pois = []
        for poi in pois:
            category = poi.get("category", "").lower()
            base_score = poi.get("importance_score", 0)
            
            # Get category-specific weight
            weight = 1.0
            for cat, w in weights.items():
                if cat in cat.lower() or cat.lower() in cat:
                    weight = w
                    break
            
            # Adjust score
            adjusted_score = base_score * weight
            poi["preference_adjusted_score"] = adjusted_score
            poi["preference_weight"] = weight
            
            adjusted_pois.append(poi)
        
        # Re-sort by adjusted scores
        adjusted_pois.sort(key=lambda x: x.get("preference_adjusted_score", 0), reverse=True)
        
        print(f"👥 Preferences applied to {len(adjusted_pois)} POIs")
        return adjusted_pois
    
    def get_preference_summary(self, traveler_type: str) -> Dict[str, Any]:
        """
        Get a summary of preferences for a traveler type.
        
        Args:
            traveler_type: Type of traveler
            
        Returns:
            Preference summary
        """
        weights = self.get_preference_weights(traveler_type)
        
        # Find boosted and reduced categories
        boosted = [cat for cat, weight in weights.items() if weight > 1.0]
        reduced = [cat for cat, weight in weights.items() if weight < 1.0]
        
        return {
            "traveler_type": traveler_type,
            "boosted_categories": boosted,
            "reduced_categories": reduced,
            "weights": weights
        }

# Global preference engine instance
_user_preference_engine = UserPreferenceEngine()

def apply_user_preferences(pois: List[Dict[str, Any]], traveler_type: str) -> List[Dict[str, Any]]:
    """Apply user preferences to POIs."""
    return _user_preference_engine.apply_preferences(pois, traveler_type)

def get_preference_weights(traveler_type: str) -> Dict[str, float]:
    """Get preference weights for traveler type."""
    return _user_preference_engine.get_preference_weights(traveler_type)

def get_preference_summary(traveler_type: str) -> Dict[str, Any]:
    """Get preference summary for traveler type."""
    return _user_preference_engine.get_preference_summary(traveler_type)
