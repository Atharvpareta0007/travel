"""
V11.0 Restaurant Quality Filter
Improves restaurant selection with quality thresholds.
"""

from typing import Dict, List, Any, Set

class RestaurantQualityFilter:
    """
    Filters restaurants based on quality criteria.
    """
    
    def __init__(self):
        self.min_rating = 4.0
        self.min_reviews = 50
        self.excluded_chains = {
            "mcdonald's",
            "burger king",
            "kfc",
            "subway",
            "starbucks",
            "domino's pizza",
            "pizza hut",
            "wendy's",
            "taco bell"
        }
        self.quality_boosts = {
            "michelin_starred": 2.0,
            "local_favorite": 1.5,
            "highly_rated": 1.3
        }
    
    def is_chain_restaurant(self, restaurant: Dict[str, Any]) -> bool:
        """
        Check if restaurant is a chain.
        
        Args:
            restaurant: Restaurant data
            
        Returns:
            True if chain restaurant
        """
        name = restaurant.get("name", "").lower()
        
        for chain in self.excluded_chains:
            if chain in name:
                return True
        
        # Check for common chain indicators
        chain_indicators = ["#", "express", "drive-thru", "food court"]
        for indicator in chain_indicators:
            if indicator in name:
                return True
        
        return False
    
    def calculate_quality_score(self, restaurant: Dict[str, Any]) -> float:
        """
        Calculate restaurant quality score.
        
        Args:
            restaurant: Restaurant data
            
        Returns:
            Quality score (0-10 scale)
        """
        rating = float(restaurant.get("rating", 0))
        reviews = int(restaurant.get("reviews", 0))
        name = restaurant.get("name", "").lower()
        
        # Base quality score from rating
        quality_score = min(rating, 5.0) * 2.0  # Scale to 0-10
        
        # Review count bonus (diminishing returns)
        if reviews >= 1000:
            quality_score += 1.0
        elif reviews >= 500:
            quality_score += 0.5
        elif reviews >= 100:
            quality_score += 0.2
        
        # Michelin star bonus
        if "michelin" in name or "starred" in name:
            quality_score += self.quality_boosts["michelin_starred"]
            print(f"  ⭐ Michelin boost: {restaurant.get('name')}")
        
        # Local favorite bonus
        if reviews >= 200 and rating >= 4.5:
            quality_score += self.quality_boosts["local_favorite"]
            print(f"  🏆 Local favorite: {restaurant.get('name')}")
        
        # Highly rated bonus
        if rating >= 4.5:
            quality_score += self.quality_boosts["highly_rated"]
        
        return min(quality_score, 10.0)
    
    def filter_restaurants(self, restaurants: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter restaurants based on quality criteria.
        
        Args:
            restaurants: List of restaurants
            
        Returns:
            Filtered restaurants
        """
        print(f"🍽️ Quality filtering {len(restaurants)} restaurants")
        
        filtered = []
        excluded_count = 0
        low_rating_count = 0
        low_reviews_count = 0
        
        for restaurant in restaurants:
            # Check minimum rating
            rating = float(restaurant.get("rating", 0))
            if rating < self.min_rating:
                low_rating_count += 1
                print(f"  ❌ Low rating: {restaurant.get('name')} ({rating})")
                continue
            
            # Check minimum reviews
            reviews = int(restaurant.get("reviews", 0))
            if reviews < self.min_reviews:
                low_reviews_count += 1
                print(f"  ❌ Low reviews: {restaurant.get('name')} ({reviews})")
                continue
            
            # Check for chains
            if self.is_chain_restaurant(restaurant):
                excluded_count += 1
                print(f"  ❌ Chain restaurant: {restaurant.get('name')}")
                continue
            
            # Calculate and store quality score
            quality_score = self.calculate_quality_score(restaurant)
            restaurant["quality_score"] = quality_score
            
            filtered.append(restaurant)
        
        # Sort by quality score
        filtered.sort(key=lambda x: x.get("quality_score", 0), reverse=True)
        
        print(f"🍽️ Quality filtering complete:")
        print(f"  Input: {len(restaurants)}")
        print(f"  Filtered: {len(filtered)}")
        print(f"  Excluded chains: {excluded_count}")
        print(f"  Low rating: {low_rating_count}")
        print(f"  Low reviews: {low_reviews_count}")
        print(f"  Quality range: {filtered[0].get('quality_score', 0):.1f} - {filtered[-1].get('quality_score', 0):.1f}")
        
        return filtered
    
    def get_quality_stats(self, restaurants: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get quality statistics for restaurants.
        
        Args:
            restaurants: List of restaurants
            
        Returns:
            Quality statistics
        """
        if not restaurants:
            return {"total": 0}
        
        ratings = [r.get("rating", 0) for r in restaurants]
        reviews = [r.get("reviews", 0) for r in restaurants]
        quality_scores = [r.get("quality_score", 0) for r in restaurants]
        
        return {
            "total": len(restaurants),
            "avg_rating": sum(ratings) / len(ratings),
            "avg_reviews": sum(reviews) / len(reviews),
            "avg_quality_score": sum(quality_scores) / len(quality_scores),
            "rating_distribution": {
                "excellent": sum(1 for r in ratings if r >= 4.5),
                "good": sum(1 for r in ratings if 3.5 <= r < 4.5),
                "average": sum(1 for r in ratings if 2.5 <= r < 3.5),
                "poor": sum(1 for r in ratings if r < 2.5)
            }
        }

# Global quality filter instance
_restaurant_quality_filter = RestaurantQualityFilter()

def filter_restaurants_by_quality(restaurants: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filter restaurants by quality criteria."""
    return _restaurant_quality_filter.filter_restaurants(restaurants)

def get_restaurant_quality_stats(restaurants: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Get restaurant quality statistics."""
    return _restaurant_quality_filter.get_quality_stats(restaurants)
