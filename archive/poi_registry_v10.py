"""
V10.0 Global POI Registry
Prevents duplicate attractions across all itinerary days.
"""

from typing import Dict, List, Set, Optional
import re

class GlobalPOIRegistry:
    """
    Global registry to prevent duplicate POIs across all days.
    """
    
    def __init__(self):
        self.global_used_pois: Set[str] = set()
        self.deduplication_log: List[Dict] = []
        self.registry_start_time = 0
    
    def create_poi_key(self, poi: Dict) -> str:
        """
        Create a unique key for POI deduplication.
        
        Args:
            poi: POI dictionary
            
        Returns:
            Normalized key string
        """
        # Use normalized_name if available, otherwise normalize the name
        name = poi.get("normalized_name")
        if not name:
            name = poi.get("name", "")
            name = re.sub(r'[^\w\s-]', '', name.lower())
            name = re.sub(r'[-\s]+', '-', name)
            name = name.strip('-')
        
        # Add category to make key more specific
        category = poi.get("category", "unknown").lower()
        
        # Create key: name-category
        key = f"{name}-{category}"
        
        return key
    
    def is_poi_available(self, poi: Dict) -> bool:
        """
        Check if POI is available for inclusion.
        
        Args:
            poi: POI dictionary
            
        Returns:
            True if POI can be used, False if already used
        """
        poi_key = self.create_poi_key(poi)
        
        if poi_key in self.global_used_pois:
            print(f"  ⚠️ POI '{poi.get('name', 'Unknown')}' already used globally")
            return False
        
        return True
    
    def register_poi(self, poi: Dict, context: str = "selection") -> bool:
        """
        Register a POI as used.
        
        Args:
            poi: POI dictionary
            context: Context where POI was used
            
        Returns:
            True if successfully registered, False if already used
        """
        poi_key = self.create_poi_key(poi)
        poi_name = poi.get('name', 'Unknown')
        
        if not self.is_poi_available(poi):
            return False
        
        # Add to global registry
        self.global_used_pois.add(poi_key)
        
        # Log the registration
        log_entry = {
            'poi_name': poi_name,
            'poi_key': poi_key,
            'context': context,
            'category': poi.get('category', 'unknown'),
            'poi_id': poi.get('poi_id')
        }
        self.deduplication_log.append(log_entry)
        
        print(f"  ✅ Registered POI: {poi_name} ({poi.get('category', 'unknown')})")
        print(f"  📊 Global POIs used: {len(self.global_used_pois)}")
        
        return True
    
    def filter_available_pois(self, pois: List[Dict]) -> List[Dict]:
        """
        Filter POIs to only available ones.
        
        Args:
            pois: List of POI dictionaries
            
        Returns:
            List of POIs that haven't been used
        """
        available = []
        duplicates_found = 0
        
        for poi in pois:
            if self.is_poi_available(poi):
                available.append(poi)
            else:
                duplicates_found += 1
                print(f"  ⚠️ Skipping duplicate POI: {poi.get('name', 'Unknown')}")
        
        print(f"📊 POI availability: {len(available)}/{len(pois)} available")
        print(f"  Duplicates removed: {duplicates_found}")
        
        return available
    
    def deduplicate_pois_comprehensive(self, pois: List[Dict]) -> List[Dict]:
        """
        Apply comprehensive deduplication across all POIs.
        
        Args:
            pois: List of POI dictionaries
            
        Returns:
            List of deduplicated POIs
        """
        print(f"🔄 COMPREHENSIVE POI DEDUPLICATION")
        print(f"  Input POIs: {len(pois)}")
        
        # Reset registry for new batch
        self.global_used_pois.clear()
        self.deduplication_log.clear()
        self.registry_start_time = 0
        
        deduplicated = self.filter_available_pois(pois)
        
        print(f"✅ Comprehensive deduplication complete:")
        print(f"  Original: {len(pois)} POIs")
        print(f"  Deduplicated: {len(deduplicated)} POIs")
        print(f"  Duplicates removed: {len(pois) - len(deduplicated)}")
        
        return deduplicated
    
    def get_registry_stats(self) -> Dict:
        """
        Get registry statistics.
        
        Returns:
            Registry statistics dictionary
        """
        # Analyze POI categories
        category_counts = {}
        for log_entry in self.deduplication_log:
            category = log_entry.get('category', 'unknown')
            category_counts[category] = category_counts.get(category, 0) + 1
        
        return {
            'global_used_count': len(self.global_used_pois),
            'total_registrations': len(self.deduplication_log),
            'category_distribution': category_counts,
            'recent_registrations': self.deduplication_log[-10:]  # Last 10 registrations
        }
    
    def export_registry_state(self) -> Dict:
        """
        Export current registry state for persistence.
        
        Returns:
            Registry state dictionary
        """
        return {
            'global_used_pois': list(self.global_used_pois),
            'deduplication_log': self.deduplication_log,
            'export_timestamp': 0
        }
    
    def import_registry_state(self, state: Dict):
        """
        Import registry state from persistence.
        
        Args:
            state: Registry state dictionary
        """
        self.global_used_pois = set(state.get('global_used_pois', []))
        self.deduplication_log = state.get('deduplication_log', [])
        print(f"🔄 Imported POI registry state: {len(self.global_used_pois)} POIs")

# Global registry instance
global_poi_registry = GlobalPOIRegistry()

def reset_poi_registry():
    """Reset the global POI registry."""
    global_poi_registry.global_used_pois.clear()
    global_poi_registry.deduplication_log.clear()
    print(f"🔄 Reset POI registry")

def register_poi(poi: Dict, context: str = "selection") -> bool:
    """
    Register a POI in the global registry.
    
    Args:
        poi: POI dictionary
        context: Context where POI was used
        
    Returns:
        True if successfully registered
    """
    return global_poi_registry.register_poi(poi, context)

def filter_available_pois(pois: List[Dict]) -> List[Dict]:
    """
    Filter POIs to only available ones.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of available POIs
    """
    return global_poi_registry.filter_available_pois(pois)

def deduplicate_pois_comprehensive(pois: List[Dict]) -> List[Dict]:
    """
    Apply comprehensive deduplication across all POIs.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of deduplicated POIs
    """
    return global_poi_registry.deduplicate_pois_comprehensive(pois)

def get_poi_registry_stats() -> Dict:
    """Get current POI registry statistics."""
    return global_poi_registry.get_registry_stats()
