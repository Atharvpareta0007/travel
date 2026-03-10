"""
V11.0 POI Importance Scorer
Composite importance scoring for better POI selection.
"""

import math
from typing import Dict, List, Any

class ImportanceScorer:
    """
    Calculates composite importance scores for POIs.
    Combines multiple signals for better ranking.
    """
    
    def __init__(self):
        self.weights = {
            "wikipedia": 0.5,
            "osm_popularity": 0.3,
            "landmark_boost": 0.2
        }
    
    def calculate_osm_popularity(self, poi: Dict[str, Any]) -> float:
        """
        Calculate OSM popularity score from review count.
        
        Args:
            poi: POI data
            
        Returns:
            Popularity score (log scale)
        """
        reviews = poi.get("reviews", 0)
        if reviews <= 0:
            return 1.0  # Fallback for POIs without reviews
        
        # Log scale to prevent extreme values
        return math.log(reviews + 1)
    
    def calculate_landmark_boost(self, poi: Dict[str, Any]) -> float:
        """
        Calculate landmark boost based on global recognition.
        
        Args:
            poi: POI data
            
        Returns:
            Landmark boost score
        """
        name = poi.get("name", "").lower()
        
        # Global landmarks list (can be expanded)
        global_landmarks = {
            "eiffel tower": 10.0,
            "louvre museum": 9.0,
            "times square": 8.0,
            "statue of liberty": 9.0,
            "colosseum": 8.0,
            "big ben": 7.0,
            "taj mahal": 9.0,
            "sydney opera house": 7.0,
            "golden gate bridge": 8.0,
            "mount fuji": 7.0,
            "notre dame": 8.0,
            "montmartre": 7.0,
            "brandenburg gate": 6.0,
            "acropolis": 7.0
        }
        
        # Check for partial matches
        for landmark, boost in global_landmarks.items():
            if landmark in name:
                print(f"  🏛️ Global landmark boost: {poi.get('name')} (+{boost})")
                return boost
        
        return 0.0
    
    def calculate_importance_score(self, poi: Dict[str, Any]) -> float:
        """
        Calculate composite importance score.
        
        Formula:
        importance = wikipedia_score * 0.5 + osm_popularity * 0.3 + landmark_boost * 0.2
        
        Args:
            poi: POI data
            
        Returns:
            Composite importance score
        """
        # Get individual components
        wikipedia_score = float(poi.get("wikipedia_score", 0))
        osm_popularity = self.calculate_osm_popularity(poi)
        landmark_boost = self.calculate_landmark_boost(poi)
        
        # Calculate composite score
        importance = (
            wikipedia_score * self.weights["wikipedia"] +
            osm_popularity * self.weights["osm_popularity"] +
            landmark_boost * self.weights["landmark_boost"]
        )
        
        # Store components for debugging
        poi["importance_components"] = {
            "wikipedia_score": wikipedia_score,
            "osm_popularity": osm_popularity,
            "landmark_boost": landmark_boost,
            "final_score": importance
        }
        
        return importance
    
    def score_pois(self, pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Score a list of POIs with importance scores.
        
        Args:
            pois: List of POIs
            
        Returns:
            POIs with importance scores added
        """
        print(f"📊 Calculating importance scores for {len(pois)} POIs")
        
        scored_pois = []
        for poi in pois:
            importance_score = self.calculate_importance_score(poi)
            poi["importance_score"] = importance_score
            scored_pois.append(poi)
        
        # Sort by importance score (descending)
        scored_pois.sort(key=lambda x: x.get("importance_score", 0), reverse=True)
        
        print(f"📊 Importance scoring complete:")
        print(f"  Score range: {scored_pois[0].get('importance_score', 0):.2f} - {scored_pois[-1].get('importance_score', 0):.2f}")
        
        return scored_pois

# Global scorer instance
_importance_scorer = ImportanceScorer()

def calculate_importance_scores(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calculate importance scores for POIs."""
    return _importance_scorer.score_pois(pois)

def get_importance_weights() -> Dict[str, float]:
    """Get current importance scoring weights."""
    return _importance_scorer.weights.copy()

def update_importance_weights(wikipedia: float = None, osm_popularity: float = None, landmark_boost: float = None) -> None:
    """Update importance scoring weights."""
    if wikipedia is not None:
        _importance_scorer.weights["wikipedia"] = wikipedia
    if osm_popularity is not None:
        _importance_scorer.weights["osm_popularity"] = osm_popularity
    if landmark_boost is not None:
        _importance_scorer.weights["landmark_boost"] = landmark_boost
    
    print(f"📊 Updated importance weights: {_importance_scorer.weights}")
