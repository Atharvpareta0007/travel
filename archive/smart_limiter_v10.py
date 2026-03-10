"""
V10.0 Smart POI Limiting System
Prevents heavy processing with intelligent limits.
"""

from typing import Dict, List, Tuple, Optional
import time

# Processing limits for performance
MAX_POI_PROCESSING = 80
MAX_WIKI_SCORING = 40
MAX_CLUSTERING_POIS = 60
MAX_ROUTE_OPTIMIZATION = 30

# Importance scoring weights
IMPORTANCE_WEIGHTS = {
    'wikipedia_score': 0.4,
    'authority_score': 0.3,
    'tier_score': 0.2,
    'category_boost': 0.1
}

class SmartLimiter:
    """
    Smart limiting system to prevent heavy processing.
    """
    
    def __init__(self):
        self.limits = {
            'poi_processing': MAX_POI_PROCESSING,
            'wiki_scoring': MAX_WIKI_SCORING,
            'clustering': MAX_CLUSTERING_POIS,
            'route_optimization': MAX_ROUTE_OPTIMIZATION
        }
        self.limiting_log: List[Dict] = []
        self.processing_start_time = 0
    
    def calculate_importance_score(self, poi: Dict) -> float:
        """
        Calculate importance score for POI prioritization.
        
        Args:
            poi: POI dictionary
            
        Returns:
            Importance score (higher = more important)
        """
        # Get individual scores
        wiki_score = poi.get('wikipedia_score', 0)
        authority_score = poi.get('authority_score', 0)
        tier = poi.get('tier', 'T3')
        category = poi.get('category', '').lower()
        
        # Convert tier to numeric score
        tier_scores = {'T1': 100, 'T2': 60, 'T3': 20}
        tier_score = tier_scores.get(tier, 20)
        
        # Category boost
        category_boosts = {
            'landmark': 20,
            'heritage': 15,
            'museum': 10,
            'nature': 8,
            'culture': 5
        }
        category_boost = category_boosts.get(category, 0)
        
        # Calculate weighted score
        importance = (
            wiki_score * IMPORTANCE_WEIGHTS['wikipedia_score'] +
            authority_score * IMPORTANCE_WEIGHTS['authority_score'] +
            tier_score * IMPORTANCE_WEIGHTS['tier_score'] +
            category_boost * IMPORTANCE_WEIGHTS['category_boost']
        )
        
        return importance
    
    def limit_pois_by_importance(self, pois: List[Dict], 
                                limit_type: str = "poi_processing") -> List[Dict]:
        """
        Limit POIs by importance score.
        
        Args:
            pois: List of POI dictionaries
            limit_type: Type of limit to apply
            
        Returns:
            Limited list of POIs
        """
        limit = self.limits.get(limit_type, MAX_POI_PROCESSING)
        
        if len(pois) <= limit:
            print(f"📊 No limiting needed: {len(pois)} ≤ {limit}")
            return pois
        
        print(f"🔪 LIMITING POIs by importance")
        print(f"  Input POIs: {len(pois)}")
        print(f"  Limit: {limit}")
        print(f"  Limit type: {limit_type}")
        
        # Calculate importance scores
        scored_pois = []
        for poi in pois:
            importance = self.calculate_importance_score(poi)
            poi_copy = poi.copy()
            poi_copy['importance_score'] = importance
            scored_pois.append(poi_copy)
        
        # Sort by importance
        scored_pois.sort(key=lambda x: x['importance_score'], reverse=True)
        
        # Apply limit
        limited_pois = scored_pois[:limit]
        skipped_pois = scored_pois[limit:]
        
        # Log the limiting
        log_entry = {
            'limit_type': limit_type,
            'input_count': len(pois),
            'output_count': len(limited_pois),
            'skipped_count': len(skipped_pois),
            'min_importance': limited_pois[-1]['importance_score'] if limited_pois else 0,
            'max_importance': limited_pois[0]['importance_score'] if limited_pois else 0,
            'processing_time': time.time() - self.processing_start_time
        }
        self.limiting_log.append(log_entry)
        
        print(f"  Limited to: {len(limited_pois)} POIs")
        print(f"  Skipped: {len(skipped_pois)} POIs")
        if limited_pois:
            print(f"  Importance range: {limited_pois[-1]['importance_score']:.1f} - {limited_pois[0]['importance_score']:.1f}")
        
        return limited_pois
    
    def should_skip_heavy_operation(self, operation: str, 
                                 current_time: Optional[float] = None) -> bool:
        """
        Check if heavy operation should be skipped based on time.
        
        Args:
            operation: Operation name
            current_time: Current timestamp
            
        Returns:
            True if operation should be skipped
        """
        if current_time is None:
            current_time = time.time()
        
        elapsed = current_time - self.processing_start_time
        
        # Time limits for different operations
        time_limits = {
            'wikipedia_scoring': 30,  # 30 seconds
            'clustering': 15,          # 15 seconds
            'route_optimization': 10,  # 10 seconds
            'total_processing': 90      # 90 seconds total
        }
        
        time_limit = time_limits.get(operation, 30)
        
        if elapsed > time_limit:
            print(f"⏱️ TIME LIMIT: Skipping {operation} (elapsed: {elapsed:.1f}s > {time_limit}s)")
            return True
        
        return False
    
    def apply_smart_limits(self, pois: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Apply smart limits for different processing stages.
        
        Args:
            pois: List of POI dictionaries
            
        Returns:
            Dictionary with limited POIs for different stages
        """
        print(f"🧠 APPLYING SMART LIMITS")
        print(f"  Input POIs: {len(pois)}")
        
        self.processing_start_time = time.time()
        
        # Apply different limits for different stages
        limited_pois = {
            'poi_processing': self.limit_pois_by_importance(pois, 'poi_processing'),
            'wiki_scoring': self.limit_pois_by_importance(pois, 'wiki_scoring'),
            'clustering': self.limit_pois_by_importance(pois, 'clustering'),
            'route_optimization': self.limit_pois_by_importance(pois, 'route_optimization')
        }
        
        print(f"✅ Smart limits applied:")
        for stage, stage_pois in limited_pois.items():
            print(f"  {stage}: {len(stage_pois)} POIs")
        
        return limited_pois
    
    def get_limiting_stats(self) -> Dict:
        """
        Get limiting statistics.
        
        Returns:
            Limiting statistics dictionary
        """
        total_operations = len(self.limiting_log)
        
        if total_operations == 0:
            return {
                'total_operations': 0,
                'average_reduction': 0,
                'most_common_limit_type': None
            }
        
        # Calculate statistics
        total_input = sum(log['input_count'] for log in self.limiting_log)
        total_output = sum(log['output_count'] for log in self.limiting_log)
        average_reduction = (total_input - total_output) / total_operations
        
        # Find most common limit type
        limit_types = [log['limit_type'] for log in self.limiting_log]
        most_common = max(set(limit_types), key=limit_types.count) if limit_types else None
        
        return {
            'total_operations': total_operations,
            'total_input_processed': total_input,
            'total_output_processed': total_output,
            'average_reduction': average_reduction,
            'most_common_limit_type': most_common,
            'recent_operations': self.limiting_log[-5:]  # Last 5 operations
        }
    
    def reset_for_new_processing(self):
        """Reset for new processing session."""
        self.limiting_log.clear()
        self.processing_start_time = time.time()
        print(f"🧠 Reset smart limiter for new processing")

# Global smart limiter instance
global_smart_limiter = SmartLimiter()

def limit_pois_by_importance(pois: List[Dict], limit_type: str = "poi_processing") -> List[Dict]:
    """
    Limit POIs by importance score.
    
    Args:
        pois: List of POI dictionaries
        limit_type: Type of limit to apply
        
    Returns:
        Limited list of POIs
    """
    return global_smart_limiter.limit_pois_by_importance(pois, limit_type)

def should_skip_heavy_operation(operation: str, current_time: Optional[float] = None) -> bool:
    """
    Check if heavy operation should be skipped based on time.
    
    Args:
        operation: Operation name
        current_time: Current timestamp
        
    Returns:
        True if operation should be skipped
    """
    return global_smart_limiter.should_skip_heavy_operation(operation, current_time)

def apply_smart_limits(pois: List[Dict]) -> Dict[str, List[Dict]]:
    """
    Apply smart limits for different processing stages.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        Dictionary with limited POIs for different stages
    """
    return global_smart_limiter.apply_smart_limits(pois)

def get_smart_limiter_stats() -> Dict:
    """Get current smart limiter statistics."""
    return global_smart_limiter.get_limiting_stats()
