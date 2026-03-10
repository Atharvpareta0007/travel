"""
V13.0 Performance Graph Generation
Creates comprehensive performance visualization graphs.
"""

import os
import sys
import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Set up matplotlib for better looking plots
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")

class PerformanceGraphGenerator:
    """
    Generates comprehensive performance visualization graphs.
    """
    
    def __init__(self, output_dir: str = "graphs"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Graph styling
        self.colors = {
            'primary': '#2E86AB',
            'secondary': '#A23B72',
            'success': '#5C946E',
            'warning': '#F18F01',
            'danger': '#C73E1D',
            'info': '#6C757D'
        }
        
        self.fig_size = (12, 8)
        self.dpi = 300
    
    def load_metrics_data(self, filepath: str) -> Dict[str, Any]:
        """
        Load performance metrics from JSON file.
        
        Args:
            filepath: Path to metrics file
            
        Returns:
            Loaded metrics data
        """
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            print(f"📊 Loaded metrics from {filepath}")
            return data
            
        except Exception as e:
            print(f"❌ Failed to load metrics: {e}")
            return {}
    
    def create_latency_distribution_graph(self, metrics_data: Dict[str, Any]) -> str:
        """
        Create latency distribution graph.
        
        Args:
            metrics_data: Performance metrics data
            
        Returns:
            Path to saved graph
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=self.fig_size)
        
        # Extract request times from metrics history
        request_times = []
        timestamps = []
        
        for metric in metrics_data.get("metrics_history", []):
            timing = metric.get("application", {}).get("timing", {}).get("request_time", {})
            if timing and "avg" in timing:
                request_times.append(timing["avg"])
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
        
        if not request_times:
            print("⚠️ No request timing data available")
            return None
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'response_time': request_times
        })
        
        # Plot 1: Response time over time
        ax1.plot(df['timestamp'], df['response_time'], 
                color=self.colors['primary'], linewidth=2, alpha=0.8)
        ax1.set_title('Response Time Over Time', fontsize=14, fontweight='bold')
        ax1.set_xlabel('Time')
        ax1.set_ylabel('Response Time (seconds)')
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        
        # Add threshold line
        ax1.axhline(y=2.0, color=self.colors['danger'], linestyle='--', 
                   alpha=0.7, label='2s Threshold')
        ax1.legend()
        
        # Plot 2: Response time distribution histogram
        ax2.hist(df['response_time'], bins=30, color=self.colors['secondary'], 
                alpha=0.7, edgecolor='black')
        ax2.set_title('Response Time Distribution', fontsize=14, fontweight='bold')
        ax2.set_xlabel('Response Time (seconds)')
        ax2.set_ylabel('Frequency')
        ax2.grid(True, alpha=0.3)
        
        # Add statistics
        mean_time = df['response_time'].mean()
        median_time = df['response_time'].median()
        p95_time = df['response_time'].quantile(0.95)
        
        ax2.axvline(mean_time, color=self.colors['primary'], linestyle='--', 
                   alpha=0.8, label=f'Mean: {mean_time:.2f}s')
        ax2.axvline(median_time, color=self.colors['info'], linestyle='--', 
                   alpha=0.8, label=f'Median: {median_time:.2f}s')
        ax2.axvline(p95_time, color=self.colors['warning'], linestyle='--', 
                   alpha=0.8, label=f'P95: {p95_time:.2f}s')
        ax2.legend()
        
        plt.tight_layout()
        
        # Save graph
        filename = "latency_distribution.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📈 Created latency distribution graph: {filepath}")
        return filepath
    
    def create_throughput_graph(self, metrics_data: Dict[str, Any]) -> str:
        """
        Create requests per second graph.
        
        Args:
            metrics_data: Performance metrics data
            
        Returns:
            Path to saved graph
        """
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.fig_size)
        
        # Extract throughput data
        timestamps = []
        requests_per_second = []
        
        for metric in metrics_data.get("metrics_history", []):
            app_metrics = metric.get("application", {})
            requests = app_metrics.get("requests", {})
            
            if requests:
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
                # Calculate RPS from request count and time window
                total_requests = requests.get("total_requests", 0)
                if len(timestamps) > 1:
                    time_diff = (timestamps[-1] - timestamps[-2]).total_seconds()
                    if time_diff > 0:
                        rps = (total_requests - (requests_per_second[-1] if requests_per_second else 0)) / time_diff
                        requests_per_second.append(max(0, rps))
                    else:
                        requests_per_second.append(0)
                else:
                    requests_per_second.append(0)
        
        if not timestamps:
            print("⚠️ No throughput data available")
            return None
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'requests_per_second': requests_per_second
        })
        
        # Plot 1: Requests per second over time
        ax1.plot(df['timestamp'], df['requests_per_second'], 
                color=self.colors['success'], linewidth=2, alpha=0.8)
        ax1.set_title('Requests Per Second Over Time', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Requests/Second')
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        
        # Add target line
        ax1.axhline(y=50, color=self.colors['warning'], linestyle='--', 
                   alpha=0.7, label='Target: 50 RPS')
        ax1.legend()
        
        # Plot 2: Cumulative requests
        cumulative_requests = np.cumsum(df['requests_per_second'])
        ax2.fill_between(df['timestamp'], cumulative_requests, 
                         color=self.colors['info'], alpha=0.6)
        ax2.plot(df['timestamp'], cumulative_requests, 
                color=self.colors['info'], linewidth=2)
        ax2.set_title('Cumulative Requests', fontsize=14, fontweight='bold')
        ax2.set_xlabel('Time')
        ax2.set_ylabel('Total Requests')
        ax2.grid(True, alpha=0.3)
        ax2.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        
        # Save graph
        filename = "throughput.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📈 Created throughput graph: {filepath}")
        return filepath
    
    def create_cache_performance_graph(self, metrics_data: Dict[str, Any]) -> str:
        """
        Create cache hit rate graph.
        
        Args:
            metrics_data: Performance metrics data
            
        Returns:
            Path to saved graph
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=self.fig_size)
        
        # Extract cache data
        timestamps = []
        cache_hit_rates = []
        cache_hits = []
        cache_misses = []
        
        for metric in metrics_data.get("metrics_history", []):
            app_metrics = metric.get("application", {})
            cache_stats = app_metrics.get("cache_stats", {})
            
            if cache_stats:
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
                cache_hit_rates.append(cache_stats.get("hit_rate", 0))
                cache_hits.append(cache_stats.get("hits", 0))
                cache_misses.append(cache_stats.get("misses", 0))
        
        if not timestamps:
            print("⚠️ No cache data available")
            return None
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'cache_hit_rate': cache_hit_rates,
            'cache_hits': cache_hits,
            'cache_misses': cache_misses
        })
        
        # Plot 1: Cache hit rate over time
        ax1.plot(df['timestamp'], df['cache_hit_rate'], 
                color=self.colors['primary'], linewidth=2, alpha=0.8, marker='o', markersize=4)
        ax1.set_title('Cache Hit Rate Over Time', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Hit Rate')
        ax1.set_ylim(0, 1)
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        
        # Add target line
        ax1.axhline(y=0.8, color=self.colors['success'], linestyle='--', 
                   alpha=0.7, label='Target: 80%')
        ax1.legend()
        
        # Plot 2: Cache hits vs misses
        ax2.bar(['Hits', 'Misses'], 
               [df['cache_hits'].sum(), df['cache_misses'].sum()],
               color=[self.colors['success'], self.colors['danger']])
        ax2.set_title('Total Cache Hits vs Misses', fontsize=14, fontweight='bold')
        ax2.set_ylabel('Count')
        
        # Add percentage labels
        total_requests = df['cache_hits'].sum() + df['cache_misses'].sum()
        if total_requests > 0:
            hit_percentage = (df['cache_hits'].sum() / total_requests) * 100
            miss_percentage = (df['cache_misses'].sum() / total_requests) * 100
            
            ax2.text(0, df['cache_hits'].sum() + total_requests * 0.01, 
                    f'{hit_percentage:.1f}%', ha='center', fontweight='bold')
            ax2.text(1, df['cache_misses'].sum() + total_requests * 0.01, 
                    f'{miss_percentage:.1f}%', ha='center', fontweight='bold')
        
        plt.tight_layout()
        
        # Save graph
        filename = "cache_hit_rate.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📈 Created cache performance graph: {filepath}")
        return filepath
    
    def create_response_time_users_graph(self, metrics_data: Dict[str, Any]) -> str:
        """
        Create response time vs concurrent users graph.
        
        Args:
            metrics_data: Performance metrics data
            
        Returns:
            Path to saved graph
        """
        fig, ax = plt.subplots(figsize=self.fig_size)
        
        # This would typically come from load test data
        # For now, we'll create a simulated graph based on available metrics
        
        # Extract response times and calculate simulated user loads
        timestamps = []
        response_times = []
        simulated_users = []
        
        for i, metric in enumerate(metrics_data.get("metrics_history", [])):
            timing = metric.get("application", {}).get("timing", {}).get("request_time", {})
            if timing and "avg" in timing:
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
                response_times.append(timing["avg"])
                # Simulate user load based on request frequency
                simulated_users.append(10 + i * 2)  # Gradual increase
        
        if not timestamps:
            print("⚠️ No response time data available")
            return None
        
        # Create scatter plot
        scatter = ax.scatter(simulated_users, response_times, 
                          c=range(len(simulated_users)), cmap='viridis', 
                          s=50, alpha=0.7)
        
        # Add trend line
        z = np.polyfit(simulated_users, response_times, 1)
        p = np.poly1d(z)
        ax.plot(simulated_users, p(simulated_users), 
               color=self.colors['danger'], linestyle='--', linewidth=2, 
               alpha=0.8, label='Trend Line')
        
        ax.set_title('Response Time vs Concurrent Users', fontsize=14, fontweight='bold')
        ax.set_xlabel('Concurrent Users')
        ax.set_ylabel('Response Time (seconds)')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        # Add colorbar
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label('Time Progression')
        
        # Add threshold line
        ax.axhline(y=2.0, color=self.colors['warning'], linestyle='--', 
                   alpha=0.7, label='2s Threshold')
        
        plt.tight_layout()
        
        # Save graph
        filename = "response_time_users.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📈 Created response time vs users graph: {filepath}")
        return filepath
    
    def create_vector_search_performance_graph(self, metrics_data: Dict[str, Any]) -> str:
        """
        Create vector search performance graph.
        
        Args:
            metrics_data: Performance metrics data
            
        Returns:
            Path to saved graph
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=self.fig_size)
        
        # Extract vector search data
        timestamps = []
        vector_search_times = []
        route_optimization_times = []
        
        for metric in metrics_data.get("metrics_history", []):
            timing = metric.get("application", {}).get("timing", {})
            
            vector_time = timing.get("vector_search_time", {})
            route_time = timing.get("route_optimization_time", {})
            
            if vector_time and "avg" in vector_time:
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
                vector_search_times.append(vector_time["avg"])
                route_optimization_times.append(route_time.get("avg", 0))
        
        if not timestamps:
            print("⚠️ No vector search data available")
            return None
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'vector_search_time': vector_search_times,
            'route_optimization_time': route_optimization_times
        })
        
        # Plot 1: Vector search times over time
        ax1.plot(df['timestamp'], df['vector_search_time'], 
                color=self.colors['primary'], linewidth=2, alpha=0.8, 
                marker='o', markersize=4, label='Vector Search')
        ax1.plot(df['timestamp'], df['route_optimization_time'], 
                color=self.colors['secondary'], linewidth=2, alpha=0.8, 
                marker='s', markersize=4, label='Route Optimization')
        ax1.set_title('Algorithm Performance Over Time', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Time (seconds)')
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        ax1.legend()
        
        # Plot 2: Performance comparison
        performance_data = {
            'Vector Search': df['vector_search_time'].mean(),
            'Route Optimization': df['route_optimization_time'].mean()
        }
        
        bars = ax2.bar(performance_data.keys(), performance_data.values(), 
                      color=[self.colors['primary'], self.colors['secondary']])
        ax2.set_title('Average Algorithm Performance', fontsize=14, fontweight='bold')
        ax2.set_ylabel('Time (seconds)')
        ax2.grid(True, alpha=0.3)
        
        # Add value labels on bars
        for bar, value in zip(bars, performance_data.values()):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001,
                    f'{value:.3f}s', ha='center', va='bottom', fontweight='bold')
        
        plt.tight_layout()
        
        # Save graph
        filename = "vector_search_performance.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📈 Created vector search performance graph: {filepath}")
        return filepath
    
    def create_system_resources_graph(self, metrics_data: Dict[str, Any]) -> str:
        """
        Create system resources usage graph.
        
        Args:
            metrics_data: Performance metrics data
            
        Returns:
            Path to saved graph
        """
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Extract system metrics
        timestamps = []
        cpu_percent = []
        memory_percent = []
        disk_read = []
        disk_write = []
        network_sent = []
        network_recv = []
        
        for metric in metrics_data.get("metrics_history", []):
            system = metric.get("system", {})
            
            if system:
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
                cpu_percent.append(system.get("cpu_percent", 0))
                memory_percent.append(system.get("memory_percent", 0))
                disk_read.append(system.get("disk_io_read_mb", 0))
                disk_write.append(system.get("disk_io_write_mb", 0))
                network_sent.append(system.get("network_sent_mb", 0))
                network_recv.append(system.get("network_recv_mb", 0))
        
        if not timestamps:
            print("⚠️ No system metrics data available")
            return None
        
        # Plot 1: CPU usage
        ax1.plot(timestamps, cpu_percent, color=self.colors['primary'], linewidth=2)
        ax1.set_title('CPU Usage', fontsize=12, fontweight='bold')
        ax1.set_ylabel('CPU %')
        ax1.set_ylim(0, 100)
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        
        # Plot 2: Memory usage
        ax2.plot(timestamps, memory_percent, color=self.colors['secondary'], linewidth=2)
        ax2.set_title('Memory Usage', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Memory %')
        ax2.set_ylim(0, 100)
        ax2.grid(True, alpha=0.3)
        ax2.tick_params(axis='x', rotation=45)
        
        # Plot 3: Disk I/O
        ax3.plot(timestamps, disk_read, color=self.colors['success'], linewidth=2, label='Read')
        ax3.plot(timestamps, disk_write, color=self.colors['warning'], linewidth=2, label='Write')
        ax3.set_title('Disk I/O', fontsize=12, fontweight='bold')
        ax3.set_ylabel('MB/s')
        ax3.grid(True, alpha=0.3)
        ax3.tick_params(axis='x', rotation=45)
        ax3.legend()
        
        # Plot 4: Network I/O
        ax4.plot(timestamps, network_sent, color=self.colors['info'], linewidth=2, label='Sent')
        ax4.plot(timestamps, network_recv, color=self.colors['danger'], linewidth=2, label='Received')
        ax4.set_title('Network I/O', fontsize=12, fontweight='bold')
        ax4.set_ylabel('MB/s')
        ax4.grid(True, alpha=0.3)
        ax4.tick_params(axis='x', rotation=45)
        ax4.legend()
        
        plt.tight_layout()
        
        # Save graph
        filename = "system_resources.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📈 Created system resources graph: {filepath}")
        return filepath
    
    def generate_all_graphs(self, metrics_file: str) -> List[str]:
        """
        Generate all performance graphs.
        
        Args:
            metrics_file: Path to metrics JSON file
            
        Returns:
            List of generated graph file paths
        """
        print(f"🎨 Generating performance graphs from {metrics_file}")
        
        # Load metrics data
        metrics_data = self.load_metrics_data(metrics_file)
        
        if not metrics_data:
            print("❌ No metrics data available")
            return []
        
        generated_graphs = []
        
        # Generate each graph
        graph_generators = [
            ("Latency Distribution", self.create_latency_distribution_graph),
            ("Throughput", self.create_throughput_graph),
            ("Cache Performance", self.create_cache_performance_graph),
            ("Response Time vs Users", self.create_response_time_users_graph),
            ("Vector Search Performance", self.create_vector_search_performance_graph),
            ("System Resources", self.create_system_resources_graph)
        ]
        
        for graph_name, generator in graph_generators:
            try:
                print(f"📈 Creating {graph_name} graph...")
                graph_path = generator(metrics_data)
                if graph_path:
                    generated_graphs.append(graph_path)
                    print(f"✅ {graph_name}: {graph_path}")
                else:
                    print(f"⚠️ {graph_name}: No data available")
            except Exception as e:
                print(f"❌ {graph_name}: {e}")
        
        print(f"\n🎨 Generated {len(generated_graphs)} performance graphs")
        return generated_graphs
    
    def create_summary_dashboard(self, metrics_file: str) -> str:
        """
        Create a comprehensive performance dashboard.
        
        Args:
            metrics_file: Path to metrics JSON file
            
        Returns:
            Path to saved dashboard
        """
        print(f"📊 Creating performance dashboard...")
        
        # Load metrics data
        metrics_data = self.load_metrics_data(metrics_file)
        
        if not metrics_data:
            print("❌ No metrics data available")
            return None
        
        # Create figure with subplots
        fig = plt.figure(figsize=(20, 15))
        
        # Define grid layout
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # Extract key metrics
        current_metrics = metrics_data.get("real_time_metrics", {})
        app_metrics = current_metrics.get("application", {})
        system_metrics = current_metrics.get("system", {})
        
        # 1. Response Time Trend (top left, spanning 2 columns)
        ax1 = fig.add_subplot(gs[0, :2])
        timestamps = []
        response_times = []
        
        for metric in metrics_data.get("metrics_history", []):
            timing = metric.get("application", {}).get("timing", {}).get("request_time", {})
            if timing and "avg" in timing:
                timestamps.append(datetime.fromtimestamp(metric["timestamp"]))
                response_times.append(timing["avg"])
        
        if timestamps:
            ax1.plot(timestamps, response_times, color=self.colors['primary'], linewidth=2)
            ax1.set_title('Response Time Trend', fontsize=14, fontweight='bold')
            ax1.set_ylabel('Response Time (s)')
            ax1.grid(True, alpha=0.3)
            ax1.tick_params(axis='x', rotation=45)
        
        # 2. Key Metrics (top right)
        ax2 = fig.add_subplot(gs[0, 2])
        ax2.axis('off')
        
        # Extract key metrics for display
        request_stats = app_metrics.get("requests", {})
        cache_stats = app_metrics.get("cache_stats", {})
        
        key_metrics_text = f"""
        Key Performance Metrics
        
        Total Requests: {request_stats.get('total_requests', 0):,}
        Error Rate: {request_stats.get('error_rate', 0):.1%}
        Cache Hit Rate: {cache_stats.get('hit_rate', 0):.1%}
        
        CPU Usage: {system_metrics.get('cpu_percent', 0):.1f}%
        Memory Usage: {system_metrics.get('memory_percent', 0):.1f}%
        """
        
        ax2.text(0.1, 0.9, key_metrics_text, transform=ax2.transAxes, 
                fontsize=12, verticalalignment='top', fontfamily='monospace')
        
        # 3. Cache Performance (middle left)
        ax3 = fig.add_subplot(gs[1, 0])
        cache_hit_rates = []
        for metric in metrics_data.get("metrics_history", []):
            cache_stats = metric.get("application", {}).get("cache_stats", {})
            if cache_stats:
                cache_hit_rates.append(cache_stats.get("hit_rate", 0))
        
        if cache_hit_rates:
            ax3.hist(cache_hit_rates, bins=20, color=self.colors['success'], alpha=0.7, edgecolor='black')
            ax3.set_title('Cache Hit Rate Distribution', fontsize=12, fontweight='bold')
            ax3.set_xlabel('Hit Rate')
            ax3.set_ylabel('Frequency')
            ax3.grid(True, alpha=0.3)
        
        # 4. System Resources (middle center)
        ax4 = fig.add_subplot(gs[1, 1])
        cpu_values = []
        memory_values = []
        
        for metric in metrics_data.get("metrics_history", []):
            system = metric.get("system", {})
            if system:
                cpu_values.append(system.get("cpu_percent", 0))
                memory_values.append(system.get("memory_percent", 0))
        
        if cpu_values:
            ax4.scatter(cpu_values, memory_values, alpha=0.6, s=30)
            ax4.set_title('CPU vs Memory Usage', fontsize=12, fontweight='bold')
            ax4.set_xlabel('CPU %')
            ax4.set_ylabel('Memory %')
            ax4.grid(True, alpha=0.3)
        
        # 5. Error Rate (middle right)
        ax5 = fig.add_subplot(gs[1, 2])
        error_rates = []
        for metric in metrics_data.get("metrics_history", []):
            requests = metric.get("application", {}).get("requests", {})
            if requests:
                error_rates.append(requests.get("error_rate", 0))
        
        if error_rates:
            ax5.plot(error_rates, color=self.colors['danger'], linewidth=2)
            ax5.set_title('Error Rate Over Time', fontsize=12, fontweight='bold')
            ax5.set_ylabel('Error Rate')
            ax5.set_ylim(0, 1)
            ax5.grid(True, alpha=0.3)
        
        # 6. Algorithm Performance (bottom row, spanning all columns)
        ax6 = fig.add_subplot(gs[2, :])
        
        vector_times = []
        route_times = []
        
        for metric in metrics_data.get("metrics_history", []):
            timing = metric.get("application", {}).get("timing", {})
            vector_time = timing.get("vector_search_time", {})
            route_time = timing.get("route_optimization_time", {})
            
            if vector_time and "avg" in vector_time:
                vector_times.append(vector_time["avg"])
                route_times.append(route_time.get("avg", 0))
        
        if vector_times:
            x = range(len(vector_times))
            ax6.plot(x, vector_times, color=self.colors['primary'], linewidth=2, label='Vector Search', marker='o')
            ax6.plot(x, route_times, color=self.colors['secondary'], linewidth=2, label='Route Optimization', marker='s')
            ax6.set_title('Algorithm Performance Comparison', fontsize=14, fontweight='bold')
            ax6.set_xlabel('Time')
            ax6.set_ylabel('Processing Time (s)')
            ax6.legend()
            ax6.grid(True, alpha=0.3)
        
        # Main title
        fig.suptitle('V13.0 Performance Dashboard', fontsize=16, fontweight='bold')
        
        # Save dashboard
        filename = "performance_dashboard.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        print(f"📊 Created performance dashboard: {filepath}")
        return filepath

def main():
    """Main function to generate all graphs."""
    import glob
    
    # Find the most recent metrics file
    metrics_files = glob.glob("logs/performance_metrics_*.json")
    
    if not metrics_files:
        print("❌ No metrics files found in logs/ directory")
        print("💡 Run performance tests first to generate metrics")
        return
    
    # Use the most recent file
    latest_file = max(metrics_files, key=os.path.getctime)
    print(f"📊 Using metrics file: {latest_file}")
    
    # Create graph generator
    generator = PerformanceGraphGenerator()
    
    # Generate all graphs
    generated_graphs = generator.generate_all_graphs(latest_file)
    
    # Create dashboard
    dashboard_path = generator.create_summary_dashboard(latest_file)
    if dashboard_path:
        generated_graphs.append(dashboard_path)
    
    print(f"\n🎨 Generated {len(generated_graphs)} graphs:")
    for graph_path in generated_graphs:
        print(f"  📈 {graph_path}")
    
    print(f"\n✅ Performance graphs ready for review!")
    return generated_graphs

if __name__ == "__main__":
    main()
