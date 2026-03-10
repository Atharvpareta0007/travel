#!/usr/bin/env python3
"""
V14.0 Performance Test Runner
Production-scalable testing framework for V14 architecture.
"""

import os
import sys
import time
import json
import subprocess
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from performance_analyzer_v14 import V14PerformanceAnalyzer

class V14PerformanceTestRunner:
    """
    V14.0 specialized performance testing system.
    """
    
    def __init__(self):
        self.analyzer = V14PerformanceAnalyzer()
        self.v14_test_scenarios = {
            "v14_smoke": {
                "users": 10,
                "spawn_rate": 2,
                "duration": "2m",
                "description": "V14 smoke test - basic functionality check"
            },
            "v14_light_load": {
                "users": 30,
                "spawn_rate": 5,
                "duration": "3m",
                "description": "V14 light load - normal usage patterns"
            },
            "v14_medium_load": {
                "users": 50,
                "spawn_rate": 10,
                "duration": "5m",
                "description": "V14 medium load - target 50+ RPS validation"
            },
            "v14_heavy_load": {
                "users": 100,
                "spawn_rate": 20,
                "duration": "5m",
                "description": "V14 heavy load - stress testing"
            },
            "v14_cache_test": {
                "users": 20,
                "spawn_rate": 5,
                "duration": "3m",
                "description": "V14 cache performance testing"
            },
            "v14_production_test": {
                "users": 75,
                "spawn_rate": 15,
                "duration": "5m",
                "description": "V14 production simulation - mixed load"
            }
        }
        
        self.v14_targets = {
            "avg_latency": 2.0,      # seconds
            "p95_latency": 3.0,      # seconds
            "success_rate": 95.0,    # percent
            "cache_hit_rate": 70.0,  # percent
            "load_capacity": 50.0    # requests per second
        }
    
    def check_v14_api_health(self) -> bool:
        """
        Check if V14 API server is running and healthy.
        
        Returns:
            True if API is healthy
        """
        try:
            import requests
            response = requests.get("http://localhost:8001/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ V14 API health check failed: {e}")
            return False
    
    def run_v14_locust_test(self, scenario: str, output_dir: str = "reports") -> str:
        """
        Run V14 Locust load test for specified scenario.
        
        Args:
            scenario: Test scenario name
            output_dir: Output directory for results
            
        Returns:
            Path to generated CSV file
        """
        if scenario not in self.v14_test_scenarios:
            raise ValueError(f"Unknown V14 scenario: {scenario}")
        
        config = self.v14_test_scenarios[scenario]
        
        print(f"🚀 Starting V14 {scenario}: {config['description']}")
        print(f"📊 Configuration: {config['users']} users, {config['spawn_rate']}/sec spawn, {config['duration']} duration")
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Build V14 Locust command
        csv_file = f"{output_dir}/locust_v14_{scenario}_stats_history.csv"
        html_file = f"{output_dir}/locust_v14_{scenario}_report.html"
        
        cmd = [
            "python", "-m", "locust",
            "-f", "tests/locustfile_v14.py",
            "--host", "http://localhost:8001",
            "--users", str(config["users"]),
            "--spawn-rate", str(config["spawn_rate"]),
            "--run-time", config["duration"],
            "--headless",
            "--csv", f"locust_v14_{scenario}",
            "--html", html_file
        ]
        
        print(f"🔧 Running V14 command: {' '.join(cmd)}")
        
        # Run V14 Locust test
        start_time = time.time()
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=".")
        end_time = time.time()
        
        duration = end_time - start_time
        
        print(f"⏱️ V14 {scenario} completed in {duration:.1f} seconds")
        print(f"📊 Exit code: {result.returncode}")
        
        if result.returncode == 0:
            print(f"✅ V14 {scenario} completed successfully")
            return csv_file
        else:
            print(f"❌ V14 {scenario} failed with exit code {result.returncode}")
            print(f"📝 Error output: {result.stderr}")
            return None
    
    def run_v14_quality_test(self) -> Dict[str, Any]:
        """
        Test V14 LLM formatting quality with various scenarios.
        
        Returns:
            V14 quality metrics
        """
        print("🧠 Running V14 quality tests...")
        
        quality_metrics = {
            "test_cases": 0,
            "passed_cases": 0,
            "avg_formatting_score": 0,
            "structure_validity": 0,
            "cache_performance": 0,
            "async_performance": 0
        }
        
        # Test V14 scenarios
        test_cases = [
            {"destination": "Paris", "days": 2, "interests": ["culture", "heritage"], "traveler_type": "solo"},
            {"destination": "Tokyo", "days": 3, "interests": ["food", "shopping"], "traveler_type": "couple"},
            {"destination": "New York", "days": 1, "interests": ["art", "museums"], "traveler_type": "family"},
            {"destination": "Barcelona", "days": 5, "interests": ["nature", "outdoors"], "traveler_type": "backpacker"},
        ]
        
        try:
            import requests
            
            cache_tests = []
            async_tests = []
            
            for i, test_case in enumerate(test_cases):
                print(f"  🧪 V14 Test case {i+1}: {test_case['destination']} ({test_case['days']}d)")
                
                start_time = time.time()
                response = requests.post(
                    "http://localhost:8001/generate-itinerary",
                    json=test_case,
                    timeout=30
                )
                end_time = time.time()
                
                quality_metrics["test_cases"] += 1
                
                if response.status_code == 200:
                    try:
                        result = response.json()
                        
                        # Basic structure validation
                        if self._validate_v14_structure(result, test_case):
                            quality_metrics["passed_cases"] += 1
                            
                            # Check cache performance
                            cache_hit = result.get("cache_hit", False)
                            cache_tests.append(1 if cache_hit else 0)
                            
                            # Check async performance
                            processing_time = result.get("processing_time", 0)
                            async_tests.append(processing_time)
                            
                            print(f"    ✅ Passed - {end_time - start_time:.2f}s (Cache: {'HIT' if cache_hit else 'MISS'}, Async: {processing_time:.3f}s)")
                        else:
                            print(f"    ❌ Failed - Invalid structure")
                    except json.JSONDecodeError:
                        print(f"    ❌ Failed - Invalid JSON")
                else:
                    print(f"    ❌ Failed - HTTP {response.status_code}")
            
            # Calculate quality scores
            if quality_metrics["test_cases"] > 0:
                quality_metrics["avg_formatting_score"] = (quality_metrics["passed_cases"] / quality_metrics["test_cases"]) * 100
                quality_metrics["structure_validity"] = quality_metrics["passed_cases"]
                quality_metrics["cache_performance"] = (sum(cache_tests) / len(cache_tests)) * 100 if cache_tests else 0
                quality_metrics["async_performance"] = sum(async_tests) / len(async_tests) if async_tests else 0
        
        except Exception as e:
            print(f"❌ V14 quality test failed: {e}")
        
        return quality_metrics
    
    def _validate_v14_structure(self, result: Dict[str, Any], test_case: Dict[str, Any]) -> bool:
        """
        Validate V14 response structure.
        
        Args:
            result: API response
            test_case: Expected test case
            
        Returns:
            True if structure is valid
        """
        if not isinstance(result, dict):
            return False
        
        # Check V14 required fields
        required_fields = ["destination", "days", "traveler_type", "interests", "itinerary_id", 
                          "generated_at", "processing_time", "cache_hit", "days_data"]
        
        if not all(field in result for field in required_fields):
            return False
        
        # Check days structure
        days_data = result.get("days_data", [])
        if not isinstance(days_data, list) or len(days_data) != test_case["days"]:
            return False
        
        # Check each day
        for day in days_data:
            if not isinstance(day, dict) or "activities" not in day:
                return False
            
            activities = day.get("activities", [])
            if not isinstance(activities, list):
                return False
        
        return True
    
    def run_v14_cache_performance_test(self) -> Dict[str, Any]:
        """
        Test V14 Redis cache performance with repeated requests.
        
        Returns:
            V14 cache performance metrics
        """
        print("💾 Running V14 cache performance tests...")
        
        cache_metrics = {
            "cold_requests": 0,
            "warm_requests": 0,
            "cache_hits": 0,
            "avg_cold_time": 0,
            "avg_warm_time": 0,
            "cache_hit_rate": 0,
            "redis_connected": False
        }
        
        try:
            import requests
            
            test_case = {
                "destination": "Paris",
                "days": 2,
                "interests": ["culture", "heritage"],
                "traveler_type": "solo"
            }
            
            # Check Redis connection
            health_response = requests.get("http://localhost:8001/health", timeout=5)
            if health_response.status_code == 200:
                health_data = health_response.json()
                cache_metrics["redis_connected"] = health_data.get("components", {}).get("redis") == "connected"
            
            # Cold cache test
            print("  🧊 Testing V14 cold cache...")
            cold_times = []
            for i in range(5):
                start_time = time.time()
                response = requests.post(
                    "http://localhost:8001/generate-itinerary",
                    json=test_case,
                    timeout=30
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    result = response.json()
                    cold_times.append(end_time - start_time)
                    cache_metrics["cold_requests"] += 1
                    
                    # Check if it was a cache hit (should be false for cold cache)
                    if result.get("cache_hit", False):
                        print(f"    ⚠️ Unexpected cache hit on cold request {i+1}")
            
            # Warm cache test
            print("  🔥 Testing V14 warm cache...")
            warm_times = []
            cache_hits = 0
            
            for i in range(10):
                start_time = time.time()
                response = requests.post(
                    "http://localhost:8001/generate-itinerary",
                    json=test_case,
                    timeout=30
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    result = response.json()
                    warm_times.append(end_time - start_time)
                    cache_metrics["warm_requests"] += 1
                    
                    # Check cache hit
                    if result.get("cache_hit", False):
                        cache_hits += 1
                        print(f"    🎯 Cache HIT {cache_hits}: {end_time - start_time:.3f}s")
                    else:
                        print(f"    💾 Cache MISS: {end_time - start_time:.3f}s")
            
            # Calculate metrics
            if cold_times:
                cache_metrics["avg_cold_time"] = sum(cold_times) / len(cold_times)
            
            if warm_times:
                cache_metrics["avg_warm_time"] = sum(warm_times) / len(warm_times)
                cache_metrics["cache_hits"] = cache_hits
                cache_metrics["cache_hit_rate"] = (cache_hits / len(warm_times)) * 100
        
        except Exception as e:
            print(f"❌ V14 cache performance test failed: {e}")
        
        return cache_metrics
    
    def run_complete_v14_performance_suite(self, scenarios: list = None) -> Dict[str, Any]:
        """
        Run complete V14 performance test suite.
        
        Args:
            scenarios: List of scenarios to run (default: key scenarios)
            
        Returns:
            Complete V14 performance results
        """
        if scenarios is None:
            scenarios = ["v14_smoke", "v14_light_load", "v14_medium_load"]
        
        print("🎯 Starting V14.0 Performance Test Suite")
        print("=" * 60)
        
        # Check V14 API health first
        if not self.check_v14_api_health():
            print("❌ V14 API server is not running. Please start the server first.")
            print("💡 Run: python -m uvicorn api.app_v14:app --host 0.0.0.0 --port 8001")
            return {"error": "V14 API server not available"}
        
        results = {
            "test_timestamp": datetime.now().isoformat(),
            "system_version": "V14.0-Production-Scalable",
            "scenarios_tested": scenarios,
            "load_test_results": {},
            "quality_metrics": {},
            "cache_metrics": {},
            "overall_assessment": {},
            "v14_vs_v13_comparison": {}
        }
        
        # Run V14 load tests
        for scenario in scenarios:
            print(f"\n{'='*20}")
            print(f"🚀 Running V14 {scenario.upper()} test")
            print(f"{'='*20}")
            
            csv_file = self.run_v14_locust_test(scenario)
            if csv_file and os.path.exists(csv_file):
                # Analyze results immediately
                analysis = self.analyzer.analyze_v14_performance(csv_file)
                if "production_readiness" in analysis:
                    results["load_test_results"][scenario] = analysis["production_readiness"]
                    print(f"📊 V14 {scenario} Results:")
                    print(f"   Success Rate: {analysis['production_readiness']['target_analysis']['success_rate']['value']:.1f}%")
                    print(f"   Avg Latency: {analysis['production_readiness']['target_analysis']['avg_latency']['value']:.3f}s")
                    print(f"   P95 Latency: {analysis['production_readiness']['target_analysis']['p95_latency']['value']:.3f}s")
                    print(f"   Throughput: {analysis['production_readiness']['target_analysis']['throughput']['value']:.1f} RPS")
                    print(f"   Cache Hit Rate: {analysis['production_readiness']['target_analysis']['cache_hit_rate']['value']:.1f}%")
        
        # Run V14 quality tests
        print(f"\n{'='*20}")
        print("🧠 Running V14 Quality Tests")
        print(f"{'='*20}")
        
        quality_metrics = self.run_v14_quality_test()
        results["quality_metrics"] = quality_metrics
        
        print(f"📊 V14 Quality Results:")
        print(f"   Test Cases: {quality_metrics['test_cases']}")
        print(f"   Passed Cases: {quality_metrics['passed_cases']}")
        print(f"   Quality Score: {quality_metrics['avg_formatting_score']:.1f}%")
        print(f"   Cache Performance: {quality_metrics['cache_performance']:.1f}%")
        print(f"   Avg Processing Time: {quality_metrics['async_performance']:.3f}s")
        
        # Run V14 cache performance tests
        print(f"\n{'='*20}")
        print("💾 Running V14 Cache Performance Tests")
        print(f"{'='*20}")
        
        cache_metrics = self.run_v14_cache_performance_test()
        results["cache_metrics"] = cache_metrics
        
        print(f"📊 V14 Cache Results:")
        print(f"   Redis Connected: {'✅' if cache_metrics['redis_connected'] else '❌'}")
        print(f"   Cache Hit Rate: {cache_metrics['cache_hit_rate']:.1f}%")
        print(f"   Cold vs Warm: {cache_metrics['avg_cold_time']:.3f}s vs {cache_metrics['avg_warm_time']:.3f}s")
        
        # Generate overall assessment
        print(f"\n{'='*20}")
        print("🎯 Generating V14 Overall Assessment")
        print(f"{'='*20}")
        
        # Calculate overall score
        load_scores = []
        for scenario, analysis in results["load_test_results"].items():
            if "overall_score" in analysis:
                load_scores.append(analysis["overall_score"])
        
        overall_score = sum(load_scores) / len(load_scores) if load_scores else 0
        
        # V14 vs V13 comparison
        v13_metrics = {
            "avg_latency": 8.24,
            "p95_latency": 14.0,
            "throughput": 1.02,
            "success_rate": 100.0
        }
        
        v14_current = results["load_test_results"].get("v14_medium_load", {}).get("target_analysis", {})
        v14_metrics = {
            "avg_latency": v14_current.get("avg_latency", {}).get("value", 0),
            "p95_latency": v14_current.get("p95_latency", {}).get("value", 0),
            "throughput": v14_current.get("throughput", {}).get("value", 0),
            "success_rate": v14_current.get("success_rate", {}).get("value", 0)
        }
        
        improvements = {}
        for key in v13_metrics:
            if v13_metrics[key] > 0 and v14_metrics.get(key, 0) > 0:
                if key == "throughput":
                    improvements[key] = ((v14_metrics[key] - v13_metrics[key]) / v13_metrics[key]) * 100
                else:
                    improvements[key] = ((v13_metrics[key] - v14_metrics[key]) / v13_metrics[key]) * 100
        
        results["overall_assessment"] = {
            "production_ready": overall_score >= 80,
            "overall_score": overall_score,
            "load_test_average": sum(load_scores) / len(load_scores) if load_scores else 0,
            "quality_score": quality_metrics.get("avg_formatting_score", 0),
            "cache_score": cache_metrics.get("cache_hit_rate", 0),
            "v14_targets_met": sum(1 for target in self.v14_targets.values() if target <= v14_metrics.get(target, 0)),
            "total_targets": len(self.v14_targets)
        }
        
        results["v14_vs_v13_comparison"] = {
            "v13_metrics": v13_metrics,
            "v14_metrics": v14_metrics,
            "improvements": improvements,
            "overall_improvement": sum(improvements.values()) / len(improvements) if improvements else 0
        }
        
        print(f"🏆 V14 Overall Assessment:")
        print(f"   Production Ready: {'YES' if results['overall_assessment']['production_ready'] else 'NO'}")
        print(f"   Overall Score: {overall_score:.1f}%")
        print(f"   Targets Met: {results['overall_assessment']['v14_targets_met']}/{results['overall_assessment']['total_targets']}")
        print(f"   V14 vs V13 Improvement: {results['v14_vs_v13_comparison']['overall_improvement']:.1f}%")
        
        # Save complete results
        self.save_v14_complete_results(results)
        
        # Generate graphs and reports
        self.analyzer.metrics = results
        self.analyzer.generate_v14_performance_graphs()
        self.analyzer.generate_v14_markdown_report()
        
        print(f"\n🎉 V14 Performance Test Suite Complete!")
        print(f"📋 Results saved to reports/")
        print(f"📊 Graphs saved to reports/v14_graphs/")
        
        return results
    
    def save_v14_complete_results(self, results: Dict[str, Any]) -> None:
        """
        Save complete V14 performance test results.
        
        Args:
            results: Complete test results
        """
        os.makedirs("reports", exist_ok=True)
        
        with open("reports/v14_complete_performance_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)
        
        print("💾 V14 complete results saved to reports/v14_complete_performance_results.json")

def main():
    """
    Main entry point for V14 performance testing.
    """
    parser = argparse.ArgumentParser(description="V14.0 Performance Test Suite")
    parser.add_argument("--scenarios", nargs="+", 
                       choices=["v14_smoke", "v14_light_load", "v14_medium_load", "v14_heavy_load", "v14_cache_test", "v14_production_test"],
                       help="V14 test scenarios to run (default: v14_smoke v14_light_load v14_medium_load)")
    parser.add_argument("--all", action="store_true", help="Run all V14 test scenarios")
    parser.add_argument("--quick", action="store_true", help="Quick V14 test (smoke + light_load only)")
    parser.add_argument("--production", action="store_true", help="Production V14 test (medium_load + cache_test)")
    
    args = parser.parse_args()
    
    runner = V14PerformanceTestRunner()
    
    if args.all:
        scenarios = ["v14_smoke", "v14_light_load", "v14_medium_load", "v14_heavy_load", "v14_cache_test", "v14_production_test"]
    elif args.production:
        scenarios = ["v14_medium_load", "v14_cache_test", "v14_production_test"]
    elif args.quick:
        scenarios = ["v14_smoke", "v14_light_load"]
    elif args.scenarios:
        scenarios = args.scenarios
    else:
        scenarios = ["v14_smoke", "v14_light_load", "v14_medium_load"]
    
    # Run the V14 performance test suite
    results = runner.run_complete_v14_performance_suite(scenarios)
    
    if "error" not in results:
        print("\n🎯 V14 Performance Testing Summary:")
        print(f"   System Status: {'PRODUCTION READY' if results['overall_assessment']['production_ready'] else 'NEEDS OPTIMIZATION'}")
        print(f"   Overall Score: {results['overall_assessment']['overall_score']:.1f}%")
        print(f"   Targets Met: {results['overall_assessment']['v14_targets_met']}/{results['overall_assessment']['total_targets']}")
        print(f"   Quality Score: {results['overall_assessment']['quality_score']:.1f}%")
        print(f"   Cache Score: {results['overall_assessment']['cache_score']:.1f}%")
        print(f"   V14 vs V13 Improvement: {results['v14_vs_v13_comparison']['overall_improvement']:.1f}%")
    else:
        print(f"❌ V14 performance testing failed: {results['error']}")

if __name__ == "__main__":
    main()
