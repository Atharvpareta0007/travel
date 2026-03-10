"""
V10.0 City POI Index System
Pre-indexed city POI storage for performance optimization.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional
import time
import hashlib

class CityIndexSystem:
    """
    Pre-indexed city POI storage system for performance optimization.
    """
    
    def __init__(self):
        self.index_dir = Path("data/cities")
        self.cache_expiry_days = 7
        self.current_city_data: Optional[Dict] = None
        self.current_city_name: Optional[str] = None
        
        # Ensure index directory exists
        self.index_dir.mkdir(parents=True, exist_ok=True)
    
    def get_city_file_path(self, city: str) -> Path:
        """
        Get the file path for a city's index.
        
        Args:
            city: City name
            
        Returns:
            Path to city index file
        """
        # Sanitize city name for file system
        safe_city = "".join(c for c in city if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_city = safe_city.replace(' ', '_').lower()
        return self.index_dir / f"{safe_city}.json"
    
    def is_cache_valid(self, file_path: Path) -> bool:
        """
        Check if cache file is still valid.
        
        Args:
            file_path: Path to cache file
            
        Returns:
            True if cache is valid
        """
        if not file_path.exists():
            return False
        
        # Check file age
        file_age = time.time() - file_path.stat().st_mtime
        max_age = self.cache_expiry_days * 24 * 60 * 60  # Convert days to seconds
        
        return file_age < max_age
    
    def load_city_index(self, city: str) -> Optional[Dict]:
        """
        Load city index from file.
        
        Args:
            city: City name
            
        Returns:
            City index data or None if not available
        """
        file_path = self.get_city_file_path(city)
        
        if not self.is_cache_valid(file_path):
            print(f"📁 City index not available or expired: {city}")
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                city_data = json.load(f)
            
            # Add cache metadata
            city_data['_cache_info'] = {
                'source': 'city_index',
                'cached_at': file_path.stat().st_mtime,
                'age_days': (time.time() - file_path.stat().st_mtime) / (24 * 60 * 60),
                'file_path': str(file_path)
            }
            
            print(f"💾 City index HIT: {city} (age: {city_data['_cache_info']['age_days']:.1f} days)")
            self.current_city_data = city_data
            self.current_city_name = city
            
            return city_data
            
        except (json.JSONDecodeError, IOError) as e:
            print(f"⚠️ Error loading city index for {city}: {e}")
            return None
    
    def save_city_index(self, city: str, pois: List[Dict], 
                     restaurants: List[Dict], experiences: List[Dict],
                     clusters: Optional[List[Dict]] = None) -> bool:
        """
        Save city data to index.
        
        Args:
            city: City name
            pois: List of POIs
            restaurants: List of restaurants
            experiences: List of experiences
            clusters: Optional list of clusters
            
        Returns:
            True if successfully saved
        """
        file_path = self.get_city_file_path(city)
        
        # Prepare city data
        city_data = {
            'city': city,
            'pois': pois,
            'restaurants': restaurants,
            'experiences': experiences,
            'clusters': clusters or [],
            'metadata': {
                'created_at': time.time(),
                'pois_count': len(pois),
                'restaurants_count': len(restaurants),
                'experiences_count': len(experiences),
                'clusters_count': len(clusters) if clusters else 0,
                'version': 'v10.0'
            }
        }
        
        try:
            # Create backup of existing file
            if file_path.exists():
                backup_path = file_path.with_suffix('.json.backup')
                file_path.rename(backup_path)
            
            # Save new data
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(city_data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 City index SAVED: {city} → {file_path}")
            print(f"  POIs: {len(pois)}, Restaurants: {len(restaurants)}, Experiences: {len(experiences)}")
            
            return True
            
        except (IOError, TypeError) as e:
            print(f"⚠️ Error saving city index for {city}: {e}")
            return False
    
    def get_city_stats(self, city: str) -> Optional[Dict]:
        """
        Get statistics for a city index.
        
        Args:
            city: City name
            
        Returns:
            City statistics or None if not available
        """
        city_data = self.load_city_index(city)
        if not city_data:
            return None
        
        metadata = city_data.get('metadata', {})
        return {
            'city': city,
            'pois_count': metadata.get('pois_count', 0),
            'restaurants_count': metadata.get('restaurants_count', 0),
            'experiences_count': metadata.get('experiences_count', 0),
            'clusters_count': metadata.get('clusters_count', 0),
            'cache_info': city_data.get('_cache_info', {}),
            'version': metadata.get('version', 'unknown')
        }
    
    def list_indexed_cities(self) -> List[str]:
        """
        List all indexed cities.
        
        Returns:
            List of city names
        """
        cities = []
        
        for file_path in self.index_dir.glob("*.json"):
            # Skip backup files
            if file_path.suffix == '.backup':
                continue
            
            city_name = file_path.stem.replace('_', ' ').title()
            cities.append(city_name)
        
        return sorted(cities)
    
    def cleanup_expired_indices(self) -> int:
        """
        Clean up expired city indices.
        
        Returns:
            Number of expired files removed
        """
        expired_count = 0
        
        for file_path in self.index_dir.glob("*.json"):
            # Skip backup files
            if file_path.suffix == '.backup':
                continue
            
            if not self.is_cache_valid(file_path):
                try:
                    file_path.unlink()
                    expired_count += 1
                    print(f"🗑️ Removed expired index: {file_path.name}")
                except OSError as e:
                    print(f"⚠️ Error removing expired index {file_path.name}: {e}")
        
        if expired_count > 0:
            print(f"🗑️ Cleaned up {expired_count} expired city indices")
        
        return expired_count
    
    def get_index_system_stats(self) -> Dict:
        """
        Get index system statistics.
        
        Returns:
            Index system statistics
        """
        total_files = len(list(self.index_dir.glob("*.json")))
        backup_files = len(list(self.index_dir.glob("*.backup")))
        
        return {
            'index_directory': str(self.index_dir),
            'total_cities': total_files - backup_files,
            'backup_files': backup_files,
            'cache_expiry_days': self.cache_expiry_days,
            'current_city': self.current_city_name,
            'indexed_cities': self.list_indexed_cities()
        }

# Global city index system instance
global_city_index = CityIndexSystem()

def load_city_index(city: str) -> Optional[Dict]:
    """
    Load city index from file.
    
    Args:
        city: City name
        
    Returns:
        City index data or None if not available
    """
    return global_city_index.load_city_index(city)

def save_city_index(city: str, pois: List[Dict], restaurants: List[Dict], 
                 experiences: List[Dict], clusters: Optional[List[Dict]] = None) -> bool:
    """
    Save city data to index.
    
    Args:
        city: City name
        pois: List of POIs
        restaurants: List of restaurants
        experiences: List of experiences
        clusters: Optional list of clusters
        
    Returns:
        True if successfully saved
    """
    return global_city_index.save_city_index(city, pois, restaurants, experiences, clusters)

def get_city_stats(city: str) -> Optional[Dict]:
    """
    Get statistics for a city index.
    
    Args:
        city: City name
        
    Returns:
        City statistics or None if not available
    """
    return global_city_index.get_city_stats(city)

def list_indexed_cities() -> List[str]:
    """
    List all indexed cities.
    
    Returns:
        List of city names
    """
    return global_city_index.list_indexed_cities()

def cleanup_expired_city_indices() -> int:
    """
    Clean up expired city indices.
    
    Returns:
        Number of expired files removed
    """
    return global_city_index.cleanup_expired_indices()

def get_index_system_stats() -> Dict:
    """Get current index system statistics."""
    return global_city_index.get_index_system_stats()
