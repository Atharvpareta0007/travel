"""
V13.0 POI Ranking Engine
Re-ranks POIs after semantic retrieval using multiple signals.
"""

import math
from typing import Dict, List, Any, Optional
import numpy as np

class POIRankingEngine:
    """
    Advanced POI ranking system combining multiple signals.
    """
    
    def __init__(self):
        # Ranking weights (sum to 1.0)
        self.weights = {
            "vector_similarity": 0.5,
            "wikipedia_score": 0.2,
            "popularity_score": 0.2,
            "distance_score": 0.1
        }
    
    def _normalize_score(self, score: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
        """
        Normalize score to [0,1] range.
        
        Args:
            score: Raw score
            min_val: Minimum expected value
            max_val: Maximum expected value
            
        Returns:
            Normalized score
        """
        if max_val <= min_val:
            return 0.0
        
        normalized = (score - min_val) / (max_val - min_val)
        return max(0.0, min(1.0, normalized))
    
    def _calculate_vector_score(self, poi: Dict[str, Any]) -> float:
        """
        Calculate normalized vector similarity score.
        
        Args:
            poi: POI with similarity_score
            
        Returns:
            Normalized vector score [0,1]
        """
        similarity = poi.get("similarity_score", 0.0)
        return self._normalize_score(similarity, 0.0, 1.0)
    
    def _calculate_wikipedia_score(self, poi: Dict[str, Any]) -> float:
        """
        Calculate normalized Wikipedia score.
        
        Args:
            poi: POI with wikipedia_score
            
        Returns:
            Normalized Wikipedia score [0,1]
        """
        wiki_score = poi.get("wikipedia_score", 0.0)
        
        # Wikipedia scores can be very high, normalize them
        # Typical range: 0-10000, but most are 0-1000
        return self._normalize_score(wiki_score, 0.0, 1000.0)
    
    def _calculate_popularity_score(self, poi: Dict[str, Any]) -> float:
        """
        Calculate popularity score from various signals.
        
        Args:
            poi: POI dictionary
            
        Returns:
            Normalized popularity score [0,1]
        """
        popularity_signals = []
        
        # Review count
        reviews = poi.get("reviews", 0)
        if reviews > 0:
            # Log scale for review counts
            review_score = math.log10(reviews + 1) / math.log10(10000)  # Normalize to 10k reviews
            popularity_signals.append(review_score)
        
        # Rating
        rating = poi.get("rating", 0.0)
        if rating > 0:
            # Normalize rating (typically 1-5)
            rating_score = (rating - 1.0) / 4.0  # Normalize to [0,1]
            popularity_signals.append(rating_score)
        
        # OSM popularity (from tags)
        tags = poi.get("tags", {})
        osm_popularity = 0.0
        
        # Check for tourism importance
        tourism = tags.get("tourism", "")
        if tourism in ["attraction", "museum", "artwork", "monument"]:
            osm_popularity += 0.5
        
        # Check for historic importance
        historic = tags.get("historic", "")
        if historic:
            osm_popularity += 0.3
        
        # Check for amenity popularity
        amenity = tags.get("amenity", "")
        if amenity in ["restaurant", "cafe", "place_of_worship"]:
            osm_popularity += 0.2
        
        popularity_signals.append(osm_popularity)
        
        # Average all signals
        if popularity_signals:
            return sum(popularity_signals) / len(popularity_signals)
        
        return 0.0
    
    def _calculate_distance_score(self, poi: Dict[str, Any], city_center: Optional[Dict[str, float]] = None) -> float:
        """
        Calculate distance-based score (closer to center = higher score).
        
        Args:
            poi: POI with coordinates
            city_center: City center coordinates
            
        Returns:
            Normalized distance score [0,1]
        """
        if not city_center:
            return 0.5  # Neutral score if no center provided
        
        poi_lat = poi.get("lat", poi.get("latitude"))
        poi_lon = poi.get("lon", poi.get("longitude"))
        
        if not poi_lat or not poi_lon:
            return 0.5  # Neutral score if no coordinates
        
        # Calculate distance (simplified)
        lat_diff = abs(poi_lat - city_center.get("lat", 0.0))
        lon_diff = abs(poi_lon - city_center.get("lon", 0.0))
        distance = math.sqrt(lat_diff**2 + lon_diff**2)
        
        # Normalize distance (typical city radius ~0.1 degrees)
        max_distance = 0.1
        distance_score = 1.0 - self._normalize_score(distance, 0.0, max_distance)
        
        return max(0.0, distance_score)
    
    def calculate_ranking_score(
        self, 
        poi: Dict[str, Any], 
        city_center: Optional[Dict[str, float]] = None
    ) -> float:
        """
        Calculate comprehensive ranking score for a POI.
        
        Args:
            poi: POI dictionary
            city_center: City center coordinates
            
        Returns:
            Comprehensive ranking score [0,1]
        """
        # Calculate individual scores
        vector_score = self._calculate_vector_score(poi)
        wiki_score = self._calculate_wikipedia_score(poi)
        popularity_score = self._calculate_popularity_score(poi)
        distance_score = self._calculate_distance_score(poi, city_center)
        
        # Combine with weights
        ranking_score = (
            vector_score * self.weights["vector_similarity"] +
            wiki_score * self.weights["wikipedia_score"] +
            popularity_score * self.weights["popularity_score"] +
            distance_score * self.weights["distance_score"]
        )
        
        # Store individual scores for debugging
        poi["_ranking_scores"] = {
            "vector": vector_score,
            "wikipedia": wiki_score,
            "popularity": popularity_score,
            "distance": distance_score,
            "final": ranking_score
        }
        
        return ranking_score
    
    def rank_pois(
        self, 
        pois: List[Dict[str, Any]], 
        city_center: Optional[Dict[str, float]] = None,
        target_count: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Rank POIs using comprehensive scoring.
        
        Args:
            pois: List of POIs to rank
            city_center: City center coordinates
            target_count: Maximum number of POIs to return
            
        Returns:
            Ranked list of POIs
        """
        print(f"🏆 Ranking {len(pois)} POIs...")
        
        # Calculate ranking scores
        ranked_pois = []
        for poi in pois:
            ranking_score = self.calculate_ranking_score(poi, city_center)
            poi["ranking_score"] = ranking_score
            ranked_pois.append(poi)
        
        # Sort by ranking score (descending)
        ranked_pois.sort(key=lambda x: x["ranking_score"], reverse=True)
        
        # Apply target count limit
        if target_count and len(ranked_pois) > target_count:
            ranked_pois = ranked_pois[:target_count]
        
        # Update ranks
        for i, poi in enumerate(ranked_pois):
            poi["ranking_rank"] = i + 1
        
        # Report top results
        if ranked_pois:
            top_poi = ranked_pois[0]
            scores = top_poi.get("_ranking_scores", {})
            print(f"  Top POI: {top_poi.get('name', 'Unknown')}")
            print(f"  Final score: {top_poi['ranking_score']:.3f}")
            print(f"  Vector: {scores.get('vector', 0):.3f}")
            print(f"  Wikipedia: {scores.get('wikipedia', 0):.3f}")
            print(f"  Popularity: {scores.get('popularity', 0):.3f}")
            print(f"  Distance: {scores.get('distance', 0):.3f}")
        
        print(f"✅ Ranking complete: {len(ranked_pois)} POIs ranked")
        return ranked_pois
    
    def get_ranking_weights(self) -> Dict[str, float]:
        """Get current ranking weights."""
        return self.weights.copy()
    
    def set_ranking_weights(self, weights: Dict[str, float]) -> None:
        """
        Update ranking weights.
        
        Args:
            weights: New weight dictionary
        """
        # Validate weights
        total_weight = sum(weights.values())
        if abs(total_weight - 1.0) > 0.01:
            print(f"⚠️ Weights sum to {total_weight}, normalizing...")
            # Normalize to sum to 1.0
            self.weights = {k: v / total_weight for k, v in weights.items()}
        else:
            self.weights = weights.copy()
        
        print(f"🏆 Updated ranking weights: {self.weights}")

# Global ranking engine instance
_ranking_engine = POIRankingEngine()

# Global functions for easy import
def rank_pois_comprehensive(
    pois: List[Dict[str, Any]], 
    city_center: Optional[Dict[str, float]] = None,
    target_count: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Rank POIs using comprehensive scoring."""
    return _ranking_engine.rank_pois(pois, city_center, target_count)

def get_ranking_weights() -> Dict[str, float]:
    """Get current ranking weights."""
    return _ranking_engine.get_ranking_weights()

def set_ranking_weights(weights: Dict[str, float]) -> None:
    """Update ranking weights."""
    _ranking_engine.set_ranking_weights(weights)
