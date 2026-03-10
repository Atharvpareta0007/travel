"""
V13.0 Performance Tracker
Comprehensive performance monitoring and logging.
"""

import time
import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import defaultdict
import threading

class PerformanceTracker:
    """
    Advanced performance tracking system.
    """
    
    def __init__(self, log_dir: str = "logs/performance"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # Performance metrics
        self.metrics = {
            "stages": defaultdict(list),
            "requests": [],
            "cache_stats": {
                "hits": 0,
                "misses": 0,
                "total_requests": 0
            },
            "vector_stats": {
                "search_time": [],
                "index_load_time": [],
                "index_build_time": []
            },
            "route_stats": {
                "optimization_time": [],
                "poi_count": [],
                "distance": []
            }
        }
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Current request tracking
        self.current_request = None
        self.request_start_time = None
    
    def start_request(self, request_id: str, city: str, days: int) -> None:
        """
        Start tracking a new request.
        
        Args:
            request_id: Unique request identifier
            city: City name
            days: Number of days
        """
        with self._lock:
            self.current_request = {
                "request_id": request_id,
                "city": city,
                "days": days,
                "start_time": time.time(),
                "stages": {},
                "cache_hits": 0,
                "cache_misses": 0
            }
            self.request_start_time = time.time()
    
    def end_request(self, success: bool = True, error: Optional[str] = None) -> Dict[str, Any]:
        """
        End current request tracking.
        
        Args:
            success: Whether request was successful
            error: Error message if failed
            
        Returns:
            Request performance summary
        """
        with self._lock:
            if not self.current_request:
                return {}
            
            end_time = time.time()
            total_time = end_time - self.request_start_time
            
            # Complete request data
            request_data = self.current_request.copy()
            request_data.update({
                "end_time": end_time,
                "total_time": total_time,
                "success": success,
                "error": error,
                "cache_hit_rate": request_data["cache_hits"] / max(1, request_data["cache_hits"] + request_data["cache_misses"])
            })
            
            # Store in metrics
            self.metrics["requests"].append(request_data)
            
            # Update cache stats
            self.metrics["cache_stats"]["hits"] += request_data["cache_hits"]
            self.metrics["cache_stats"]["misses"] += request_data["cache_misses"]
            self.metrics["cache_stats"]["total_requests"] += 1
            
            # Reset current request
            self.current_request = None
            self.request_start_time = None
            
            return request_data
    
    def start_stage(self, stage_name: str) -> None:
        """
        Start timing a performance stage.
        
        Args:
            stage_name: Name of the stage
        """
        with self._lock:
            if self.current_request:
                self.current_request["stages"][stage_name] = {
                    "start_time": time.time()
                }
            
            self.metrics["stages"][stage_name].append({
                "start_time": time.time()
            })
    
    def end_stage(self, stage_name: str) -> float:
        """
        End timing a performance stage.
        
        Args:
            stage_name: Name of the stage
            
        Returns:
            Stage duration in seconds
        """
        with self._lock:
            end_time = time.time()
            duration = 0.0
            
            # Update current request
            if self.current_request and stage_name in self.current_request["stages"]:
                start_time = self.current_request["stages"][stage_name]["start_time"]
                duration = end_time - start_time
                self.current_request["stages"][stage_name]["duration"] = duration
            
            # Update metrics
            if self.metrics["stages"][stage_name]:
                last_stage = self.metrics["stages"][stage_name][-1]
                if "start_time" in last_stage:
                    start_time = last_stage["start_time"]
                    duration = end_time - start_time
                    last_stage["duration"] = duration
                    last_stage["end_time"] = end_time
            
            return duration
    
    def record_cache_hit(self, cache_type: str = "default") -> None:
        """Record a cache hit."""
        with self._lock:
            if self.current_request:
                self.current_request["cache_hits"] += 1
    
    def record_cache_miss(self, cache_type: str = "default") -> None:
        """Record a cache miss."""
        with self._lock:
            if self.current_request:
                self.current_request["cache_misses"] += 1
    
    def record_vector_search_time(self, duration: float, results_count: int) -> None:
        """
        Record vector search performance.
        
        Args:
            duration: Search duration in seconds
            results_count: Number of results returned
        """
        with self._lock:
            self.metrics["vector_stats"]["search_time"].append(duration)
    
    def record_vector_index_load_time(self, duration: float, poi_count: int) -> None:
        """
        Record vector index load performance.
        
        Args:
            duration: Load duration in seconds
            poi_count: Number of POIs loaded
        """
        with self._lock:
            self.metrics["vector_stats"]["index_load_time"].append(duration)
    
    def record_vector_index_build_time(self, duration: float, poi_count: int) -> None:
        """
        Record vector index build performance.
        
        Args:
            duration: Build duration in seconds
            poi_count: Number of POIs indexed
        """
        with self._lock:
            self.metrics["vector_stats"]["index_build_time"].append(duration)
    
    def record_route_optimization_time(self, duration: float, poi_count: int, distance: float) -> None:
        """
        Record route optimization performance.
        
        Args:
            duration: Optimization duration in seconds
            poi_count: Number of POIs optimized
            distance: Total route distance
        """
        with self._lock:
            self.metrics["route_stats"]["optimization_time"].append(duration)
            self.metrics["route_stats"]["poi_count"].append(poi_count)
            self.metrics["route_stats"]["distance"].append(distance)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive performance summary.
        
        Returns:
            Performance summary
        """
        with self._lock:
            summary = {
                "timestamp": datetime.now().isoformat(),
                "cache_stats": self._calculate_cache_stats(),
                "stage_stats": self._calculate_stage_stats(),
                "vector_stats": self._calculate_vector_stats(),
                "route_stats": self._calculate_route_stats(),
                "request_stats": self._calculate_request_stats()
            }
            
            return summary
    
    def _calculate_cache_stats(self) -> Dict[str, Any]:
        """Calculate cache statistics."""
        cache_stats = self.metrics["cache_stats"]
        total_requests = cache_stats["total_requests"]
        
        if total_requests == 0:
            return {
                "hit_rate": 0.0,
                "total_requests": 0,
                "hits": 0,
                "misses": 0
            }
        
        hit_rate = cache_stats["hits"] / total_requests
        
        return {
            "hit_rate": hit_rate,
            "total_requests": total_requests,
            "hits": cache_stats["hits"],
            "misses": cache_stats["misses"]
        }
    
    def _calculate_stage_stats(self) -> Dict[str, Any]:
        """Calculate stage statistics."""
        stage_stats = {}
        
        for stage_name, stages in self.metrics["stages"].items():
            if not stages:
                continue
            
            durations = [s.get("duration", 0) for s in stages if "duration" in s]
            
            if durations:
                stage_stats[stage_name] = {
                    "count": len(durations),
                    "avg_time": sum(durations) / len(durations),
                    "min_time": min(durations),
                    "max_time": max(durations),
                    "total_time": sum(durations)
                }
        
        return stage_stats
    
    def _calculate_vector_stats(self) -> Dict[str, Any]:
        """Calculate vector statistics."""
        vector_stats = {}
        
        for stat_name, values in self.metrics["vector_stats"].items():
            if not values:
                vector_stats[stat_name] = {
                    "count": 0,
                    "avg": 0.0,
                    "min": 0.0,
                    "max": 0.0
                }
                continue
            
            vector_stats[stat_name] = {
                "count": len(values),
                "avg": sum(values) / len(values),
                "min": min(values),
                "max": max(values)
            }
        
        return vector_stats
    
    def _calculate_route_stats(self) -> Dict[str, Any]:
        """Calculate route statistics."""
        route_stats = {}
        
        for stat_name, values in self.metrics["route_stats"].items():
            if not values:
                route_stats[stat_name] = {
                    "count": 0,
                    "avg": 0.0,
                    "min": 0.0,
                    "max": 0.0
                }
                continue
            
            route_stats[stat_name] = {
                "count": len(values),
                "avg": sum(values) / len(values),
                "min": min(values),
                "max": max(values)
            }
        
        return route_stats
    
    def _calculate_request_stats(self) -> Dict[str, Any]:
        """Calculate request statistics."""
        requests = self.metrics["requests"]
        
        if not requests:
            return {
                "total_requests": 0,
                "success_rate": 0.0,
                "avg_total_time": 0.0,
                "avg_cache_hit_rate": 0.0
            }
        
        successful_requests = [r for r in requests if r.get("success", False)]
        total_times = [r.get("total_time", 0) for r in requests]
        cache_hit_rates = [r.get("cache_hit_rate", 0) for r in requests]
        
        return {
            "total_requests": len(requests),
            "successful_requests": len(successful_requests),
            "success_rate": len(successful_requests) / len(requests),
            "avg_total_time": sum(total_times) / len(total_times),
            "min_total_time": min(total_times),
            "max_total_time": max(total_times),
            "avg_cache_hit_rate": sum(cache_hit_rates) / len(cache_hit_rates)
        }
    
    def save_performance_log(self) -> None:
        """Save performance metrics to log file."""
        with self._lock:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = os.path.join(self.log_dir, f"performance_{timestamp}.json")
            
            try:
                with open(log_file, 'w') as f:
                    json.dump(self.get_performance_summary(), f, indent=2)
                
                print(f"📊 Performance log saved: {log_file}")
            except Exception as e:
                print(f"❌ Failed to save performance log: {e}")
    
    def reset_metrics(self) -> None:
        """Reset all performance metrics."""
        with self._lock:
            self.metrics = {
                "stages": defaultdict(list),
                "requests": [],
                "cache_stats": {
                    "hits": 0,
                    "misses": 0,
                    "total_requests": 0
                },
                "vector_stats": {
                    "search_time": [],
                    "index_load_time": [],
                    "index_build_time": []
                },
                "route_stats": {
                    "optimization_time": [],
                    "poi_count": [],
                    "distance": []
                }
            }
            
            self.current_request = None
            self.request_start_time = None

# Global performance tracker instance
_performance_tracker = PerformanceTracker()

# Global functions for easy import
def start_performance_tracking(request_id: str, city: str, days: int) -> None:
    """Start performance tracking for a request."""
    _performance_tracker.start_request(request_id, city, days)

def end_performance_tracking(success: bool = True, error: Optional[str] = None) -> Dict[str, Any]:
    """End performance tracking for current request."""
    return _performance_tracker.end_request(success, error)

def start_performance_stage(stage_name: str) -> None:
    """Start timing a performance stage."""
    _performance_tracker.start_stage(stage_name)

def end_performance_stage(stage_name: str) -> float:
    """End timing a performance stage."""
    return _performance_tracker.end_stage(stage_name)

def record_cache_hit(cache_type: str = "default") -> None:
    """Record a cache hit."""
    _performance_tracker.record_cache_hit(cache_type)

def record_cache_miss(cache_type: str = "default") -> None:
    """Record a cache miss."""
    _performance_tracker.record_cache_miss(cache_type)

def record_vector_performance(search_time: float, index_load_time: Optional[float] = None, index_build_time: Optional[float] = None) -> None:
    """Record vector performance metrics."""
    _performance_tracker.record_vector_search_time(search_time, 0)
    if index_load_time is not None:
        _performance_tracker.record_vector_index_load_time(index_load_time, 0)
    if index_build_time is not None:
        _performance_tracker.record_vector_index_build_time(index_build_time, 0)

def get_performance_summary() -> Dict[str, Any]:
    """Get comprehensive performance summary."""
    return _performance_tracker.get_performance_summary()

def save_performance_log() -> None:
    """Save performance metrics to log file."""
    _performance_tracker.save_performance_log()
