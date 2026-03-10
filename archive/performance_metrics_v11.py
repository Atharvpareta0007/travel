"""
V11.0 Performance Metrics Expansion
Comprehensive performance tracking for production monitoring.
"""

import time
import json
import os
from typing import Dict, List, Any, Optional
from collections import defaultdict
from datetime import datetime

class PerformanceMetrics:
    """
    Comprehensive performance metrics collection and analysis.
    """
    
    def __init__(self):
        self.metrics = {
            "stages": {},
            "cache": {
                "hits": 0,
                "misses": 0,
                "total_requests": 0
            },
            "osm": {
                "requests": 0,
                "rate_limited": 0,
                "errors": 0
            },
            "itinerary": {
                "total_generated": 0,
                "successful": 0,
                "failed": 0,
                "avg_runtime": 0.0,
                "avg_pois": 0,
                "avg_restaurants": 0,
                "avg_experiences": 0
            },
            "system": {
                "start_time": time.time(),
                "version": "v11.0"
            }
        }
        self.stage_start_times = {}
    
    def start_stage(self, stage_name: str) -> None:
        """
        Start timing a performance stage.
        
        Args:
            stage_name: Name of the stage
        """
        self.stage_start_times[stage_name] = time.time()
        
        if stage_name not in self.metrics["stages"]:
            self.metrics["stages"][stage_name] = {
                "count": 0,
                "total_time": 0.0,
                "avg_time": 0.0,
                "min_time": float('inf'),
                "max_time": float('-inf')
            }
    
    def end_stage(self, stage_name: str) -> None:
        """
        End timing a performance stage.
        
        Args:
            stage_name: Name of the stage
        """
        if stage_name not in self.stage_start_times:
            return
        
        start_time = self.stage_start_times.pop(stage_name)
        duration = time.time() - start_time
        
        stage_metrics = self.metrics["stages"][stage_name]
        stage_metrics["count"] += 1
        stage_metrics["total_time"] += duration
        stage_metrics["avg_time"] = stage_metrics["total_time"] / stage_metrics["count"]
        stage_metrics["min_time"] = min(stage_metrics["min_time"], duration)
        stage_metrics["max_time"] = max(stage_metrics["max_time"], duration)
    
    def record_cache_hit(self, cache_type: str = "default") -> None:
        """Record a cache hit."""
        self.metrics["cache"]["hits"] += 1
        self.metrics["cache"]["total_requests"] += 1
    
    def record_cache_miss(self, cache_type: str = "default") -> None:
        """Record a cache miss."""
        self.metrics["cache"]["misses"] += 1
        self.metrics["cache"]["total_requests"] += 1
    
    def record_osm_request(self) -> None:
        """Record an OSM API request."""
        self.metrics["osm"]["requests"] += 1
    
    def record_osm_rate_limit(self) -> None:
        """Record an OSM rate limit hit."""
        self.metrics["osm"]["rate_limited"] += 1
    
    def record_osm_error(self) -> None:
        """Record an OSM API error."""
        self.metrics["osm"]["errors"] += 1
    
    def record_itinerary_generation(self, success: bool, runtime: float, pois: int, restaurants: int, experiences: int) -> None:
        """
        Record itinerary generation metrics.
        
        Args:
            success: Whether generation was successful
            runtime: Total runtime in seconds
            pois: Number of POIs selected
            restaurants: Number of restaurants selected
            experiences: Number of experiences injected
        """
        self.metrics["itinerary"]["total_generated"] += 1
        
        if success:
            self.metrics["itinerary"]["successful"] += 1
        else:
            self.metrics["itinerary"]["failed"] += 1
        
        # Update averages
        total = self.metrics["itinerary"]["total_generated"]
        current_avg = self.metrics["itinerary"]["avg_runtime"]
        self.metrics["itinerary"]["avg_runtime"] = (current_avg * (total - 1) + runtime) / total
        
        self.metrics["itinerary"]["avg_pois"] = (self.metrics["itinerary"]["avg_pois"] * (total - 1) + pois) / total
        self.metrics["itinerary"]["avg_restaurants"] = (self.metrics["itinerary"]["avg_restaurants"] * (total - 1) + restaurants) / total
        self.metrics["itinerary"]["avg_experiences"] = (self.metrics["itinerary"]["avg_experiences"] * (total - 1) + experiences) / total
    
    def get_cache_hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.metrics["cache"]["total_requests"]
        if total == 0:
            return 0.0
        return self.metrics["cache"]["hits"] / total
    
    def get_success_rate(self) -> float:
        """Calculate itinerary success rate."""
        total = self.metrics["itinerary"]["total_generated"]
        if total == 0:
            return 0.0
        return self.metrics["itinerary"]["successful"] / total
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive performance summary.
        
        Returns:
            Performance summary dictionary
        """
        total_runtime = time.time() - self.metrics["system"]["start_time"]
        
        # Calculate stage performance
        stage_summary = {}
        for stage_name, stage_data in self.metrics["stages"].items():
            if stage_data["count"] > 0:
                stage_summary[stage_name] = {
                    "calls": stage_data["count"],
                    "avg_time": stage_data["avg_time"],
                    "total_time": stage_data["total_time"],
                    "min_time": stage_data["min_time"],
                    "max_time": stage_data["max_time"]
                }
        
        return {
            "system": {
                "version": self.metrics["system"]["version"],
                "uptime": total_runtime,
                "timestamp": datetime.now().isoformat()
            },
            "cache": {
                "hit_rate": self.get_cache_hit_rate(),
                "hits": self.metrics["cache"]["hits"],
                "misses": self.metrics["cache"]["misses"],
                "total_requests": self.metrics["cache"]["total_requests"]
            },
            "osm": {
                "requests": self.metrics["osm"]["requests"],
                "rate_limited": self.metrics["osm"]["rate_limited"],
                "errors": self.metrics["osm"]["errors"],
                "success_rate": 1.0 - (self.metrics["osm"]["errors"] / max(self.metrics["osm"]["requests"], 1))
            },
            "itinerary": {
                "success_rate": self.get_success_rate(),
                "total_generated": self.metrics["itinerary"]["total_generated"],
                "successful": self.metrics["itinerary"]["successful"],
                "failed": self.metrics["itinerary"]["failed"],
                "avg_runtime": self.metrics["itinerary"]["avg_runtime"],
                "avg_pois": self.metrics["itinerary"]["avg_pois"],
                "avg_restaurants": self.metrics["itinerary"]["avg_restaurants"],
                "avg_experiences": self.metrics["itinerary"]["avg_experiences"]
            },
            "stages": stage_summary
        }
    
    def save_metrics(self, filename: str = None) -> None:
        """
        Save performance metrics to file.
        
        Args:
            filename: Optional filename for metrics file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_metrics_{timestamp}.json"
        
        filepath = os.path.join("data", filename)
        os.makedirs("data", exist_ok=True)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.get_summary(), f, indent=2, ensure_ascii=False)
            
            print(f"📊 Performance metrics saved: {filepath}")
            
        except Exception as e:
            print(f"❌ Error saving metrics: {e}")
    
    def reset_metrics(self) -> None:
        """Reset all performance metrics."""
        self.__init__()

# Global performance metrics instance
_performance_metrics = PerformanceMetrics()

def start_performance_stage(stage_name: str) -> None:
    """Start timing a performance stage."""
    _performance_metrics.start_stage(stage_name)

def end_performance_stage(stage_name: str) -> None:
    """End timing a performance stage."""
    _performance_metrics.end_stage(stage_name)

def record_cache_hit(cache_type: str = "default") -> None:
    """Record a cache hit."""
    _performance_metrics.record_cache_hit(cache_type)

def record_cache_miss(cache_type: str = "default") -> None:
    """Record a cache miss."""
    _performance_metrics.record_cache_miss(cache_type)

def record_osm_request() -> None:
    """Record an OSM API request."""
    _performance_metrics.record_osm_request()

def record_osm_rate_limit() -> None:
    """Record an OSM rate limit hit."""
    _performance_metrics.record_osm_rate_limit()

def record_osm_error() -> None:
    """Record an OSM API error."""
    _performance_metrics.record_osm_error()

def record_itinerary_generation(success: bool, runtime: float, pois: int, restaurants: int, experiences: int) -> None:
    """Record itinerary generation metrics."""
    _performance_metrics.record_itinerary_generation(success, runtime, pois, restaurants, experiences)

def get_performance_summary() -> Dict[str, Any]:
    """Get comprehensive performance summary."""
    return _performance_metrics.get_summary()

def save_performance_metrics(filename: str = None) -> None:
    """Save performance metrics to file."""
    _performance_metrics.save_metrics(filename)

def reset_performance_metrics() -> None:
    """Reset all performance metrics."""
    _performance_metrics.reset_metrics()
