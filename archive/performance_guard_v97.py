"""
V9.7 Performance Guard Layer
Adds time guards and batch limits for heavy operations.
"""

import time
from typing import Dict, List, Optional, Callable, Any

# Performance limits
WIKIPEDIA_BATCH_LIMIT = 40
OSM_FETCH_TIMEOUT = 30  # seconds
TOTAL_PROCESSING_TIMEOUT = 120  # seconds
CLUSTERING_TIMEOUT = 10  # seconds

class PerformanceGuard:
    """Guard against performance issues in heavy operations."""
    
    def __init__(self):
        self.start_time = time.time()
        self.operation_times = {}
        self.timeouts = {
            'wikipedia_scoring': WIKIPEDIA_BATCH_LIMIT,
            'osm_fetch': OSM_FETCH_TIMEOUT,
            'total_processing': TOTAL_PROCESSING_TIMEOUT,
            'clustering': CLUSTERING_TIMEOUT
        }
    
    def check_time_guard(self, operation: str, start_time: Optional[float] = None) -> bool:
        """
        Check if operation has exceeded time limit.
        
        Args:
            operation: Operation name
            start_time: Start time (uses global start if None)
            
        Returns:
            True if within time limit, False if exceeded
        """
        current_time = time.time()
        check_start = start_time or self.start_time
        elapsed = current_time - check_start
        
        # Get timeout for operation
        timeout = self.timeouts.get(operation, TOTAL_PROCESSING_TIMEOUT)
        
        if elapsed > timeout:
            print(f"⏱️ TIME LIMIT EXCEEDED for {operation}: {elapsed:.1f}s > {timeout}s")
            return False
        
        return True
    
    def start_operation(self, operation: str) -> float:
        """Start timing an operation."""
        start_time = time.time()
        self.operation_times[operation] = start_time
        return start_time
    
    def end_operation(self, operation: str) -> float:
        """End timing an operation."""
        if operation in self.operation_times:
            elapsed = time.time() - self.operation_times[operation]
            print(f"⏱️ {operation}: {elapsed:.2f}s")
            return elapsed
        return 0.0
    
    def batch_process_with_limit(self, items: List[Dict], 
                                processor: Callable, 
                                batch_size: int = WIKIPEDIA_BATCH_LIMIT,
                                operation_name: str = "batch_process") -> List[Dict]:
        """
        Process items in batches with performance limits.
        
        Args:
            items: List of items to process
            processor: Processing function
            batch_size: Maximum items per batch
            operation_name: Name for logging
            
        Returns:
            Processed items
        """
        print(f"🔄 BATCH PROCESSING: {len(items)} items (limit: {batch_size})")
        
        if len(items) <= batch_size:
            # Process all items if under limit
            return processor(items)
        
        # Process in batches
        processed_items = []
        total_batches = (len(items) + batch_size - 1) // batch_size
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            batch_num = i // batch_size + 1
            
            print(f"🔄 Processing batch {batch_num}/{total_batches}: {len(batch)} items")
            
            # Check time guard
            if not self.check_time_guard(operation_name):
                print(f"⏱️ Time limit reached, stopping at batch {batch_num}")
                break
            
            # Process batch
            try:
                batch_start = time.time()
                processed_batch = processor(batch)
                processed_items.extend(processed_batch)
                
                batch_time = time.time() - batch_start
                print(f"✅ Batch {batch_num} completed: {batch_time:.2f}s")
                
            except Exception as e:
                print(f"❌ Batch {batch_num} failed: {e}")
                continue
        
        print(f"🔄 BATCH PROCESSING COMPLETE: {len(processed_items)} items processed")
        return processed_items
    
    def limit_pois_by_importance(self, pois: List[Dict], limit: int = WIKIPEDIA_BATCH_LIMIT) -> List[Dict]:
        """
        Limit POIs by importance score for performance.
        
        Args:
            pois: List of POIs
            limit: Maximum number of POIs to keep
            
        Returns:
            Limited POI list
        """
        if len(pois) <= limit:
            return pois
        
        print(f"🔪 LIMITING POIs: {len(pois)} → {limit} by importance")
        
        # Sort by importance score
        sorted_pois = sorted(pois, 
                            key=lambda x: x.get('importance', 0) + x.get('authority_score', 0), 
                            reverse=True)
        
        limited_pois = sorted_pois[:limit]
        
        print(f"🔪 POIs limited: kept top {limit} by importance")
        return limited_pois
    
    def get_performance_summary(self) -> Dict:
        """Get performance summary."""
        total_time = time.time() - self.start_time
        
        return {
            'total_time_seconds': total_time,
            'total_time_formatted': f"{total_time:.2f}s",
            'operations': len(self.operation_times),
            'timeouts': self.timeouts
        }

# Global performance guard instance
performance_guard = PerformanceGuard()

def check_time_guard(operation: str, start_time: Optional[float] = None) -> bool:
    """Convenience function for time guard checking."""
    return performance_guard.check_time_guard(operation, start_time)

def batch_process_with_limit(items: List[Dict], 
                           processor: Callable, 
                           batch_size: int = WIKIPEDIA_BATCH_LIMIT,
                           operation_name: str = "batch_process") -> List[Dict]:
    """Convenience function for batch processing."""
    return performance_guard.batch_process_with_limit(items, processor, batch_size, operation_name)

def limit_pois_by_importance(pois: List[Dict], limit: int = WIKIPEDIA_BATCH_LIMIT) -> List[Dict]:
    """Convenience function for POI limiting."""
    return performance_guard.limit_pois_by_importance(pois, limit)

def get_performance_summary() -> Dict:
    """Get performance summary."""
    return performance_guard.get_performance_summary()
