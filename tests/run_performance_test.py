#!/usr/bin/env python3
"""
V13.0 Performance Test Runner
Integrated load testing and performance analysis framework.
"""

import os
import sys
import time
import json
import subprocess
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from performance_analyzer import PerformanceAnalyzer

class PerformanceTestRunner:
    """
    Integrated performance testing and analysis system.
    """
    
    def __init__(self):
        self.analyzer = PerformanceAnalyzer()
        self.test_scenarios = {
            "smoke": {
                "users": 5,
                "spawn_rate": 1,
                "duration": "2m",
                "description": "Smoke test - basic functionality check"
            },
            "light_load": {
                "users": 20,
                "spawn_rate": 5,
                "duration": "3m",
                "description": "Light load - normal usage patterns"
            },
            "medium_load": {
                "users": 50,
                "spawn_rate": 10,
                "duration": "5m",
                "description": "Medium load - peak usage simulation"
            },
            "heavy_load": {
                "users": 100,
                "spawn_rate": 20,
                "duration": "5m",
                "description": "Heavy load - stress testing"
            },
            "stress_test": {
                "users": 200,
                "spawn_rate": 30,
                "duration": "3m",
                "description": "Stress test - maximum capacity"
            }
        }
        
        self.test_cities = [
            "Paris", "Tokyo", "New York", "London", "Rome",
            "Barcelona", "Dubai", "Bangkok", "Istanbul", "Delhi"
        ]
        
        self.traveler_profiles = ["solo", "couple", "family"]
        self.interest_sets = [
            ["culture", "heritage"],
            ["food", "shopping"],
            ["nature", "outdoors"],
            ["art", "museums"],
            ["adventure", "activities"]
        ]
    
    def check_api_health(self) -> bool:
        """
        Check if API server is running and healthy.
        
        Returns:
            True if API is healthy
        """
        try:
            import requests
            response = requests.get("http://localhost:8000/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ API health check failed: {e}")
            return False
    
    def run_locust_test(self, scenario: str, output_dir: str = "reports") -> str:
        """
        Run Locust load test for specified scenario.
        
        Args:
            scenario: Test scenario name
            output_dir: Output directory for results
            
        Returns:
            Path to generated CSV file
        """
        if scenario not in self.test_scenarios:
            raise ValueError(f"Unknown scenario: {scenario}")
        
        config = self.test_scenarios[scenario]
        
        print(f"🚀 Starting {scenario}: {config['description']}")
        print(f"📊 Configuration: {config['users']} users, {config['spawn_rate']}/sec spawn, {config['duration']} duration")
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Build Locust command
        csv_file = f"{output_dir}/locust_{scenario}_stats_history.csv"
        html_file = f"{output_dir}/locust_{scenario}_report.html"
        
        cmd = [
            "python", "-m", "locust",
            "-f", "tests/locustfile.py",
            "--host", "http://localhost:8000",
            "--users", str(config["users"]),
            "--spawn-rate", str(config["spawn_rate"]),
            "--run-time", config["duration"],
            "--headless",
            "--csv", f"locust_{scenario}",
            "--html", html_file
        ]
        
        print(f"🔧 Running command: {' '.join(cmd)}")
        
        # Run Locust test
        start_time = time.time()
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=".")
        end_time = time.time()
        
        duration = end_time - start_time
        
        print(f"⏱️ Test completed in {duration:.1f} seconds")
        print(f"📊 Exit code: {result.returncode}")
        
        if result.returncode == 0:
            print(f"✅ {scenario} completed successfully")
            return csv_file
        else:
            print(f"❌ {scenario} failed with exit code {result.returncode}")
            print(f"📝 Error output: {result.stderr}")
            return None
    
    def run_llm_quality_test(self) -> Dict[str, Any]:
        """
        Test LLM formatting quality with various scenarios.
        
        Returns:
            LLM quality metrics
        """
        print("🧠 Running LLM quality tests...")
        
        quality_metrics = {
            "test_cases": 0,
            "passed_cases": 0,
            "avg_formatting_score": 0,
            "structure_validity": 0,
            "content_quality": 0
        }
        
        # Test different scenarios
        test_cases = [
            {"destination": "Paris", "days": 2, "interests": ["culture", "heritage"], "traveler_type": "solo"},
            {"destination": "Tokyo", "days": 3, "interests": ["food", "shopping"], "traveler_type": "couple"},
            {"destination": "New York", "days": 1, "interests": ["art", "museums"], "traveler_type": "family"},
            {"destination": "Barcelona", "days": 5, "interests": ["nature", "outdoors"], "traveler_type": "backpacker"},
        ]
        
        try:
            import requests
            
            for i, test_case in enumerate(test_cases):
                print(f"  🧪 Test case {i+1}: {test_case['destination']} ({test_case['days']}d)")
                
                start_time = time.time()
                response = requests.post(
                    "http://localhost:8000/api/v13/generate-itinerary",
                    json=test_case,
                    timeout=30
                )
                end_time = time.time()
                
                quality_metrics["test_cases"] += 1
                
                if response.status_code == 200:
                    try:
                        result = response.json()
                        
                        # Basic structure validation
                        if self._validate_itinerary_structure(result, test_case):
                            quality_metrics["passed_cases"] += 1
                            print(f"    ✅ Passed - {end_time - start_time:.2f}s")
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
                quality_metrics["content_quality"] = min(100, quality_metrics["avg_formatting_score"])
        
        except Exception as e:
            print(f"❌ LLM quality test failed: {e}")
        
        return quality_metrics
    
    def _validate_itinerary_structure(self, result: Dict[str, Any], test_case: Dict[str, Any]) -> bool:
        """
        Validate basic itinerary structure.
        
        Args:
            result: API response
            test_case: Expected test case
            
        Returns:
            True if structure is valid
        """
        if not isinstance(result, dict):
            return False
        
        # Check required fields
        required_fields = ["destination", "days", "version"]
        if not all(field in result for field in required_fields):
            return False
        
        # Check days structure
        days = result.get("days", [])
        if not isinstance(days, list) or len(days) != test_case["days"]:
            return False
        
        # Check each day
        for day in days:
            if not isinstance(day, dict) or "activities" not in day:
                return False
            
            activities = day.get("activities", [])
            if not isinstance(activities, list):
                return False
        
        return True
    
    def run_cache_performance_test(self) -> Dict[str, Any]:
        """
        Test cache performance with repeated requests.
        
        Returns:
            Cache performance metrics
        """
        print("💾 Running cache performance tests...")
        
        cache_metrics = {
            "cold_requests": 0,
            "warm_requests": 0,
            "cache_hits": 0,
            "avg_cold_time": 0,
            "avg_warm_time": 0,
            "cache_hit_rate": 0
        }
        
        try:
            import requests
            
            test_case = {
                "destination": "Paris",
                "days": 2,
                "interests": ["culture", "heritage"],
                "traveler_type": "solo"
            }
            
            # Cold cache test
            print("  🧊 Testing cold cache...")
            cold_times = []
            for i in range(5):
                start_time = time.time()
                response = requests.post(
                    "http://localhost:8000/api/v13/generate-itinerary",
                    json=test_case,
                    timeout=30
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    cold_times.append(end_time - start_time)
                    cache_metrics["cold_requests"] += 1
            
            # Warm cache test
            print("  🔥 Testing warm cache...")
            warm_times = []
            for i in range(10):
                start_time = time.time()
                response = requests.post(
                    "http://localhost:8000/api/v13/generate-itinerary",
                    json=test_case,
                    timeout=30
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    warm_times.append(end_time - start_time)
                    cache_metrics["warm_requests"] += 1
            
            if cold_times:
                cache_metrics["avg_cold_time"] = sum(cold_times) / len(cold_times)
            
            if warm_times:
                cache_metrics["avg_warm_time"] = sum(warm_times) / len(warm_times)
                # Estimate cache hits (faster responses indicate cache hits)
                avg_warm = sum(warm_times) / len(warm_times)
                hits = sum(1 for t in warm_times if t < avg_warm * 0.8)  # 20% faster indicates cache hit
                cache_metrics["cache_hits"] = hits
                cache_metrics["cache_hit_rate"] = (hits / len(warm_times)) * 100
            
        except Exception as e:
            print(f"❌ Cache performance test failed: {e}")
        
        return cache_metrics
    
    def run_complete_performance_suite(self, scenarios: list = None) -> Dict[str, Any]:
        """
        Run complete performance test suite.
        
        Args:
            scenarios: List of scenarios to run (default: all)
            
        Returns:
            Complete performance results
        """
        if scenarios is None:
            scenarios = ["smoke", "light_load", "medium_load"]
        
        print("🎯 Starting V13.0 Performance Test Suite")
        print("=" * 60)
        
        # Check API health first
        if not self.check_api_health():
            print("❌ API server is not running. Please start the server first.")
            print("💡 Run: python -m uvicorn api.app_v13:app --host 0.0.0.0 --port 8000")
            return {"error": "API server not available"}
        
        results = {
            "test_timestamp": datetime.now().isoformat(),
            "system_version": "V13.0-Stable-Semantic",
            "scenarios_tested": scenarios,
            "load_test_results": {},
            "llm_quality": {},
            "cache_performance": {},
            "overall_assessment": {}
        }
        
        # Run load tests
        for scenario in scenarios:
            print(f"\n{'='*20}")
            print(f"🚀 Running {scenario.upper()} test")
            print(f"{'='*20}")
            
            csv_file = self.run_locust_test(scenario)
            if csv_file and os.path.exists(csv_file):
                # Analyze results immediately
                analysis = self.analyzer.analyze_performance(csv_file)
                if "performance_analysis" in analysis:
                    results["load_test_results"][scenario] = analysis["performance_analysis"]
                    print(f"📊 {scenario} Results:")
                    print(f"   Success Rate: {analysis['performance_analysis']['success_rate']['value']:.1f}%")
                    print(f"   Avg Latency: {analysis['performance_analysis']['latency']['avg']:.3f}s")
                    print(f"   P95 Latency: {analysis['performance_analysis']['p95_latency']['value']:.3f}s")
                    print(f"   Throughput: {analysis['performance_analysis']['throughput']['value']:.1f} RPS")
        
        # Run LLM quality tests
        print(f"\n{'='*20}")
        print("🧠 Running LLM Quality Tests")
        print(f"{'='*20}")
        
        llm_quality = self.run_llm_quality_test()
        results["llm_quality"] = llm_quality
        
        print(f"📊 LLM Quality Results:")
        print(f"   Test Cases: {llm_quality['test_cases']}")
        print(f"   Passed Cases: {llm_quality['passed_cases']}")
        print(f"   Quality Score: {llm_quality['avg_formatting_score']:.1f}%")
        
        # Run cache performance tests
        print(f"\n{'='*20}")
        print("💾 Running Cache Performance Tests")
        print(f"{'='*20}")
        
        cache_performance = self.run_cache_performance_test()
        results["cache_performance"] = cache_performance
        
        print(f"📊 Cache Performance Results:")
        print(f"   Cache Hit Rate: {cache_performance['cache_hit_rate']:.1f}%")
        print(f"   Cold vs Warm: {cache_performance['avg_cold_time']:.3f}s vs {cache_performance['avg_warm_time']:.3f}s")
        
        # Generate overall assessment
        print(f"\n{'='*20}")
        print("🎯 Generating Overall Assessment")
        print(f"{'='*20}")
        
        # Calculate overall score
        load_scores = []
        for scenario, analysis in results["load_test_results"].items():
            if "production_ready" in analysis:
                load_scores.append(analysis["production_ready"]["readiness_score"])
        
        overall_score = sum(load_scores) / len(load_scores) if load_scores else 0
        
        results["overall_assessment"] = {
            "production_ready": overall_score >= 80,
            "overall_score": overall_score,
            "load_test_average": sum(load_scores) / len(load_scores) if load_scores else 0,
            "llm_quality_score": llm_quality.get("avg_formatting_score", 0),
            "cache_performance_score": min(100, cache_performance.get("cache_hit_rate", 0))
        }
        
        print(f"🏆 Overall Assessment:")
        print(f"   Production Ready: {'YES' if results['overall_assessment']['production_ready'] else 'NO'}")
        print(f"   Overall Score: {overall_score:.1f}%")
        
        # Save complete results
        self.save_complete_results(results)
        
        # Generate graphs and reports
        self.analyzer.metrics = results
        self.analyzer.generate_performance_graphs()
        self.analyzer.generate_markdown_report()
        
        print(f"\n🎉 Performance Test Suite Complete!")
        print(f"📋 Results saved to reports/")
        print(f"📊 Graphs saved to reports/graphs/")
        
        return results
    
    def save_complete_results(self, results: Dict[str, Any]) -> None:
        """
        Save complete performance test results.
        
        Args:
            results: Complete test results
        """
        os.makedirs("reports", exist_ok=True)
        
        with open("reports/complete_performance_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)
        
        print("💾 Complete results saved to reports/complete_performance_results.json")

def main():
    """
    Main entry point for performance testing.
    """
    parser = argparse.ArgumentParser(description="V13.0 Performance Test Suite")
    parser.add_argument("--scenarios", nargs="+", choices=["smoke", "light_load", "medium_load", "heavy_load", "stress_test"],
                       help="Test scenarios to run (default: smoke light_load medium_load)")
    parser.add_argument("--all", action="store_true", help="Run all test scenarios")
    parser.add_argument("--quick", action="store_true", help="Quick test (smoke + light_load only)")
    
    args = parser.parse_args()
    
    runner = PerformanceTestRunner()
    
    if args.all:
        scenarios = ["smoke", "light_load", "medium_load", "heavy_load", "stress_test"]
    elif args.quick:
        scenarios = ["smoke", "light_load"]
    elif args.scenarios:
        scenarios = args.scenarios
    else:
        scenarios = ["smoke", "light_load", "medium_load"]
    
    # Run the performance test suite
    results = runner.run_complete_performance_suite(scenarios)
    
    if "error" not in results:
        print("\n🎯 Performance Testing Summary:")
        print(f"   System Status: {'PRODUCTION READY' if results['overall_assessment']['production_ready'] else 'NEEDS OPTIMIZATION'}")
        print(f"   Overall Score: {results['overall_assessment']['overall_score']:.1f}%")
        print(f"   Load Test Average: {results['overall_assessment']['load_test_average']:.1f}%")
        print(f"   LLM Quality: {results['overall_assessment']['llm_quality_score']:.1f}%")
        print(f"   Cache Performance: {results['overall_assessment']['cache_performance_score']:.1f}%")
    else:
        print(f"❌ Performance testing failed: {results['error']}")

if __name__ == "__main__":
    main()
