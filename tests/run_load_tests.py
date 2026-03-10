"""
V13.0 Load Test Execution Script
Automated load test runner with result collection.
"""

import os
import sys
import time
import json
import subprocess
import threading
from typing import Dict, List, Any
from datetime import datetime

class LoadTestRunner:
    """
    Automated load test execution and result collection.
    """
    
    def __init__(self, target_host: str = "http://localhost:8000"):
        self.target_host = target_host
        self.results = {}
        self.test_scenarios = {
            "light_load": {
                "users": 10,
                "spawn_rate": 2,
                "run_time": "5m",
                "description": "Light load test - 10 users, 5 minutes"
            },
            "medium_load": {
                "users": 50,
                "spawn_rate": 5,
                "run_time": "10m",
                "description": "Medium load test - 50 users, 10 minutes"
            },
            "heavy_load": {
                "users": 100,
                "spawn_rate": 10,
                "run_time": "15m",
                "description": "Heavy load test - 100 users, 15 minutes"
            },
            "stress_test": {
                "users": 200,
                "spawn_rate": 20,
                "run_time": "5m",
                "description": "Stress test - 200 users, 5 minutes"
            }
        }
    
    def check_locust_installation(self) -> bool:
        """
        Check if Locust is installed.
        
        Returns:
            True if Locust is available
        """
        try:
            result = subprocess.run([sys.executable, "-c", "import locust"], 
                                  capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False
    
    def install_locust(self) -> bool:
        """
        Install Locust if not available.
        
        Returns:
            True if installation successful
        """
        print("📦 Installing Locust...")
        try:
            result = subprocess.run([sys.executable, "-m", "pip", "install", "locust"], 
                                  capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False
    
    def run_single_load_test(self, scenario_name: str, scenario_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run a single load test scenario.
        
        Args:
            scenario_name: Name of the scenario
            scenario_config: Scenario configuration
            
        Returns:
            Test results
        """
        print(f"🚀 Running {scenario_name}: {scenario_config['description']}")
        
        # Prepare Locust command
        cmd = [
            sys.executable, "-m", "locust",
            "-f", "tests/locustfile.py",
            "--host", self.target_host,
            "--users", str(scenario_config["users"]),
            "--spawn-rate", str(scenario_config["spawn_rate"]),
            "--run-time", scenario_config["run_time"],
            "--headless",  # Run without web UI
            "--csv", f"logs/load_test_{scenario_name}",
            "--html", f"reports/load_test_{scenario_name}.html"
        ]
        
        # Create logs and reports directories
        os.makedirs("logs", exist_ok=True)
        os.makedirs("reports", exist_ok=True)
        
        start_time = time.time()
        
        try:
            # Run Locust
            print(f"📊 Command: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)  # 30 min timeout
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Parse results from CSV files
            results = self._parse_locust_results(scenario_name, scenario_config)
            
            test_result = {
                "scenario": scenario_name,
                "config": scenario_config,
                "start_time": start_time,
                "end_time": end_time,
                "duration": duration,
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "metrics": results
            }
            
            if test_result["success"]:
                print(f"✅ {scenario_name} completed in {duration:.1f}s")
                print(f"📊 Results: {results.get('summary', {})}")
            else:
                print(f"❌ {scenario_name} failed")
                print(f"Error: {result.stderr}")
            
            return test_result
            
        except subprocess.TimeoutExpired:
            print(f"⏰ {scenario_name} timed out")
            return {
                "scenario": scenario_name,
                "config": scenario_config,
                "success": False,
                "error": "Timeout",
                "duration": 1800
            }
        
        except Exception as e:
            print(f"❌ {scenario_name} failed with exception: {e}")
            return {
                "scenario": scenario_name,
                "config": scenario_config,
                "success": False,
                "error": str(e),
                "duration": time.time() - start_time
            }
    
    def _parse_locust_results(self, scenario_name: str, scenario_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse Locust CSV results.
        
        Args:
            scenario_name: Name of the scenario
            scenario_config: Scenario configuration
            
        Returns:
            Parsed results
        """
        results = {
            "summary": {},
            "requests": [],
            "failures": []
        }
        
        # Parse stats CSV
        stats_file = f"logs/load_test_{scenario_name}_stats.csv"
        if os.path.exists(stats_file):
            try:
                with open(stats_file, 'r') as f:
                    lines = f.readlines()
                
                if len(lines) > 1:  # Skip header
                    # Parse summary line (last line)
                    summary_line = lines[-1].strip().split(',')
                    if len(summary_line) >= 7:
                        results["summary"] = {
                            "type": summary_line[0],
                            "name": summary_line[1],
                            "num_requests": int(summary_line[2]),
                            "num_failures": int(summary_line[3]),
                            "median_response_time": float(summary_line[4]),
                            "average_response_time": float(summary_line[5]),
                            "min_response_time": float(summary_line[6]),
                            "max_response_time": float(summary_line[7]) if len(summary_line) > 7 else 0,
                            "avg_content_size": float(summary_line[8]) if len(summary_line) > 8 else 0,
                            "requests_per_second": float(summary_line[9]) if len(summary_line) > 9 else 0
                        }
                        
                        # Calculate success rate
                        total_requests = results["summary"]["num_requests"]
                        failed_requests = results["summary"]["num_failures"]
                        success_rate = (total_requests - failed_requests) / total_requests if total_requests > 0 else 0
                        
                        results["summary"]["success_rate"] = success_rate
                        
            except Exception as e:
                print(f"⚠️ Failed to parse stats CSV: {e}")
        
        # Parse failures CSV
        failures_file = f"logs/load_test_{scenario_name}_failures.csv"
        if os.path.exists(failures_file):
            try:
                with open(failures_file, 'r') as f:
                    lines = f.readlines()
                
                for line in lines[1:]:  # Skip header
                    parts = line.strip().split(',')
                    if len(parts) >= 4:
                        results["failures"].append({
                            "method": parts[0],
                            "name": parts[1],
                            "error": parts[2],
                            "occurrences": int(parts[3])
                        })
                        
            except Exception as e:
                print(f"⚠️ Failed to parse failures CSV: {e}")
        
        return results
    
    def run_all_load_tests(self, scenarios: List[str] = None) -> Dict[str, Any]:
        """
        Run all load test scenarios.
        
        Args:
            scenarios: List of scenario names to run (None for all)
            
        Returns:
            All test results
        """
        if scenarios is None:
            scenarios = list(self.test_scenarios.keys())
        
        print("🚀 Starting Load Test Suite")
        print(f"📊 Target: {self.target_host}")
        print(f"🧪 Scenarios: {scenarios}")
        
        # Check Locust installation
        if not self.check_locust_installation():
            print("⚠️ Locust not found, installing...")
            if not self.install_locust():
                print("❌ Failed to install Locust")
                return {"success": False, "error": "Locust installation failed"}
        
        # Run each scenario
        all_results = {}
        suite_start_time = time.time()
        
        for scenario_name in scenarios:
            if scenario_name not in self.test_scenarios:
                print(f"⚠️ Unknown scenario: {scenario_name}")
                continue
            
            scenario_config = self.test_scenarios[scenario_name]
            result = self.run_single_load_test(scenario_name, scenario_config)
            all_results[scenario_name] = result
            
            # Small delay between tests
            time.sleep(5)
        
        suite_end_time = time.time()
        suite_duration = suite_end_time - suite_start_time
        
        # Calculate suite statistics
        successful_scenarios = [name for name, result in all_results.items() if result.get("success", False)]
        
        suite_results = {
            "target_host": self.target_host,
            "scenarios_run": scenarios,
            "suite_start_time": suite_start_time,
            "suite_end_time": suite_end_time,
            "suite_duration": suite_duration,
            "successful_scenarios": successful_scenarios,
            "failed_scenarios": [name for name in scenarios if name not in successful_scenarios],
            "scenario_results": all_results,
            "summary": self._calculate_suite_summary(all_results)
        }
        
        # Print suite summary
        print(f"\n📊 Load Test Suite Results:")
        print(f"  Scenarios run: {len(scenarios)}")
        print(f"  Successful: {len(successful_scenarios)}")
        print(f"  Failed: {len(scenarios) - len(successful_scenarios)}")
        print(f"  Total duration: {suite_duration:.1f}s")
        
        if suite_results["summary"]:
            summary = suite_results["summary"]
            print(f"\n📈 Performance Summary:")
            print(f"  Avg success rate: {summary['avg_success_rate']:.1%}")
            print(f"  Avg response time: {summary['avg_response_time']:.2f}s")
            print(f"  Avg requests/sec: {summary['avg_requests_per_second']:.1f}")
        
        return suite_results
    
    def _calculate_suite_summary(self, all_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate summary statistics across all scenarios.
        
        Args:
            all_results: All scenario results
            
        Returns:
            Summary statistics
        """
        summary = {
            "avg_success_rate": 0.0,
            "avg_response_time": 0.0,
            "avg_requests_per_second": 0.0,
            "total_requests": 0,
            "total_failures": 0
        }
        
        successful_results = [result for result in all_results.values() if result.get("success", False)]
        
        if not successful_results:
            return summary
        
        success_rates = []
        response_times = []
        requests_per_second = []
        
        for result in successful_results:
            metrics = result.get("metrics", {})
            summary_data = metrics.get("summary", {})
            
            if summary_data:
                success_rates.append(summary_data.get("success_rate", 0))
                response_times.append(summary_data.get("average_response_time", 0))
                requests_per_second.append(summary_data.get("requests_per_second", 0))
                
                summary["total_requests"] += summary_data.get("num_requests", 0)
                summary["total_failures"] += summary_data.get("num_failures", 0)
        
        if success_rates:
            summary["avg_success_rate"] = sum(success_rates) / len(success_rates)
            summary["avg_response_time"] = sum(response_times) / len(response_times)
            summary["avg_requests_per_second"] = sum(requests_per_second) / len(requests_per_second)
        
        return summary
    
    def save_results(self, results: Dict[str, Any]) -> None:
        """
        Save load test results to file.
        
        Args:
            results: Test suite results
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = f"load_test_suite_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Load test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save results: {e}")

def main():
    """Main execution function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run V13.0 Load Tests")
    parser.add_argument("--host", default="http://localhost:8000", help="Target host")
    parser.add_argument("--scenarios", nargs="+", help="Scenarios to run", 
                       choices=["light_load", "medium_load", "heavy_load", "stress_test"])
    parser.add_argument("--quick", action="store_true", help="Run quick test (light_load only)")
    
    args = parser.parse_args()
    
    # Create runner
    runner = LoadTestRunner(target_host=args.host)
    
    # Determine scenarios to run
    if args.quick:
        scenarios = ["light_load"]
    elif args.scenarios:
        scenarios = args.scenarios
    else:
        scenarios = ["light_load", "medium_load"]  # Default scenarios
    
    # Run tests
    results = runner.run_all_load_tests(scenarios)
    
    # Save results
    runner.save_results(results)
    
    # Success criteria
    summary = results.get("summary", {})
    success_criteria = {
        "avg_success_rate": summary.get("avg_success_rate", 0) >= 0.95,  # 95% success rate
        "avg_response_time": summary.get("avg_response_time", 999) < 2.0,  # Under 2 seconds
        "scenarios_successful": len(results.get("successful_scenarios", [])) >= len(scenarios) * 0.8  # 80% of scenarios
    }
    
    print(f"\n🎯 Load Test Success Criteria:")
    for criterion, passed in success_criteria.items():
        status = "✅" if passed else "❌"
        print(f"  {criterion}: {status}")
    
    all_passed = all(success_criteria.values())
    
    if all_passed:
        print(f"\n🎉 Load tests PASSED! System is production-ready.")
    else:
        print(f"\n⚠️ Some load tests FAILED! System needs optimization.")
    
    return results

if __name__ == "__main__":
    main()
