"""
V13.0 Load Testing Framework
Simulates concurrent itinerary requests.
"""

import asyncio
import sys
import os
import time
import json
import statistics
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor
import threading

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main import generate_v4_itinerary, V4GenerateRequest

class LoadTestRunner:
    """
    Load testing framework for concurrent requests.
    """
    
    def __init__(self):
        self.results = []
        self.lock = threading.Lock()
        
        # Test scenarios
        self.test_scenarios = [
            {"city": "Paris", "days": 2, "interests": ["culture"], "traveler_type": "solo"},
            {"city": "Tokyo", "days": 3, "interests": ["food"], "traveler_type": "couple"},
            {"city": "New York", "days": 1, "interests": ["art"], "traveler_type": "family"},
            {"city": "London", "days": 4, "interests": ["heritage"], "traveler_type": "backpacker"},
            {"city": "Barcelona", "days": 2, "interests": ["nature"], "traveler_type": "luxury"}
        ]
    
    async def run_single_request(self, scenario: Dict[str, Any], request_id: int) -> Dict[str, Any]:
        """
        Run a single itinerary request.
        
        Args:
            scenario: Test scenario
            request_id: Request identifier
            
        Returns:
            Request result
        """
        start_time = time.time()
        
        try:
            # Create request
            request = V4GenerateRequest(
                destination=scenario["city"],
                days=scenario["days"],
                interests=scenario["interests"],
                traveler_type=scenario["traveler_type"]
            )
            
            # Generate itinerary
            result = await generate_v4_itinerary(request)
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Validate result
            success = isinstance(result, dict) and "days" in result
            latency_ok = duration < 2.0  # 2 second SLA
            
            request_result = {
                "request_id": request_id,
                "scenario": scenario,
                "success": success,
                "latency": duration,
                "latency_ok": latency_ok,
                "timestamp": start_time,
                "result_size": len(json.dumps(result)) if result else 0
            }
            
            with self.lock:
                self.results.append(request_result)
            
            return request_result
            
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            
            request_result = {
                "request_id": request_id,
                "scenario": scenario,
                "success": False,
                "latency": duration,
                "latency_ok": False,
                "timestamp": start_time,
                "error": str(e),
                "result_size": 0
            }
            
            with self.lock:
                self.results.append(request_result)
            
            return request_result
    
    async def run_concurrent_requests(self, num_requests: int, max_concurrency: int = 10) -> Dict[str, Any]:
        """
        Run concurrent requests with controlled concurrency.
        
        Args:
            num_requests: Total number of requests to run
            max_concurrency: Maximum concurrent requests
            
        Returns:
            Load test results
        """
        print(f"🚀 Starting load test: {num_requests} requests, max concurrency: {max_concurrency}")
        
        start_time = time.time()
        
        # Create semaphore to control concurrency
        semaphore = asyncio.Semaphore(max_concurrency)
        
        async def bounded_request(scenario: Dict[str, Any], request_id: int) -> Dict[str, Any]:
            async with semaphore:
                return await self.run_single_request(scenario, request_id)
        
        # Generate scenarios (cycle through test scenarios)
        scenarios = []
        for i in range(num_requests):
            scenario = self.test_scenarios[i % len(self.test_scenarios)].copy()
            scenario["request_id"] = i
            scenarios.append(scenario)
        
        # Run all requests
        tasks = []
        for i, scenario in enumerate(scenarios):
            task = bounded_request(scenario, i)
            tasks.append(task)
        
        # Wait for all requests to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # Calculate statistics
        successful_requests = [r for r in self.results if r.get("success", False)]
        failed_requests = [r for r in self.results if not r.get("success", False)]
        
        latencies = [r["latency"] for r in successful_requests]
        
        if latencies:
            avg_latency = statistics.mean(latencies)
            median_latency = statistics.median(latencies)
            min_latency = min(latencies)
            max_latency = max(latencies)
            p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
            p99_latency = sorted(latencies)[int(len(latencies) * 0.99)]
        else:
            avg_latency = median_latency = min_latency = max_latency = p95_latency = p99_latency = 0
        
        success_rate = len(successful_requests) / num_requests
        latency_rate = len([r for r in successful_requests if r["latency_ok"]]) / num_requests
        throughput = num_requests / total_time
        
        load_test_results = {
            "test_config": {
                "total_requests": num_requests,
                "max_concurrency": max_concurrency,
                "test_scenarios": len(self.test_scenarios)
            },
            "timing": {
                "total_time": total_time,
                "start_time": start_time,
                "end_time": start_time + total_time
            },
            "results": {
                "successful_requests": len(successful_requests),
                "failed_requests": len(failed_requests),
                "success_rate": success_rate,
                "throughput_rps": throughput
            },
            "latency": {
                "avg_latency": avg_latency,
                "median_latency": median_latency,
                "min_latency": min_latency,
                "max_latency": max_latency,
                "p95_latency": p95_latency,
                "p99_latency": p99_latency
            },
            "performance": {
                "requests_under_2s": len([r for r in successful_requests if r["latency"] < 2.0]),
                "latency_success_rate": latency_rate,
                "avg_result_size_kb": statistics.mean([r["result_size"] / 1024 for r in successful_requests]) if successful_requests else 0
            },
            "errors": [r["error"] for r in failed_requests if "error" in r],
            "detailed_results": self.results
        }
        
        return load_test_results
    
    def print_load_test_results(self, results: Dict[str, Any]) -> None:
        """
        Print load test results in a readable format.
        
        Args:
            results: Load test results
        """
        print(f"\n📊 Load Test Results:")
        print(f"=" * 50)
        
        config = results["test_config"]
        print(f"Configuration:")
        print(f"  Total requests: {config['total_requests']}")
        print(f"  Max concurrency: {config['max_concurrency']}")
        print(f"  Test scenarios: {config['test_scenarios']}")
        
        timing = results["timing"]
        print(f"\nTiming:")
        print(f"  Total time: {timing['total_time']:.2f}s")
        print(f"  Throughput: {results['results']['throughput_rps']:.2f} requests/second")
        
        results_summary = results["results"]
        print(f"\nResults:")
        print(f"  Successful: {results_summary['successful_requests']} ({results_summary['success_rate']:.1%})")
        print(f"  Failed: {results_summary['failed_requests']}")
        
        latency = results["latency"]
        print(f"\nLatency (seconds):")
        print(f"  Average: {latency['avg_latency']:.3f}")
        print(f"  Median: {latency['median_latency']:.3f}")
        print(f"  Min: {latency['min_latency']:.3f}")
        print(f"  Max: {latency['max_latency']:.3f}")
        print(f"  95th percentile: {latency['p95_latency']:.3f}")
        print(f"  99th percentile: {latency['p99_latency']:.3f}")
        
        performance = results["performance"]
        print(f"\nPerformance:")
        print(f"  Requests under 2s: {performance['requests_under_2s']} ({performance['latency_success_rate']:.1%})")
        print(f"  Avg result size: {performance['avg_result_size_kb']:.2f} KB")
        
        if results["errors"]:
            print(f"\nErrors (sample):")
            for error in results["errors"][:5]:
                print(f"  - {error}")
        
        # Success criteria
        success_criteria = {
            "success_rate": results_summary['success_rate'] >= 0.95,  # 95% success rate
            "avg_latency": latency['avg_latency'] < 2.0,  # Average under 2s
            "p95_latency": latency['p95_latency'] < 2.0,  # 95th percentile under 2s
            "throughput": results_summary['throughput_rps'] > 1.0  # At least 1 RPS
        }
        
        print(f"\n🎯 Success Criteria:")
        for criterion, passed in success_criteria.items():
            status = "✅" if passed else "❌"
            print(f"  {criterion}: {status}")
        
        all_passed = all(success_criteria.values())
        
        if all_passed:
            print(f"\n🎉 Load test PASSED! System meets performance requirements.")
        else:
            print(f"\n⚠️ Load test FAILED! System needs optimization.")
    
    def save_load_test_results(self, results: Dict[str, Any]) -> None:
        """
        Save load test results to file.
        
        Args:
            results: Load test results
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = f"load_test_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Load test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save load test results: {e}")

async def main():
    """Main load test runner."""
    runner = LoadTestRunner()
    
    # Test configurations
    test_configs = [
        {"requests": 50, "concurrency": 5},
        {"requests": 100, "concurrency": 10},
        {"requests": 200, "concurrency": 20}
    ]
    
    all_results = []
    
    for config in test_configs:
        print(f"\n{'='*60}")
        print(f"Running load test: {config['requests']} requests, {config['concurrency']} concurrency")
        print(f"{'='*60}")
        
        # Reset results for each test
        runner.results = []
        
        # Run load test
        results = await runner.run_concurrent_requests(config['requests'], config['concurrency'])
        
        # Print results
        runner.print_load_test_results(results)
        
        # Save results
        runner.save_load_test_results(results)
        
        all_results.append(results)
        
        # Small delay between tests
        await asyncio.sleep(2)
    
    # Overall summary
    print(f"\n🏆 Load Test Summary:")
    for i, (config, results) in enumerate(zip(test_configs, all_results)):
        success_rate = results["results"]["success_rate"]
        avg_latency = results["latency"]["avg_latency"]
        
        print(f"  Test {i+1}: {config['requests']} requests - {success_rate:.1%} success, {avg_latency:.3f}s avg latency")
    
    return all_results

if __name__ == "__main__":
    asyncio.run(main())
