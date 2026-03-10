"""
V10.0 Restaurant Insertion Refactor
Inserts restaurants after route optimization for better efficiency.
"""

from typing import Dict, List, Tuple
import math

class RestaurantInserter:
    """
    Intelligent restaurant insertion system for optimized routes.
    """
    
    def __init__(self):
        self.insertion_log: List[Dict] = []
        self.insertion_strategies = {
            "lunch": {"time_slot": "12:00", "duration": 60, "position": 0.4},
            "dinner": {"time_slot": "19:00", "duration": 60, "position": 0.8}
        }
    
    def calculate_route_distance(self, poi1: Dict, poi2: Dict) -> float:
        """
        Calculate distance between two POIs.
        
        Args:
            poi1, poi2: POI dictionaries with lat/lon
            
        Returns:
            Distance in kilometers
        """
        lat1, lon1 = poi1.get("lat", 0), poi1.get("lon", 0)
        lat2, lon2 = poi2.get("lat", 0), poi2.get("lon", 0)
        
        # Haversine formula
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
        lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def find_best_insertion_point(self, route: List[Dict], restaurant: Dict, 
                             meal_type: str) -> Tuple[int, float]:
        """
        Find the best insertion point for a restaurant in a route.
        
        Args:
            route: List of POIs in order
            restaurant: Restaurant dictionary
            meal_type: "lunch" or "dinner"
            
        Returns:
            Tuple of (insertion_index, additional_distance)
        """
        if not route:
            return (0, 0)
        
        strategy = self.insertion_strategies.get(meal_type, self.insertion_strategies["lunch"])
        target_position = len(route) * strategy["position"]
        
        best_index = int(target_position)
        best_distance = float('inf')
        
        # Check nearby insertion points
        for i in range(max(0, best_index - 1), min(len(route), best_index + 2)):
            # Calculate additional distance for inserting at position i
            additional_distance = 0
            
            if i > 0:
                additional_distance += self.calculate_route_distance(route[i-1], restaurant)
            
            if i < len(route):
                additional_distance += self.calculate_route_distance(restaurant, route[i])
            
            # Remove distance that would be replaced
            if i > 0 and i < len(route):
                additional_distance -= self.calculate_route_distance(route[i-1], route[i])
            
            if additional_distance < best_distance:
                best_distance = additional_distance
                best_index = i
        
        return (best_index, best_distance)
    
    def insert_restaurants_into_route(self, route: List[Dict], 
                                   restaurants: List[Dict]) -> List[Dict]:
        """
        Insert restaurants into an optimized route.
        
        Args:
            route: List of POIs in optimal order
            restaurants: List of selected restaurants
            
        Returns:
            Route with restaurants inserted
        """
        print(f"🍽️ INSERTING RESTAURANTS INTO ROUTE")
        print(f"  Route POIs: {len(route)}")
        print(f"  Restaurants: {len(restaurants)}")
        
        if not restaurants:
            return route
        
        # Separate lunch and dinner restaurants
        lunch_restaurants = [r for r in restaurants if r.get("meal_type") == "lunch"]
        dinner_restaurants = [r for r in restaurants if r.get("meal_type") == "dinner"]
        
        # If not classified, split evenly
        if not lunch_restaurants and not dinner_restaurants:
            mid = len(restaurants) // 2
            lunch_restaurants = restaurants[:mid]
            dinner_restaurants = restaurants[mid:]
        
        enhanced_route = route.copy()
        
        # Insert lunch restaurants
        for restaurant in lunch_restaurants[:1]:  # Max 1 lunch
            index, distance = self.find_best_insertion_point(enhanced_route, restaurant, "lunch")
            enhanced_route.insert(index, restaurant)
            
            log_entry = {
                'restaurant_name': restaurant.get('name', 'Unknown'),
                'meal_type': 'lunch',
                'insertion_index': index,
                'additional_distance': distance,
                'time_slot': '12:00'
            }
            self.insertion_log.append(log_entry)
            
            print(f"  🥪 Inserted lunch: {restaurant.get('name', 'Unknown')} at position {index}")
        
        # Insert dinner restaurants
        for restaurant in dinner_restaurants[:1]:  # Max 1 dinner
            index, distance = self.find_best_insertion_point(enhanced_route, restaurant, "dinner")
            enhanced_route.insert(index, restaurant)
            
            log_entry = {
                'restaurant_name': restaurant.get('name', 'Unknown'),
                'meal_type': 'dinner',
                'insertion_index': index,
                'additional_distance': distance,
                'time_slot': '19:00'
            }
            self.insertion_log.append(log_entry)
            
            print(f"  🍽️ Inserted dinner: {restaurant.get('name', 'Unknown')} at position {index}")
        
        print(f"✅ Route enhanced: {len(route)} → {len(enhanced_route)} activities")
        return enhanced_route
    
    def prepare_restaurants_for_insertion(self, restaurants: List[Dict]) -> List[Dict]:
        """
        Prepare restaurants with meal type classification.
        
        Args:
            restaurants: List of restaurant dictionaries
            
        Returns:
            Restaurants with meal type classification
        """
        prepared = []
        
        for i, restaurant in enumerate(restaurants):
            restaurant_copy = restaurant.copy()
            
            # Classify meal type based on position or cuisine
            if i == 0:
                meal_type = "lunch"
            elif i == 1:
                meal_type = "dinner"
            else:
                # Alternate based on cuisine type
                cuisine = restaurant.get("cuisine", "").lower()
                if any(c in cuisine for c in ["cafe", "coffee", "breakfast"]):
                    meal_type = "lunch"
                else:
                    meal_type = "dinner" if i % 2 == 1 else "lunch"
            
            restaurant_copy["meal_type"] = meal_type
            restaurant_copy["is_meal"] = True
            restaurant_copy["duration"] = 60  # 1 hour for meals
            
            prepared.append(restaurant_copy)
        
        return prepared
    
    def optimize_route_with_restaurants(self, pois: List[Dict], 
                                   restaurants: List[Dict]) -> List[Dict]:
        """
        Create optimized route with intelligent restaurant insertion.
        
        Args:
            pois: List of POIs in optimal order
            restaurants: List of selected restaurants
            
        Returns:
            Optimized route with restaurants inserted
        """
        print(f"🗺️ OPTIMIZING ROUTE WITH RESTAURANTS")
        
        # Prepare restaurants for insertion
        prepared_restaurants = self.prepare_restaurants_for_insertion(restaurants)
        
        # Insert restaurants into route
        optimized_route = self.insert_restaurants_into_route(pois, prepared_restaurants)
        
        return optimized_route
    
    def get_insertion_stats(self) -> Dict:
        """
        Get restaurant insertion statistics.
        
        Returns:
            Insertion statistics dictionary
        """
        total_insertions = len(self.insertion_log)
        lunch_insertions = len([log for log in self.insertion_log if log['meal_type'] == 'lunch'])
        dinner_insertions = len([log for log in self.insertion_log if log['meal_type'] == 'dinner'])
        
        avg_additional_distance = 0
        if self.insertion_log:
            avg_additional_distance = sum(log['additional_distance'] for log in self.insertion_log) / total_insertions
        
        return {
            'total_insertions': total_insertions,
            'lunch_insertions': lunch_insertions,
            'dinner_insertions': dinner_insertions,
            'average_additional_distance': avg_additional_distance,
            'insertion_log': self.insertion_log[-5:]  # Last 5 insertions
        }

# Global restaurant inserter instance
global_restaurant_inserter = RestaurantInserter()

def optimize_route_with_restaurants(pois: List[Dict], restaurants: List[Dict]) -> List[Dict]:
    """
    Create optimized route with intelligent restaurant insertion.
    
    Args:
        pois: List of POIs in optimal order
        restaurants: List of selected restaurants
        
    Returns:
        Optimized route with restaurants inserted
    """
    return global_restaurant_inserter.optimize_route_with_restaurants(pois, restaurants)

def get_restaurant_insertion_stats() -> Dict:
    """Get current restaurant insertion statistics."""
    return global_restaurant_inserter.get_insertion_stats()
