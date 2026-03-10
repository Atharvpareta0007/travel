"""
OSM Rate Limiter
Prevents OpenStreetMap API rate limit failures.
"""

import time
import threading
from typing import Optional

class OSMRateLimiter:
    """
    Simple rate limiter for OSM API calls.
    Ensures maximum 1 request per second.
    """
    
    def __init__(self, max_requests_per_second: float = 1.0):
        self.max_requests_per_second = max_requests_per_second
        self.last_call_time = 0.0
        self.lock = threading.Lock()
    
    def wait_if_needed(self) -> None:
        """
        Wait if rate limit would be exceeded.
        
        This method is thread-safe and should be called before any OSM request.
        """
        with self.lock:
            current_time = time.time()
            time_since_last_call = current_time - self.last_call_time
            
            # Calculate minimum time between requests
            min_interval = 1.0 / self.max_requests_per_second
            
            if time_since_last_call < min_interval:
                sleep_time = min_interval - time_since_last_call
                print(f"⏱️ Rate limiting: waiting {sleep_time:.2f}s")
                time.sleep(sleep_time)
            
            self.last_call_time = time.time()
    
    def get_stats(self) -> dict:
        """Get rate limiter statistics."""
        current_time = time.time()
        time_since_last = current_time - self.last_call_time
        return {
            "last_call": self.last_call_time,
            "time_since_last": time_since_last,
            "max_requests_per_second": self.max_requests_per_second
        }

# Global rate limiter instance
_osm_rate_limiter = OSMRateLimiter()

def wait_for_osm_rate_limit() -> None:
    """Wait if OSM rate limit would be exceeded."""
    _osm_rate_limiter.wait_if_needed()

def get_osm_rate_stats() -> dict:
    """Get OSM rate limiter statistics."""
    return _osm_rate_limiter.get_stats()
