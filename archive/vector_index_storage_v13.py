"""
V13.0 Vector Index Storage
Persistent storage and management of vector indices.
"""

import os
import json
import pickle
import time
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import hashlib

class VectorIndexStorage:
    """
    Persistent storage system for vector indices.
    """
    
    def __init__(self, storage_dir: str = "data/vectors"):
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)
        
        # Index metadata file
        self.metadata_file = os.path.join(storage_dir, "index_metadata.json")
        
        # Load existing metadata
        self.metadata = self._load_metadata()
    
    def _load_metadata(self) -> Dict[str, Any]:
        """Load index metadata from disk."""
        if os.path.exists(self.metadata_file):
            try:
                with open(self.metadata_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ Failed to load metadata: {e}")
        
        return {"indices": {}, "last_updated": None}
    
    def _save_metadata(self) -> None:
        """Save index metadata to disk."""
        try:
            self.metadata["last_updated"] = datetime.now().isoformat()
            with open(self.metadata_file, 'w') as f:
                json.dump(self.metadata, f, indent=2)
        except Exception as e:
            print(f"❌ Failed to save metadata: {e}")
    
    def _get_index_file(self, city: str) -> str:
        """Get the file path for a city's vector index."""
        safe_city_name = city.lower().replace(" ", "_").replace("/", "_")
        return os.path.join(self.storage_dir, f"{safe_city_name}_vector.pkl")
    
    def _get_index_hash(self, pois: List[Dict[str, Any]]) -> str:
        """Generate hash for POI list to detect changes."""
        # Create a deterministic hash from POI data
        poi_data = []
        for poi in sorted(pois, key=lambda x: x.get("name", "")):
            poi_key = {
                "name": poi.get("name", ""),
                "category": poi.get("category", ""),
                "lat": poi.get("lat", poi.get("latitude", "")),
                "lon": poi.get("lon", poi.get("longitude", ""))
            }
            poi_data.append(str(poi_key))
        
        combined_data = "|".join(poi_data)
        return hashlib.md5(combined_data.encode()).hexdigest()
    
    def save_vector_index(
        self, 
        city: str, 
        vectors: Any, 
        metadata: List[Dict[str, Any]], 
        model_name: str = "all-MiniLM-L6-v2"
    ) -> bool:
        """
        Save vector index to persistent storage.
        
        Args:
            city: City name
            vectors: Vector embeddings array
            metadata: POI metadata
            model_name: Name of the model used
            
        Returns:
            True if saved successfully
        """
        try:
            print(f"💾 Saving vector index for {city}...")
            
            # Create index data
            index_data = {
                "city": city,
                "model_name": model_name,
                "vectors": vectors,
                "metadata": metadata,
                "poi_count": len(metadata),
                "vector_dimensions": vectors.shape if hasattr(vectors, 'shape') else len(vectors[0]) if vectors else 0,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "poi_hash": self._get_index_hash(metadata)
            }
            
            # Save to pickle file
            index_file = self._get_index_file(city)
            with open(index_file, 'wb') as f:
                pickle.dump(index_data, f)
            
            # Update metadata
            self.metadata["indices"][city] = {
                "file": index_file,
                "poi_count": len(metadata),
                "vector_dimensions": index_data["vector_dimensions"],
                "model_name": model_name,
                "created_at": index_data["created_at"],
                "updated_at": index_data["updated_at"],
                "poi_hash": index_data["poi_hash"],
                "file_size": os.path.getsize(index_file)
            }
            
            self._save_metadata()
            
            print(f"✅ Vector index saved: {index_file}")
            print(f"  POIs: {len(metadata)}")
            print(f"  Dimensions: {index_data['vector_dimensions']}")
            print(f"  File size: {index_data['file_size'] / 1024 / 1024:.2f} MB")
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to save vector index: {e}")
            return False
    
    def load_vector_index(self, city: str) -> Optional[Dict[str, Any]]:
        """
        Load vector index from persistent storage.
        
        Args:
            city: City name
            
        Returns:
            Index data or None if not found
        """
        try:
            print(f"📁 Loading vector index for {city}...")
            
            # Check if index exists in metadata
            if city not in self.metadata["indices"]:
                print(f"  No index found for {city}")
                return None
            
            index_info = self.metadata["indices"][city]
            index_file = index_info["file"]
            
            # Check if file exists
            if not os.path.exists(index_file):
                print(f"  Index file not found: {index_file}")
                return None
            
            # Load index data
            with open(index_file, 'rb') as f:
                index_data = pickle.load(f)
            
            print(f"✅ Vector index loaded: {index_file}")
            print(f"  POIs: {index_data['poi_count']}")
            print(f"  Dimensions: {index_data['vector_dimensions']}")
            print(f"  Updated: {index_data['updated_at']}")
            
            return index_data
            
        except Exception as e:
            print(f"❌ Failed to load vector index: {e}")
            return None
    
    def index_exists(self, city: str) -> bool:
        """
        Check if vector index exists for a city.
        
        Args:
            city: City name
            
        Returns:
            True if index exists
        """
        return city in self.metadata["indices"] and os.path.exists(self._get_index_file(city))
    
    def is_index_stale(self, city: str, pois: List[Dict[str, Any]], max_age_days: int = 7) -> bool:
        """
        Check if vector index is stale (outdated or too old).
        
        Args:
            city: City name
            pois: Current POI list
            max_age_days: Maximum age in days
            
        Returns:
            True if index is stale
        """
        if city not in self.metadata["indices"]:
            return True
        
        index_info = self.metadata["indices"][city]
        
        # Check age
        try:
            updated_at = datetime.fromisoformat(index_info["updated_at"])
            age = datetime.now() - updated_at
            
            if age > timedelta(days=max_age_days):
                print(f"  Index is {age.days} days old (max: {max_age_days})")
                return True
        except:
            print(f"  Invalid date format in index metadata")
            return True
        
        # Check POI hash
        current_hash = self._get_index_hash(pois)
        if index_info.get("poi_hash") != current_hash:
            print(f"  POI data has changed")
            return True
        
        return False
    
    def delete_vector_index(self, city: str) -> bool:
        """
        Delete vector index for a city.
        
        Args:
            city: City name
            
        Returns:
            True if deleted successfully
        """
        try:
            print(f"🗑️ Deleting vector index for {city}...")
            
            # Remove file
            index_file = self._get_index_file(city)
            if os.path.exists(index_file):
                os.remove(index_file)
                print(f"  Deleted file: {index_file}")
            
            # Remove from metadata
            if city in self.metadata["indices"]:
                del self.metadata["indices"][city]
                self._save_metadata()
                print(f"  Removed from metadata")
            
            print(f"✅ Vector index deleted for {city}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to delete vector index: {e}")
            return False
    
    def list_cities(self) -> List[str]:
        """
        List all cities with vector indices.
        
        Returns:
            List of city names
        """
        return list(self.metadata["indices"].keys())
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics.
        
        Returns:
            Storage statistics
        """
        total_size = 0
        total_pois = 0
        city_count = len(self.metadata["indices"])
        
        for city, info in self.metadata["indices"].items():
            total_size += info.get("file_size", 0)
            total_pois += info.get("poi_count", 0)
        
        return {
            "storage_dir": self.storage_dir,
            "city_count": city_count,
            "total_pois": total_pois,
            "total_size_mb": total_size / 1024 / 1024,
            "avg_size_mb": (total_size / 1024 / 1024) / city_count if city_count > 0 else 0,
            "last_updated": self.metadata.get("last_updated"),
            "cities": self.list_cities()
        }
    
    def cleanup_old_indices(self, max_age_days: int = 30) -> int:
        """
        Clean up old vector indices.
        
        Args:
            max_age_days: Maximum age in days
            
        Returns:
            Number of indices cleaned up
        """
        print(f"🧹 Cleaning up indices older than {max_age_days} days...")
        
        cleaned_count = 0
        cities_to_delete = []
        
        for city, info in self.metadata["indices"].items():
            try:
                updated_at = datetime.fromisoformat(info["updated_at"])
                age = datetime.now() - updated_at
                
                if age > timedelta(days=max_age_days):
                    cities_to_delete.append(city)
            except:
                cities_to_delete.append(city)
        
        for city in cities_to_delete:
            if self.delete_vector_index(city):
                cleaned_count += 1
        
        print(f"✅ Cleaned up {cleaned_count} old indices")
        return cleaned_count

# Global storage instance
_vector_storage = VectorIndexStorage()

# Global functions for easy import
def save_vector_index(city: str, vectors: Any, metadata: List[Dict[str, Any]], model_name: str = "all-MiniLM-L6-v2") -> bool:
    """Save vector index to persistent storage."""
    return _vector_storage.save_vector_index(city, vectors, metadata, model_name)

def load_vector_index(city: str) -> Optional[Dict[str, Any]]:
    """Load vector index from persistent storage."""
    return _vector_storage.load_vector_index(city)

def vector_index_exists(city: str) -> bool:
    """Check if vector index exists for a city."""
    return _vector_storage.index_exists(city)

def is_vector_index_stale(city: str, pois: List[Dict[str, Any]], max_age_days: int = 7) -> bool:
    """Check if vector index is stale."""
    return _vector_storage.is_index_stale(city, pois, max_age_days)

def get_vector_storage_stats() -> Dict[str, Any]:
    """Get vector storage statistics."""
    return _vector_storage.get_storage_stats()
