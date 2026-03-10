"""
V10.0 Performance Tracking System
Tracks and reports detailed performance metrics.
"""

import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class PerformanceMetrics:
    """Performance metrics data class."""
    total_runtime: float = 0.0
    osm_fetch_time: float = 0.0
    poi_processing_time: float = 0.0
    wiki_scoring_time: float = 0.0
    clustering_time: float = 0.0
    routing_time: float = 0.0
    validation_time: float = 0.0
    total_pois_discovered: int = 0
    pois_selected: int = 0
    restaurants_selected: int = 0
    experiences_injected: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

class PerformanceTracker:
    """
    Comprehensive performance tracking system.
    """
    
    def __init__(self):
        self.metrics = PerformanceMetrics()
        self.stage_times: Dict[str, float] = {}
        self.stage_start_times: Dict[str, float] = {}
        self.performance_log: List[Dict] = []
        self.session_start_time = time.time()
        
        # Performance thresholds for alerts
        self.thresholds = {
            'total_runtime': 2.0,      # 2 seconds
            'osm_fetch': 5.0,         # 5 seconds
            'wiki_scoring': 10.0,       # 10 seconds
            'clustering': 3.0,          # 3 seconds
            'routing': 2.0,             # 2 seconds
            'validation': 1.0           # 1 second
        }
    
    def start_stage(self, stage_name: str):
        """
        Start timing a processing stage.
        
        Args:
            stage_name: Name of the stage
        """
        self.stage_start_times[stage_name] = time.time()
        print(f"⏱️ Started stage: {stage_name}")
    
    def end_stage(self, stage_name: str):
        """
        End timing a processing stage.
        
        Args:
            stage_name: Name of the stage
        """
        if stage_name not in self.stage_start_times:
            print(f"⚠️ Stage '{stage_name}' was not started")
            return
        
        stage_time = time.time() - self.stage_start_times[stage_name]
        self.stage_times[stage_name] = stage_time
        
        # Update specific metrics
        if stage_name == 'osm_fetch':
            self.metrics.osm_fetch_time = stage_time
        elif stage_name == 'poi_processing':
            self.metrics.poi_processing_time = stage_time
        elif stage_name == 'wiki_scoring':
            self.metrics.wiki_scoring_time = stage_time
        elif stage_name == 'clustering':
            self.metrics.clustering_time = stage_time
        elif stage_name == 'routing':
            self.metrics.routing_time = stage_time
        elif stage_name == 'validation':
            self.metrics.validation_time = stage_time
        
        # Check threshold
        threshold = self.thresholds.get(stage_name, 5.0)
        status = "✅" if stage_time <= threshold else "⚠️"
        print(f"{status} Completed stage: {stage_name} ({stage_time:.2f}s, threshold: {threshold}s)")
    
    def record_cache_hit(self, cache_type: str):
        """Record a cache hit."""
        self.metrics.cache_hits += 1
        print(f"💾 Cache HIT: {cache_type}")
    
    def record_cache_miss(self, cache_type: str):
        """Record a cache miss."""
        self.metrics.cache_misses += 1
        print(f"❌ Cache MISS: {cache_type}")
    
    def record_poi_discovery(self, count: int):
        """Record POI discovery count."""
        self.metrics.total_pois_discovered = count
        print(f"📍 Discovered {count} POIs")
    
    def record_poi_selection(self, count: int):
        """Record POI selection count."""
        self.metrics.pois_selected = count
        print(f"🎯 Selected {count} POIs")
    
    def record_restaurant_selection(self, count: int):
        """Record restaurant selection count."""
        self.metrics.restaurants_selected = count
        print(f"🍽️ Selected {count} restaurants")
    
    def record_experience_injection(self, count: int):
        """Record experience injection count."""
        self.metrics.experiences_injected = count
        print(f"🎭 Injected {count} experiences")
    
    def record_error(self, error: str, stage: str = "unknown"):
        """Record an error."""
        error_entry = {
            'error': error,
            'stage': stage,
            'timestamp': time.time()
        }
        self.metrics.errors.append(error_entry)
        print(f"❌ ERROR in {stage}: {error}")
    
    def record_warning(self, warning: str, stage: str = "unknown"):
        """Record a warning."""
        warning_entry = {
            'warning': warning,
            'stage': stage,
            'timestamp': time.time()
        }
        self.metrics.warnings.append(warning_entry)
        print(f"⚠️ WARNING in {stage}: {warning}")
    
    def finalize_metrics(self):
        """Finalize all performance metrics."""
        self.metrics.total_runtime = time.time() - self.session_start_time
        
        # Log final metrics
        print(f"📊 FINAL PERFORMANCE METRICS")
        print(f"  Total Runtime: {self.metrics.total_runtime:.2f}s")
        print(f"  POIs Discovered: {self.metrics.total_pois_discovered}")
        print(f"  POIs Selected: {self.metrics.pois_selected}")
        print(f"  Restaurants Selected: {self.metrics.restaurants_selected}")
        print(f"  Experiences Injected: {self.metrics.experiences_injected}")
        print(f"  Cache Hits: {self.metrics.cache_hits}")
        print(f"  Cache Misses: {self.metrics.cache_misses}")
        print(f"  Errors: {len(self.metrics.errors)}")
        print(f"  Warnings: {len(self.metrics.warnings)}")
        
        # Check performance alerts
        self.check_performance_alerts()
    
    def check_performance_alerts(self):
        """Check for performance alerts."""
        alerts = []
        
        # Check total runtime
        if self.metrics.total_runtime > self.thresholds['total_runtime']:
            alerts.append(f"Total runtime exceeded threshold: {self.metrics.total_runtime:.2f}s > {self.thresholds['total_runtime']}s")
        
        # Check stage times
        for stage, threshold in self.thresholds.items():
            if stage in self.stage_times:
                stage_time = self.stage_times[stage]
                if stage_time > threshold:
                    alerts.append(f"Stage '{stage}' exceeded threshold: {stage_time:.2f}s > {threshold}s")
        
        # Report alerts
        if alerts:
            print("🚨 PERFORMANCE ALERTS:")
            for alert in alerts:
                print(f"  {alert}")
        else:
            print("✅ All performance metrics within thresholds")
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive performance summary.
        
        Returns:
            Performance summary dictionary
        """
        cache_total = self.metrics.cache_hits + self.metrics.cache_misses
        cache_hit_rate = (self.metrics.cache_hits / cache_total * 100) if cache_total > 0 else 0
        
        return {
            'total_runtime_seconds': self.metrics.total_runtime,
            'total_runtime_formatted': f"{self.metrics.total_runtime:.2f}s",
            'stage_times': self.stage_times.copy(),
            'poi_metrics': {
                'discovered': self.metrics.total_pois_discovered,
                'selected': self.metrics.pois_selected,
                'selection_rate': (self.metrics.pois_selected / self.metrics.total_pois_discovered * 100) if self.metrics.total_pois_discovered > 0 else 0
            },
            'restaurant_metrics': {
                'selected': self.metrics.restaurants_selected
            },
            'experience_metrics': {
                'injected': self.metrics.experiences_injected
            },
            'cache_metrics': {
                'hits': self.metrics.cache_hits,
                'misses': self.metrics.cache_misses,
                'hit_rate_percent': cache_hit_rate
            },
            'quality_metrics': {
                'errors_count': len(self.metrics.errors),
                'warnings_count': len(self.metrics.warnings),
                'success_rate': 100 - (len(self.metrics.errors) / max(1, self.metrics.total_pois_discovered) * 100)
            },
            'performance_alerts': len([alert for alert in self.metrics.errors + self.metrics.warnings if 'threshold' in alert.lower()]),
            'timestamp': datetime.now().isoformat()
        }
    
    def export_metrics(self) -> Dict[str, Any]:
        """
        Export metrics for persistence.
        
        Returns:
            Exportable metrics dictionary
        """
        return {
            'metrics': self.metrics.__dict__,
            'stage_times': self.stage_times,
            'performance_log': self.performance_log,
            'thresholds': self.thresholds,
            'export_timestamp': time.time()
        }

# Global performance tracker instance
global_performance_tracker = PerformanceTracker()

def start_performance_stage(stage_name: str):
    """Start timing a processing stage."""
    global_performance_tracker.start_stage(stage_name)

def end_performance_stage(stage_name: str):
    """End timing a processing stage."""
    global_performance_tracker.end_stage(stage_name)

def record_cache_hit(cache_type: str):
    """Record a cache hit."""
    global_performance_tracker.record_cache_hit(cache_type)

def record_cache_miss(cache_type: str):
    """Record a cache miss."""
    global_performance_tracker.record_cache_miss(cache_type)

def record_poi_discovery(count: int):
    """Record POI discovery count."""
    global_performance_tracker.record_poi_discovery(count)

def record_poi_selection(count: int):
    """Record POI selection count."""
    global_performance_tracker.record_poi_selection(count)

def record_restaurant_selection(count: int):
    """Record restaurant selection count."""
    global_performance_tracker.record_restaurant_selection(count)

def record_experience_injection(count: int):
    """Record experience injection count."""
    global_performance_tracker.record_experience_injection(count)

def finalize_performance_metrics():
    """Finalize all performance metrics."""
    global_performance_tracker.finalize_metrics()

def get_performance_summary() -> Dict[str, Any]:
    """Get comprehensive performance summary."""
    return global_performance_tracker.get_performance_summary()
