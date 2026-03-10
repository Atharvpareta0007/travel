#!/usr/bin/env python3

import asyncio
import sys
import os
import time
import requests
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class SimpleLoadTester:
    """Simple load tester for API validation."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = []
        self.lock = threading.Lock()
    
    def single_request(self, request_id: int) -> Dict[str, Any]:
        """Execute a single API request."""
        start_time = time.time()
        
        try:
            payload = {
                "destination": "Paris",
                "days": 2,
                "interests": ["culture", "heritage"],
                "traveler_type": "solo"
            }
            
            response = requests.post(
                f"{self.base_url}/api/v13/generate-itinerary",
                json=payload,
                timeout=30
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            result = {
                "request_id": request_id,
                "success": response.status_code == 200,
                "status_code": response.status_code,
                "duration": duration,
                "timestamp": start_time
            }
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    result["destination"] = data.get("destination", "N/A")
                    result["days"] = len(data.get("days", []))
                    result["version"] = data.get("version", "N/A")
                except:
                    result["parse_error"] = True
            else:
                result["error"] = response.text
            
            with self.lock:
                self.results.append(result)
            
            return result
            
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            
            result = {
                "request_id": request_id,
                "success": False,
                "duration": duration,
                "error": str(e),
                "timestamp": start_time
            }
            
            with self.lock:
                self.results.append(result)
            
            return result
    
    def run_load_test(self, num_requests: int = 50, max_workers: int = 10) -> Dict[str, Any]:
        """Run load test with specified parameters."""
        print(f"🚀 Starting load test: {num_requests} requests, {max_workers} workers")
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all requests
            futures = [
                executor.submit(self.single_request, i) 
                for i in range(num_requests)
            ]
            
            # Wait for all to complete
            completed = 0
            for future in as_completed(futures):
                completed += 1
                if completed % 10 == 0:
                    print(f"  Completed: {completed}/{num_requests}")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Calculate statistics
        successful_requests = [r for r in self.results if r.get("success", False)]
        failed_requests = [r for r in self.results if not r.get("success", False)]
        
        if successful_requests:
            durations = [r["duration"] for r in successful_requests]
            avg_duration = sum(durations) / len(durations)
            min_duration = min(durations)
            max_duration = max(durations)
            
            # Calculate percentiles
            sorted_durations = sorted(durations)
            p50 = sorted_durations[len(sorted_durations) // 2]
            p95 = sorted_durations[int(len(sorted_durations) * 0.95)]
            p99 = sorted_durations[int(len(sorted_durations) * 0.99)]
        else:
            avg_duration = min_duration = max_duration = p50 = p95 = p99 = 0
        
        stats = {
            "total_requests": num_requests,
            "successful_requests": len(successful_requests),
            "failed_requests": len(failed_requests),
            "success_rate": len(successful_requests) / num_requests,
            "total_time": total_time,
            "requests_per_second": num_requests / total_time,
            "avg_duration": avg_duration,
            "min_duration": min_duration,
            "max_duration": max_duration,
            "p50_duration": p50,
            "p95_duration": p95,
            "p99_duration": p99,
            "results": self.results
        }
        
        return stats
    
    def print_results(self, stats: Dict[str, Any]):
        """Print load test results."""
        print(f"\n📊 Load Test Results")
        print("=" * 50)
        print(f"Total Requests: {stats['total_requests']}")
        print(f"Successful: {stats['successful_requests']} ({stats['success_rate']:.1%})")
        print(f"Failed: {stats['failed_requests']}")
        print(f"Total Time: {stats['total_time']:.2f}s")
        print(f"Requests/Second: {stats['requests_per_second']:.1f}")
        print()
        print(f"📈 Latency Statistics:")
        print(f"  Average: {stats['avg_duration']:.3f}s")
        print(f"  Min: {stats['min_duration']:.3f}s")
        print(f"  Max: {stats['max_duration']:.3f}s")
        print(f"  P50: {stats['p50_duration']:.3f}s")
        print(f"  P95: {stats['p95_duration']:.3f}s")
        print(f"  P99: {stats['p99_duration']:.3f}s")
        
        # Success criteria
        success_criteria = {
            "success_rate": stats['success_rate'] >= 0.95,
            "avg_duration": stats['avg_duration'] < 2.0,
            "p95_duration": stats['p95_duration'] < 3.0
        }
        
        print(f"\n🎯 Success Criteria:")
        for criterion, passed in success_criteria.items():
            status = "✅" if passed else "❌"
            print(f"  {criterion}: {status}")
        
        all_passed = all(success_criteria.values())
        
        if all_passed:
            print(f"\n🎉 Load test PASSED! System is production ready.")
        else:
            print(f"\n⚠️ Load test FAILED! System needs optimization.")

def main():
    """Main function."""
    tester = SimpleLoadTester()
    
    # Test different load levels
    test_configs = [
        {"requests": 10, "workers": 2, "name": "Light Load"},
        {"requests": 50, "workers": 5, "name": "Medium Load"},
        {"requests": 100, "workers": 10, "name": "Heavy Load"}
    ]
    
    for config in test_configs:
        print(f"\n{'='*60}")
        print(f"🧪 {config['name']}: {config['requests']} requests")
        print(f"{'='*60}")
        
        stats = tester.run_load_test(config['requests'], config['workers'])
        tester.print_results(stats)
        
        # Small delay between tests
        time.sleep(2)

if __name__ == "__main__":
    main()
