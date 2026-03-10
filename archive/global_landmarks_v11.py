"""
V11.0 Global Landmark Database
Curated dataset of world landmarks for intelligent injection.
"""

import json
import os
from typing import Dict, List, Any, Set

class GlobalLandmarkDatabase:
    """
    Manages global landmark data for intelligent injection.
    """
    
    def __init__(self, data_file="data/global_landmarks.json"):
        self.data_file = data_file
        self.landmarks = self.load_landmarks()
    
    def load_landmarks(self) -> Dict[str, List[str]]:
        """
        Load global landmarks from file.
        
        Returns:
            Dictionary mapping cities to landmark lists
        """
        if not os.path.exists(self.data_file):
            print(f"📁 Creating new landmarks database: {self.data_file}")
            self.create_default_landmarks()
            return self.load_landmarks()
        
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            print(f"📁 Loaded landmarks database: {len(data)} cities")
            return data
            
        except Exception as e:
            print(f"❌ Error loading landmarks: {e}")
            return {}
    
    def create_default_landmarks(self) -> None:
        """
        Create default landmarks database.
        """
        default_landmarks = {
            "paris": [
                "Eiffel Tower",
                "Louvre Museum",
                "Notre-Dame Cathedral",
                "Arc de Triomphe",
                "Montmartre",
                "Sacré-Cœur Basilica",
                "Pantheon",
                "Musée d'Orsay"
            ],
            "london": [
                "Big Ben",
                "Tower of London",
                "Buckingham Palace",
                "British Museum",
                "Westminster Abbey",
                "London Eye",
                "St. Paul's Cathedral",
                "Tower Bridge"
            ],
            "rome": [
                "Colosseum",
                "Roman Forum",
                "Vatican City",
                "Trevi Fountain",
                "Pantheon",
                "Sistine Chapel",
                "Spanish Steps",
                "Castel Sant'Angelo"
            ],
            "new york": [
                "Statue of Liberty",
                "Empire State Building",
                "Times Square",
                "Central Park",
                "Brooklyn Bridge",
                "One World Trade Center",
                "Rockefeller Center",
                "High Line",
                "9/11 Memorial"
            ],
            "tokyo": [
                "Tokyo Tower",
                "Senso-ji Temple",
                "Meiji Shrine",
                "Imperial Palace",
                "Shibuya Crossing",
                "Tokyo Skytree",
                "Mount Fuji",
                "Tsukiji Market",
                "Akihabara"
            ],
            "barcelona": [
                "Sagrada Familia",
                "Park Güell",
                "Casa Batlló",
                "Gothic Quarter",
                "La Rambla",
                "Montjuïc",
                "Camp Nou",
                "Barceloneta Beach"
            ],
            "dubai": [
                "Burj Khalifa",
                "Dubai Mall",
                "Palm Jumeirah",
                "Burj Al Arab",
                "Dubai Fountain",
                "Dubai Marina",
                "Gold Souk",
                "Dubai Frame",
                "Miracle Garden"
            ],
            "istanbul": [
                "Hagia Sophia",
                "Blue Mosque",
                "Topkapi Palace",
                "Grand Bazaar",
                "Basilica Cistern",
                "Galata Tower",
                "Dolmabahçe Palace",
                "Spice Bazaar",
                "Bosporus Bridge"
            ],
            "delhi": [
                "Taj Mahal",
                "Red Fort",
                "India Gate",
                "Qutub Minar",
                "Lotus Temple",
                "Humayun's Tomb",
                "Jama Masjid",
                "Chandni Chowk",
                "Akshardham Temple"
            ]
        }
        
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(default_landmarks, f, indent=2, ensure_ascii=False)
            
            print(f"📁 Created default landmarks database with {len(default_landmarks)} cities")
            
        except Exception as e:
            print(f"❌ Error creating landmarks database: {e}")
    
    def get_city_landmarks(self, city: str) -> List[str]:
        """
        Get landmarks for a specific city.
        
        Args:
            city: City name
            
        Returns:
            List of landmarks for the city
        """
        city_lower = city.lower()
        return self.landmarks.get(city_lower, [])
    
    def is_global_landmark(self, poi_name: str, city: str) -> bool:
        """
        Check if a POI is a global landmark.
        
        Args:
            poi_name: Name of the POI
            city: City name
            
        Returns:
            True if global landmark
        """
        city_landmarks = self.get_city_landmarks(city)
        poi_name_lower = poi_name.lower()
        
        # Exact match
        if poi_name_lower in [landmark.lower() for landmark in city_landmarks]:
            return True
        
        # Partial match (for variations)
        for landmark in city_landmarks:
            if landmark.lower() in poi_name_lower or poi_name_lower in landmark.lower():
                return True
        
        return False
    
    def get_landmark_priority(self, poi_name: str, city: str) -> float:
        """
        Get priority score for a landmark.
        
        Args:
            poi_name: Name of the POI
            city: City name
            
        Returns:
            Priority score (higher = more important)
        """
        if not self.is_global_landmark(poi_name, city):
            return 1.0
        
        city_landmarks = self.get_city_landmarks(city)
        poi_name_lower = poi_name.lower()
        
        # Assign priority based on position in list
        for i, landmark in enumerate(city_landmarks):
            if landmark.lower() == poi_name_lower:
                # Earlier landmarks have higher priority
                return 10.0 - (i * 0.5)
        
        return 1.0
    
    def add_landmark(self, city: str, landmark: str) -> None:
        """
        Add a new landmark to the database.
        
        Args:
            city: City name
            landmark: Landmark name
        """
        city_lower = city.lower()
        
        if city_lower not in self.landmarks:
            self.landmarks[city_lower] = []
        
        if landmark not in self.landmarks[city_lower]:
            self.landmarks[city_lower].append(landmark)
            self.save_landmarks()
            print(f"➕ Added landmark: {landmark} to {city}")
    
    def save_landmarks(self) -> None:
        """Save landmarks database to file."""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.landmarks, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"❌ Error saving landmarks: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get landmarks database statistics."""
        total_cities = len(self.landmarks)
        total_landmarks = sum(len(landmarks) for landmarks in self.landmarks.values())
        
        return {
            "total_cities": total_cities,
            "total_landmarks": total_landmarks,
            "avg_landmarks_per_city": total_landmarks / total_cities if total_cities > 0 else 0,
            "cities": list(self.landmarks.keys())
        }

# Global landmark database instance
_global_landmark_db = GlobalLandmarkDatabase()

def get_city_landmarks(city: str) -> List[str]:
    """Get landmarks for a city."""
    return _global_landmark_db.get_city_landmarks(city)

def is_global_landmark(poi_name: str, city: str) -> bool:
    """Check if POI is a global landmark."""
    return _global_landmark_db.is_global_landmark(poi_name, city)

def get_landmark_priority(poi_name: str, city: str) -> float:
    """Get priority score for a landmark."""
    return _global_landmark_db.get_landmark_priority(poi_name, city)

def add_landmark(city: str, landmark: str) -> None:
    """Add a new landmark to the database."""
    _global_landmark_db.add_landmark(city, landmark)

def get_landmark_stats() -> Dict[str, Any]:
    """Get landmarks database statistics."""
    return _global_landmark_db.get_stats()
