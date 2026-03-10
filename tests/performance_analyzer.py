#!/usr/bin/env python3
"""
V13.0 Performance Analysis Framework
Comprehensive performance metrics collection and analysis for load testing.
"""

import json
import time
import os
import statistics
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

class PerformanceAnalyzer:
    """
    Comprehensive performance analysis system for V13.0 travel itinerary engine.
    """
    
    def __init__(self):
        self.metrics = {
            "system_version": "V13.0-Stable-Semantic",
            "test_timestamp": datetime.now().isoformat(),
            "load_test_results": {},
            "latency_analysis": {},
            "throughput_analysis": {},
            "error_analysis": {},
            "cache_performance": {},
            "llm_quality": {},
            "production_readiness": {}
        }
        self.target_metrics = {
            "avg_latency": 2.0,  # seconds
            "p95_latency": 3.0,  # seconds
            "success_rate": 95.0,  # percent
            "cache_hit_rate": 70.0,  # percent
            "load_capacity": 50.0  # requests per second
        }
    
    def parse_locust_csv(self, csv_file: str) -> Dict[str, Any]:
        """
        Parse Locust CSV results and extract key metrics.
        
        Args:
            csv_file: Path to Locust CSV output
            
        Returns:
            Parsed metrics dictionary
        """
        if not os.path.exists(csv_file):
            return {"error": f"CSV file not found: {csv_file}"}
        
        try:
            df = pd.read_csv(csv_file)
            
            # Filter for main endpoint only
            main_endpoint = df[df['name'] == '/api/v13/generate-itinerary']
            
            if main_endpoint.empty:
                return {"error": "No main endpoint data found"}
            
            # Calculate metrics
            total_requests = len(main_endpoint)
            successful_requests = len(main_endpoint[main_endpoint['status_code'] == 200])
            failed_requests = total_requests - successful_requests
            
            response_times = main_endpoint['response_time'].dropna()
            
            metrics = {
                "total_requests": total_requests,
                "successful_requests": successful_requests,
                "failed_requests": failed_requests,
                "success_rate": (successful_requests / total_requests * 100) if total_requests > 0 else 0,
                "avg_latency": response_times.mean() / 1000 if len(response_times) > 0 else 0,  # Convert ms to seconds
                "p50_latency": response_times.median() / 1000 if len(response_times) > 0 else 0,
                "p95_latency": response_times.quantile(0.95) / 1000 if len(response_times) > 0 else 0,
                "p99_latency": response_times.quantile(0.99) / 1000 if len(response_times) > 0 else 0,
                "max_latency": response_times.max() / 1000 if len(response_times) > 0 else 0,
                "min_latency": response_times.min() / 1000 if len(response_times) > 0 else 0,
                "requests_per_second": total_requests / (main_endpoint['timestamp'].iloc[-1] - main_endpoint['timestamp'].iloc[0]) * 1000 if len(main_endpoint) > 1 else 0,
            }
            
            return metrics
            
        except Exception as e:
            return {"error": f"Failed to parse CSV: {str(e)}"}
    
    def analyze_performance(self, locust_csv: str) -> Dict[str, Any]:
        """
        Analyze performance against targets and provide readiness assessment.
        
        Args:
            locust_csv: Path to Locust CSV results
            
        Returns:
            Performance analysis results
        """
        # Parse metrics
        parsed_metrics = self.parse_locust_csv(locust_csv)
        if "error" in parsed_metrics:
            return parsed_metrics
        
        # Store raw results
        self.metrics["load_test_results"] = parsed_metrics
        
        # Analyze against targets
        analysis = {}
        
        # Latency analysis
        analysis["latency"] = {
            "avg": parsed_metrics["avg_latency"],
            "target": self.target_metrics["avg_latency"],
            "status": "PASS" if parsed_metrics["avg_latency"] <= self.target_metrics["avg_latency"] else "FAIL",
            "delta": parsed_metrics["avg_latency"] - self.target_metrics["avg_latency"]
        }
        
        analysis["p95_latency"] = {
            "value": parsed_metrics["p95_latency"],
            "target": self.target_metrics["p95_latency"],
            "status": "PASS" if parsed_metrics["p95_latency"] <= self.target_metrics["p95_latency"] else "FAIL",
            "delta": parsed_metrics["p95_latency"] - self.target_metrics["p95_latency"]
        }
        
        # Success rate analysis
        analysis["success_rate"] = {
            "value": parsed_metrics["success_rate"],
            "target": self.target_metrics["success_rate"],
            "status": "PASS" if parsed_metrics["success_rate"] >= self.target_metrics["success_rate"] else "FAIL",
            "delta": parsed_metrics["success_rate"] - self.target_metrics["success_rate"]
        }
        
        # Throughput analysis
        analysis["throughput"] = {
            "value": parsed_metrics["requests_per_second"],
            "target": self.target_metrics["load_capacity"],
            "status": "PASS" if parsed_metrics["requests_per_second"] >= self.target_metrics["load_capacity"] else "FAIL",
            "delta": parsed_metrics["requests_per_second"] - self.target_metrics["load_capacity"]
        }
        
        # Overall production readiness
        passed_checks = sum(1 for check in analysis.values() if check["status"] == "PASS")
        total_checks = len(analysis)
        
        analysis["production_ready"] = {
            "status": "YES" if passed_checks >= (total_checks * 0.8) else "NO",  # 80% of checks must pass
            "passed_checks": passed_checks,
            "total_checks": total_checks,
            "readiness_score": (passed_checks / total_checks) * 100
        }
        
        self.metrics["performance_analysis"] = analysis
        return self.metrics
    
    def generate_performance_graphs(self, output_dir: str = "reports/graphs") -> None:
        """
        Generate performance visualization graphs.
        
        Args:
            output_dir: Directory to save graphs
        """
        os.makedirs(output_dir, exist_ok=True)
        
        if "load_test_results" not in self.metrics or "error" in self.metrics["load_test_results"]:
            print("❌ No valid metrics to graph")
            return
        
        data = self.metrics["load_test_results"]
        
        # Set up plotting style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
        # 1. Response time distribution
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
        
        # Response time histogram
        if 'response_time' in data:
            ax1.hist(data['response_time'] / 1000, bins=30, alpha=0.7, color='skyblue', edgecolor='black')
            ax1.set_title('Response Time Distribution', fontsize=14, fontweight='bold')
            ax1.set_xlabel('Response Time (seconds)', fontsize=12)
            ax1.set_ylabel('Frequency', fontsize=12)
            ax1.grid(True, alpha=0.3)
        
        # Latency percentiles
        if 'response_time' in data:
            response_times = data['response_time'].dropna() / 1000
            percentiles = [50, 75, 90, 95, 99]
            latency_values = [response_times.quantile(p/100) for p in percentiles]
            
            bars = ax2.bar(range(len(percentiles)), latency_values, color='lightcoral', alpha=0.8)
            ax2.set_title('Latency Percentiles', fontsize=14, fontweight='bold')
            ax2.set_xlabel('Percentile', fontsize=12)
            ax2.set_ylabel('Response Time (seconds)', fontsize=12)
            ax2.set_xticks(range(len(percentiles)), [f'P{p}' for p in percentiles])
            ax2.grid(True, alpha=0.3)
            
            # Add target lines
            ax2.axhline(y=self.target_metrics["p95_latency"], color='red', linestyle='--', 
                        label=f'P95 Target ({self.target_metrics["p95_latency"]}s)', alpha=0.7)
            ax2.legend()
        
        # 3. Requests per second over time
        if 'timestamp' in data:
            time_data = pd.to_datetime(data['timestamp'])
            rps_data = data.groupby(data['timestamp']).size().reset_index(name='rps')
            
            ax3.plot(time_data, rps_data['rps'], color='green', linewidth=2, marker='o', markersize=4)
            ax3.set_title('Requests Per Second Over Time', fontsize=14, fontweight='bold')
            ax3.set_xlabel('Time', fontsize=12)
            ax3.set_ylabel('Requests/sec', fontsize=12)
            ax3.grid(True, alpha=0.3)
            
            # Add target line
            ax3.axhline(y=self.target_metrics["load_capacity"], color='red', linestyle='--', 
                        label=f'Target ({self.target_metrics["load_capacity"]} RPS)', alpha=0.7)
            ax3.legend()
        
        # 4. Success rate gauge
        if 'status_code' in data.columns:
            success_rate = data['status_code'].value_counts().get(200, 0) / len(data) * 100
            colors = ['lightgreen' if success_rate >= self.target_metrics["success_rate"] else 'lightcoral']
            ax4.pie([success_rate, 100-success_rate], labels=['Success', 'Failure'], 
                     colors=colors, autopct='%1.1f%%', startangle=90)
            ax4.set_title(f'Success Rate: {success_rate:.1f}%', fontsize=14, fontweight='bold')
        else:
            ax4.text(0.5, 0.5, 'No Status Data', ha='center', va='center', fontsize=12)
            ax4.set_title('Success Rate: N/A', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(f'{output_dir}/performance_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"📊 Performance graphs saved to {output_dir}/performance_analysis.png")
    
    def save_results(self, output_file: str = "reports/performance_results.json") -> None:
        """
        Save performance results to JSON file.
        
        Args:
            output_file: Output file path
        """
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(self.metrics, f, indent=2, default=str)
        
        print(f"💾 Performance results saved to {output_file}")
    
    def generate_markdown_report(self, output_file: str = "reports/V13_performance_report.md") -> None:
        """
        Generate comprehensive markdown performance report.
        
        Args:
            output_file: Output markdown file path
        """
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        if "performance_analysis" not in self.metrics:
            print("❌ No performance analysis to report")
            return
        
        analysis = self.metrics["performance_analysis"]
        
        report = f"""# V13.0-Stable-Semantic Performance Report

**Generated:** {self.metrics['test_timestamp']}  
**System Version:** {self.metrics['system_version']}

---

## 🎯 Executive Summary

The V13.0-Stable-Semantic travel itinerary engine has been tested under load conditions to evaluate production readiness.

**Production Ready:** {analysis['production_ready']['status']}  
**Readiness Score:** {analysis['production_ready']['readiness_score']:.1f}%  
**Checks Passed:** {analysis['production_ready']['passed_checks']}/{analysis['production_ready']['total_checks']}

---

## 📊 Performance Metrics

| Metric | Value | Target | Status | Delta |
|---------|--------|--------|---------|--------|
| **Average Latency** | {analysis['latency']['avg']:.3f}s | {analysis['latency']['target']:.1f}s | {'✅ PASS' if analysis['latency']['status'] == 'PASS' else '❌ FAIL'} | {analysis['latency']['delta']:+.3f}s |
| **P95 Latency** | {analysis['p95_latency']['value']:.3f}s | {analysis['p95_latency']['target']:.1f}s | {'✅ PASS' if analysis['p95_latency']['status'] == 'PASS' else '❌ FAIL'} | {analysis['p95_latency']['delta']:+.3f}s |
| **Success Rate** | {analysis['success_rate']['value']:.1f}% | {analysis['success_rate']['target']:.1f}% | {'✅ PASS' if analysis['success_rate']['status'] == 'PASS' else '❌ FAIL'} | {analysis['success_rate']['delta']:+.1f}% |
| **Throughput** | {analysis['throughput']['value']:.1f} RPS | {analysis['throughput']['target']:.1f} RPS | {'✅ PASS' if analysis['throughput']['status'] == 'PASS' else '❌ FAIL'} | {analysis['throughput']['delta']:+.1f} RPS |

---

## 🏗️ System Architecture

```
OSM → City Index → Vector Index → Semantic Retrieval → Ranking Engine 
     ↓
Route Optimizer → Experience Injection → LLM Formatter → Validation
     ↓
Persistent Vector Cache + City Index Cache
```

**Key Components:**
- Semantic vector retrieval with similarity search
- Multi-signal POI ranking (vector + Wikipedia + popularity + distance)
- Intelligent route optimization
- Experience injection with availability filtering
- LLM-powered itinerary formatting
- Comprehensive validation pipeline
- Performance monitoring and caching

---

## 📈 Load Test Results

**Test Configuration:**
- Total Requests: {self.metrics['load_test_results']['total_requests']}
- Test Duration: Load testing period
- Concurrent Users: Simulated user load

**Response Time Analysis:**
- Average: {self.metrics['load_test_results']['avg_latency']:.3f}s
- P50: {self.metrics['load_test_results'].get('p50_latency', 0):.3f}s
- P95: {self.metrics['load_test_results']['p95_latency']:.3f}s
- P99: {self.metrics['load_test_results'].get('p99_latency', 0):.3f}s
- Min: {self.metrics['load_test_results'].get('min_latency', 0):.3f}s
- Max: {self.metrics['load_test_results'].get('max_latency', 0):.3f}s

**Throughput Analysis:**
- Requests/sec: {self.metrics['load_test_results']['requests_per_second']:.2f}
- Success Rate: {self.metrics['load_test_results']['success_rate']:.1f}%
- Failed Requests: {self.metrics['load_test_results']['failed_requests']}

---

## 🎯 Production Readiness Assessment

### Overall Status: {analysis['production_ready']['status']}

The system meets production requirements if it achieves:
- ✅ Average response time < {self.target_metrics['avg_latency']}s
- ✅ P95 response time < {self.target_metrics['p95_latency']}s  
- ✅ Success rate > {self.target_metrics['success_rate']}%
- ✅ Load capacity > {self.target_metrics['load_capacity']} RPS

### Detailed Assessment:

**✅ PASSED CRITERIA:**
{chr(10).join([f"• {key.replace('_', ' ').title()}" for key, val in analysis.items() if val['status'] == 'PASS' and key not in ['production_ready']])}

**❌ FAILED CRITERIA:**
{chr(10).join([f"• {key.replace('_', ' ').title()}" for key, val in analysis.items() if val['status'] == 'FAIL' and key not in ['production_ready']])}

---

## 🔧 Recommendations

{self._generate_recommendations(analysis)}

---

## 📊 Methodology

**Load Testing Tool:** Locust  
**Test Duration:** Variable (typically 2-10 minutes)  
**Endpoint Tested:** POST /api/v13/generate-itinerary  
**Test Cities:** Paris, Tokyo, New York, London, Rome, Barcelona, Dubai, Bangkok, Istanbul, Delhi  
**Traveler Profiles:** Solo, Couple, Family  
**Interest Sets:** Culture/Heritage, Food/Shopping, Nature/Outdoors, Art/Museums

**Metrics Collection:**
- Response time percentiles (P50, P95, P99)
- Success/failure rates
- Requests per second
- Error type analysis
- Performance under concurrent load

---

*Report generated by V13.0 Performance Analysis Framework*  
*Timestamp: {datetime.now().isoformat()}*
"""
        
        with open(output_file, 'w') as f:
            f.write(report)
        
        print(f"📋 Performance report saved to {output_file}")
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> str:
        """
        Generate optimization recommendations based on performance analysis.
        
        Args:
            analysis: Performance analysis results
            
        Returns:
            Formatted recommendations
        """
        recommendations = []
        
        # Latency recommendations
        if analysis['latency']['status'] == 'FAIL':
            if analysis['latency']['delta'] > 1.0:
                recommendations.append("🔧 **Critical**: Average latency exceeds target by >1s. Consider optimizing vector search and LLM formatting.")
            else:
                recommendations.append("⚡ **Optimize**: Latency slightly above target. Review POI ranking algorithm efficiency.")
        
        if analysis['p95_latency']['status'] == 'FAIL':
            recommendations.append("🎯 **P95 Latency**: Tail latency too high. Implement response time monitoring and caching.")
        
        # Success rate recommendations
        if analysis['success_rate']['status'] == 'FAIL':
            if analysis['success_rate']['value'] < 90:
                recommendations.append("🚨 **Critical**: Success rate below 90%. Review error handling and validation.")
            else:
                recommendations.append("🛠️ **Reliability**: Improve error handling for edge cases.")
        
        # Throughput recommendations
        if analysis['throughput']['status'] == 'FAIL':
            recommendations.append("📈 **Scalability**: Throughput below target. Consider horizontal scaling or async optimization.")
        
        if not recommendations:
            recommendations.append("✅ **Excellent**: All performance targets met. System is production ready.")
        
        return "\n\n".join(recommendations)

if __name__ == "__main__":
    # Example usage
    analyzer = PerformanceAnalyzer()
    
    # Parse example Locust CSV (you would replace this with actual file)
    csv_file = "reports/load_test_stats_history.csv"  # Replace with actual file
    
    if os.path.exists(csv_file):
        results = analyzer.analyze_performance(csv_file)
        analyzer.save_results()
        analyzer.generate_performance_graphs()
        analyzer.generate_markdown_report()
        print("🎉 Performance analysis complete!")
    else:
        print(f"❌ CSV file not found: {csv_file}")
        print("Please run load test first to generate performance data.")
