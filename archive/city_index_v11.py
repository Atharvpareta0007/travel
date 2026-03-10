"""
V11.0 City POI Index System
Provides intelligent caching and structured storage for city data.
"""

import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

class CityIndexManager:
    """Manages city POI indices with expiration and background refresh."""
    
    def __init__(self, index_dir="data/cities"):
        self.index_dir = index_dir
        os.makedirs(index_dir, exist_ok=True)
    
    def get_city_path(self, city: str) -> str:
        """Get the file path for a city index."""
        return os.path.join(self.index_dir, f"{city.lower()}.json")
    
    def load_city_index(self, city: str) -> Optional[Dict[str, Any]]:
        """
        Load city index from cache if available and not expired.
        
        Args:
            city: City name
            
        Returns:
            City index data or None if not available/expired
        """
        path = self.get_city_path(city)
        
        if not os.path.exists(path):
            return None
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check expiration (7 days)
            last_updated = data.get("last_updated", 0)
            if isinstance(last_updated, str):
                last_updated = datetime.fromisoformat(last_updated).timestamp()
            
            age_seconds = time.time() - last_updated
            age_days = age_seconds / (24 * 3600)
            
            if age_days > 7:
                print(f"📁 City index expired for {city} (age: {age_days:.1f} days)")
                return None
            
            print(f"💾 City index HIT: {city} (age: {age_days:.1f} days)")
            return data
            
        except Exception as e:
            print(f"❌ Error loading city index for {city}: {e}")
            return None
    
    def save_city_index(self, city: str, pois: List[Dict], restaurants: List[Dict], experiences: List[Dict]) -> None:
        """
        Save city data to index.
        
        Args:
            city: City name
            pois: List of POIs
            restaurants: List of restaurants
            experiences: List of experiences
        """
        path = self.get_city_path(city)
        
        data = {
            "city": city,
            "last_updated": datetime.now().isoformat(),
            "pois": pois,
            "restaurants": restaurants,
            "experiences": experiences,
            "metadata": {
                "total_pois": len(pois),
                "total_restaurants": len(restaurants),
                "total_experiences": len(experiences),
                "version": "v11.0"
            }
        }
        
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 City index SAVED: {city} → {path}")
            print(f"  POIs: {len(pois)}, Restaurants: {len(restaurants)}, Experiences: {len(experiences)}")
            
        except Exception as e:
            print(f"❌ Error saving city index for {city}: {e}")
    
    def list_indexed_cities(self) -> List[str]:
        """List all cities with available indices."""
        if not os.path.exists(self.index_dir):
            return []
        
        cities = []
        for filename in os.listdir(self.index_dir):
            if filename.endswith('.json'):
                city_name = filename[:-5]  # Remove .json
                cities.append(city_name)
        
        return sorted(cities)
    
    def cleanup_expired_indices(self) -> int:
        """Remove expired city indices."""
        if not os.path.exists(self.index_dir):
            return 0
        
        removed = 0
        current_time = time.time()
        
        for filename in os.listdir(self.index_dir):
            if not filename.endswith('.json'):
                continue
            
            path = os.path.join(self.index_dir, filename)
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                last_updated = data.get("last_updated", 0)
                if isinstance(last_updated, str):
                    last_updated = datetime.fromisoformat(last_updated).timestamp()
                
                age_seconds = current_time - last_updated
                age_days = age_seconds / (24 * 3600)
                
                if age_days > 30:  # Remove after 30 days
                    os.remove(path)
                    removed += 1
                    print(f"🗑️ Removed expired index: {filename}")
                    
            except Exception:
                pass
        
        return removed

# Global instance
_city_index_manager = CityIndexManager()

def load_city_index(city: str) -> Optional[Dict[str, Any]]:
    """Load city index from cache."""
    return _city_index_manager.load_city_index(city)

def save_city_index(city: str, pois: List[Dict], restaurants: List[Dict], experiences: List[Dict]) -> None:
    """Save city data to index."""
    _city_index_manager.save_city_index(city, pois, restaurants, experiences)

def list_indexed_cities() -> List[str]:
    """List all indexed cities."""
    return _city_index_manager.list_indexed_cities()

def cleanup_expired_indices() -> int:
    """Cleanup expired city indices."""
    return _city_index_manager.cleanup_expired_indices()

def get_city_stats(city: str) -> Dict[str, Any]:
    """Get statistics for a city index."""
    data = load_city_index(city)
    if not data:
        return {"exists": False}
    
    metadata = data.get("metadata", {})
    return {
        "exists": True,
        "city": city,
        "last_updated": data.get("last_updated"),
        "total_pois": metadata.get("total_pois", 0),
        "total_restaurants": metadata.get("total_restaurants", 0),
        "total_experiences": metadata.get("total_experiences", 0),
        "version": metadata.get("version", "unknown")
    }
