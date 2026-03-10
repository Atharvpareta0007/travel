"""
V13.0 Performance Metrics Collector
Comprehensive performance monitoring and metrics collection.
"""

import os
import sys
import time
import json
import threading
import psutil
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict, deque
import statistics

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.performance_tracker_v13 import get_performance_summary, save_performance_log

class PerformanceMetricsCollector:
    """
    Comprehensive performance metrics collection system.
    """
    
    def __init__(self, collection_interval: float = 1.0):
        self.collection_interval = collection_interval
        self.is_collecting = False
        self.collection_thread = None
        
        # Metrics storage
        self.metrics_history = deque(maxlen=3600)  # 1 hour of data at 1s intervals
        self.real_time_metrics = {}
        self.aggregated_metrics = defaultdict(list)
        
        # Performance counters
        self.request_count = 0
        self.error_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Timing data
        self.request_times = deque(maxlen=1000)
        self.vector_search_times = deque(maxlen=1000)
        self.route_optimization_times = deque(maxlen=1000)
        
        # System metrics
        self.system_metrics = {
            "cpu_percent": deque(maxlen=3600),
            "memory_percent": deque(maxlen=3600),
            "disk_io_read": deque(maxlen=3600),
            "disk_io_write": deque(maxlen=3600),
            "network_sent": deque(maxlen=3600),
            "network_recv": deque(maxlen=3600)
        }
        
        # Lock for thread safety
        self.metrics_lock = threading.Lock()
    
    def start_collection(self):
        """Start metrics collection in background thread."""
        if self.is_collecting:
            print("⚠️ Metrics collection already running")
            return
        
        self.is_collecting = True
        self.collection_thread = threading.Thread(target=self._collection_loop, daemon=True)
        self.collection_thread.start()
        print("📊 Started performance metrics collection")
    
    def stop_collection(self):
        """Stop metrics collection."""
        self.is_collecting = False
        if self.collection_thread:
            self.collection_thread.join(timeout=5)
        print("📊 Stopped performance metrics collection")
    
    def _collection_loop(self):
        """Main collection loop running in background thread."""
        while self.is_collecting:
            try:
                timestamp = time.time()
                
                # Collect system metrics
                system_metrics = self._collect_system_metrics()
                
                # Collect application metrics
                app_metrics = self._collect_application_metrics()
                
                # Combine metrics
                combined_metrics = {
                    "timestamp": timestamp,
                    "system": system_metrics,
                    "application": app_metrics
                }
                
                # Store metrics
                with self.metrics_lock:
                    self.metrics_history.append(combined_metrics)
                    self.real_time_metrics = combined_metrics
                
                # Update system metrics history
                for key, value in system_metrics.items():
                    if key in self.system_metrics:
                        self.system_metrics[key].append(value)
                
                time.sleep(self.collection_interval)
                
            except Exception as e:
                print(f"❌ Metrics collection error: {e}")
                time.sleep(self.collection_interval)
    
    def _collect_system_metrics(self) -> Dict[str, Any]:
        """
        Collect system-level metrics.
        
        Returns:
            System metrics dictionary
        """
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=None)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk I/O metrics
            disk_io = psutil.disk_io_counters()
            disk_read = disk_io.read_bytes if disk_io else 0
            disk_write = disk_io.write_bytes if disk_io else 0
            
            # Network metrics
            network = psutil.net_io_counters()
            net_sent = network.bytes_sent if network else 0
            net_recv = network.bytes_recv if network else 0
            
            return {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_io_read_mb": disk_read / (1024**2),
                "disk_io_write_mb": disk_write / (1024**2),
                "network_sent_mb": net_sent / (1024**2),
                "network_recv_mb": net_recv / (1024**2)
            }
            
        except Exception as e:
            print(f"❌ System metrics collection failed: {e}")
            return {}
    
    def _collect_application_metrics(self) -> Dict[str, Any]:
        """
        Collect application-level metrics.
        
        Returns:
            Application metrics dictionary
        """
        try:
            # Get performance summary from tracker
            perf_summary = get_performance_summary()
            
            # Calculate request statistics
            with self.metrics_lock:
                request_stats = {
                    "total_requests": self.request_count,
                    "error_count": self.error_count,
                    "cache_hits": self.cache_hits,
                    "cache_misses": self.cache_misses,
                    "cache_hit_rate": self.cache_hits / max(1, self.cache_hits + self.cache_misses),
                    "error_rate": self.error_count / max(1, self.request_count)
                }
                
                # Timing statistics
                timing_stats = {}
                
                if self.request_times:
                    request_times_list = list(self.request_times)
                    timing_stats["request_time"] = {
                        "avg": statistics.mean(request_times_list),
                        "median": statistics.median(request_times_list),
                        "min": min(request_times_list),
                        "max": max(request_times_list),
                        "p95": sorted(request_times_list)[int(len(request_times_list) * 0.95)],
                        "count": len(request_times_list)
                    }
                
                if self.vector_search_times:
                    vector_times_list = list(self.vector_search_times)
                    timing_stats["vector_search_time"] = {
                        "avg": statistics.mean(vector_times_list),
                        "median": statistics.median(vector_times_list),
                        "min": min(vector_times_list),
                        "max": max(vector_times_list),
                        "p95": sorted(vector_times_list)[int(len(vector_times_list) * 0.95)],
                        "count": len(vector_times_list)
                    }
                
                if self.route_optimization_times:
                    route_times_list = list(self.route_optimization_times)
                    timing_stats["route_optimization_time"] = {
                        "avg": statistics.mean(route_times_list),
                        "median": statistics.median(route_times_list),
                        "min": min(route_times_list),
                        "max": max(route_times_list),
                        "p95": sorted(route_times_list)[int(len(route_times_list) * 0.95)],
                        "count": len(route_times_list)
                    }
            
            # Combine with performance summary
            app_metrics = {
                "requests": request_stats,
                "timing": timing_stats,
                "stages": perf_summary.get("stage_stats", {}),
                "cache_stats": perf_summary.get("cache_stats", {}),
                "vector_stats": perf_summary.get("vector_stats", {}),
                "route_stats": perf_summary.get("route_stats", {})
            }
            
            return app_metrics
            
        except Exception as e:
            print(f"❌ Application metrics collection failed: {e}")
            return {}
    
    def record_request(self, duration: float, success: bool = True):
        """
        Record a request completion.
        
        Args:
            duration: Request duration in seconds
            success: Whether request was successful
        """
        with self.metrics_lock:
            self.request_count += 1
            self.request_times.append(duration)
            
            if not success:
                self.error_count += 1
            else:
                # Record successful request time for performance tracking
                if duration > 0:
                    self.request_times.append(duration)
    
    def record_cache_hit(self):
        """Record a cache hit."""
        with self.metrics_lock:
            self.cache_hits += 1
    
    def record_cache_miss(self):
        """Record a cache miss."""
        with self.metrics_lock:
            self.cache_misses += 1
    
    def record_vector_search_time(self, duration: float):
        """
        Record vector search time.
        
        Args:
            duration: Vector search duration in seconds
        """
        with self.metrics_lock:
            self.vector_search_times.append(duration)
    
    def record_route_optimization_time(self, duration: float):
        """
        Record route optimization time.
        
        Args:
            duration: Route optimization duration in seconds
        """
        with self.metrics_lock:
            self.route_optimization_times.append(duration)
    
    def get_real_time_metrics(self) -> Dict[str, Any]:
        """
        Get current real-time metrics.
        
        Returns:
            Current metrics
        """
        with self.metrics_lock:
            return self.real_time_metrics.copy()
    
    def get_aggregated_metrics(self, duration_minutes: int = 5) -> Dict[str, Any]:
        """
        Get aggregated metrics for a time window.
        
        Args:
            duration_minutes: Time window in minutes
            
        Returns:
            Aggregated metrics
        """
        cutoff_time = time.time() - (duration_minutes * 60)
        
        with self.metrics_lock:
            # Filter metrics within time window
            recent_metrics = [
                metric for metric in self.metrics_history
                if metric["timestamp"] >= cutoff_time
            ]
        
        if not recent_metrics:
            return {}
        
        # Aggregate system metrics
        cpu_values = [m["system"].get("cpu_percent", 0) for m in recent_metrics if "system" in m]
        memory_values = [m["system"].get("memory_percent", 0) for m in recent_metrics if "system" in m]
        
        # Aggregate application metrics
        request_rates = []
        error_rates = []
        cache_hit_rates = []
        
        for metric in recent_metrics:
            app = metric.get("application", {})
            if "requests" in app:
                requests = app["requests"]
                request_rates.append(requests.get("error_rate", 0))
                cache_hit_rates.append(requests.get("cache_hit_rate", 0))
        
        aggregated = {
            "time_window_minutes": duration_minutes,
            "sample_count": len(recent_metrics),
            "system": {
                "avg_cpu_percent": statistics.mean(cpu_values) if cpu_values else 0,
                "max_cpu_percent": max(cpu_values) if cpu_values else 0,
                "avg_memory_percent": statistics.mean(memory_values) if memory_values else 0,
                "max_memory_percent": max(memory_values) if memory_values else 0
            },
            "application": {
                "avg_error_rate": statistics.mean(request_rates) if request_rates else 0,
                "max_error_rate": max(request_rates) if request_rates else 0,
                "avg_cache_hit_rate": statistics.mean(cache_hit_rates) if cache_hit_rates else 0,
                "min_cache_hit_rate": min(cache_hit_rates) if cache_hit_rates else 0
            }
        }
        
        return aggregated
    
    def export_metrics(self, filename: str = None) -> str:
        """
        Export metrics to JSON file.
        
        Args:
            filename: Output filename (auto-generated if None)
            
        Returns:
            Filename of exported metrics
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_metrics_{timestamp}.json"
        
        # Create logs directory
        os.makedirs("logs", exist_ok=True)
        filepath = os.path.join("logs", filename)
        
        # Prepare export data
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "collection_interval": self.collection_interval,
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "total_cache_hits": self.cache_hits,
            "total_cache_misses": self.cache_misses,
            "real_time_metrics": self.real_time_metrics,
            "aggregated_5min": self.get_aggregated_metrics(5),
            "aggregated_15min": self.get_aggregated_metrics(15),
            "aggregated_1hour": self.get_aggregated_metrics(60),
            "metrics_history": list(self.metrics_history)
        }
        
        try:
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            print(f"💾 Performance metrics exported: {filepath}")
            return filepath
            
        except Exception as e:
            print(f"❌ Failed to export metrics: {e}")
            return None
    
    def generate_performance_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive performance report.
        
        Returns:
            Performance report
        """
        current_metrics = self.get_real_time_metrics()
        aggregated_5min = self.get_aggregated_metrics(5)
        aggregated_15min = self.get_aggregated_metrics(15)
        
        # Calculate performance score
        performance_score = 0.0
        score_factors = []
        
        # Factor 1: Error rate (should be low)
        error_rate = current_metrics.get("application", {}).get("requests", {}).get("error_rate", 0)
        if error_rate < 0.05:  # Less than 5%
            performance_score += 25
            score_factors.append("Error rate: Excellent")
        elif error_rate < 0.1:  # Less than 10%
            performance_score += 15
            score_factors.append("Error rate: Good")
        else:
            score_factors.append("Error rate: Needs improvement")
        
        # Factor 2: Response time (should be fast)
        request_time = current_metrics.get("application", {}).get("timing", {}).get("request_time", {})
        avg_response_time = request_time.get("avg", 0)
        if avg_response_time < 1.0:  # Less than 1 second
            performance_score += 25
            score_factors.append("Response time: Excellent")
        elif avg_response_time < 2.0:  # Less than 2 seconds
            performance_score += 15
            score_factors.append("Response time: Good")
        else:
            score_factors.append("Response time: Needs improvement")
        
        # Factor 3: Cache hit rate (should be high)
        cache_hit_rate = current_metrics.get("application", {}).get("requests", {}).get("cache_hit_rate", 0)
        if cache_hit_rate > 0.8:  # Greater than 80%
            performance_score += 25
            score_factors.append("Cache hit rate: Excellent")
        elif cache_hit_rate > 0.6:  # Greater than 60%
            performance_score += 15
            score_factors.append("Cache hit rate: Good")
        else:
            score_factors.append("Cache hit rate: Needs improvement")
        
        # Factor 4: System resources (should be reasonable)
        cpu_percent = current_metrics.get("system", {}).get("cpu_percent", 0)
        memory_percent = current_metrics.get("system", {}).get("memory_percent", 0)
        
        if cpu_percent < 70 and memory_percent < 80:
            performance_score += 25
            score_factors.append("System resources: Excellent")
        elif cpu_percent < 85 and memory_percent < 90:
            performance_score += 15
            score_factors.append("System resources: Good")
        else:
            score_factors.append("System resources: Needs improvement")
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "performance_score": performance_score,
            "performance_grade": self._get_performance_grade(performance_score),
            "score_factors": score_factors,
            "current_metrics": current_metrics,
            "aggregated_metrics": {
                "last_5min": aggregated_5min,
                "last_15min": aggregated_15min
            },
            "recommendations": self._generate_recommendations(current_metrics, performance_score)
        }
        
        return report
    
    def _get_performance_grade(self, score: float) -> str:
        """Get performance grade from score."""
        if score >= 90:
            return "A+ (Excellent)"
        elif score >= 80:
            return "A (Very Good)"
        elif score >= 70:
            return "B (Good)"
        elif score >= 60:
            return "C (Fair)"
        elif score >= 50:
            return "D (Poor)"
        else:
            return "F (Critical)"
    
    def _generate_recommendations(self, metrics: Dict[str, Any], score: float) -> List[str]:
        """Generate performance recommendations."""
        recommendations = []
        
        # Check error rate
        error_rate = metrics.get("application", {}).get("requests", {}).get("error_rate", 0)
        if error_rate > 0.1:
            recommendations.append("High error rate detected. Review error logs and improve error handling.")
        
        # Check response time
        request_time = metrics.get("application", {}).get("timing", {}).get("request_time", {})
        avg_response_time = request_time.get("avg", 0)
        if avg_response_time > 2.0:
            recommendations.append("Slow response times. Consider optimizing algorithms or adding caching.")
        
        # Check cache hit rate
        cache_hit_rate = metrics.get("application", {}).get("requests", {}).get("cache_hit_rate", 0)
        if cache_hit_rate < 0.6:
            recommendations.append("Low cache hit rate. Review caching strategy and increase cache coverage.")
        
        # Check system resources
        cpu_percent = metrics.get("system", {}).get("cpu_percent", 0)
        memory_percent = metrics.get("system", {}).get("memory_percent", 0)
        
        if cpu_percent > 80:
            recommendations.append("High CPU usage. Consider optimizing CPU-intensive operations.")
        
        if memory_percent > 85:
            recommendations.append("High memory usage. Check for memory leaks and optimize data structures.")
        
        # Check vector search performance
        vector_time = metrics.get("application", {}).get("timing", {}).get("vector_search_time", {})
        avg_vector_time = vector_time.get("avg", 0)
        if avg_vector_time > 0.5:
            recommendations.append("Slow vector search. Consider optimizing vector index or reducing dimensionality.")
        
        if not recommendations:
            recommendations.append("Performance looks good! Continue monitoring.")
        
        return recommendations

# Global metrics collector instance
_metrics_collector = PerformanceMetricsCollector()

# Global functions for easy import
def start_metrics_collection():
    """Start performance metrics collection."""
    _metrics_collector.start_collection()

def stop_metrics_collection():
    """Stop performance metrics collection."""
    _metrics_collector.stop_collection()

def record_request_metrics(duration: float, success: bool = True):
    """Record request completion metrics."""
    _metrics_collector.record_request(duration, success)

def record_cache_metrics(hit: bool):
    """Record cache hit/miss metrics."""
    if hit:
        _metrics_collector.record_cache_hit()
    else:
        _metrics_collector.record_cache_miss()

def record_vector_search_metrics(duration: float):
    """Record vector search metrics."""
    _metrics_collector.record_vector_search_time(duration)

def get_current_metrics() -> Dict[str, Any]:
    """Get current performance metrics."""
    return _metrics_collector.get_real_time_metrics()

def export_performance_metrics(filename: str = None) -> str:
    """Export performance metrics to file."""
    return _metrics_collector.export_metrics(filename)

def generate_performance_report() -> Dict[str, Any]:
    """Generate comprehensive performance report."""
    return _metrics_collector.generate_performance_report()
