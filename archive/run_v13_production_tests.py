#!/usr/bin/env python3

"""
V13.0-Stable-Semantic Production Test Runner
Master script to run all production tests and generate reports.
"""

import asyncio
import sys
import os
import time
import json
from datetime import datetime
from typing import Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tests.test_llm_itinerary_generation import LLMItineraryTestSuite
from tests.test_llm_multi_city import MultiCityLLMTestSuite
from tests.test_semantic_queries import SemanticSearchQualityTest
from tests.test_cache_validation import CacheValidationTestSuite
from tests.validate_success_criteria import SuccessCriteriaValidator
from tests.generate_performance_report import PerformanceReportGenerator

class ProductionTestRunner:
    """
    Master test runner for V13.0 production validation.
    """
    
    def __init__(self):
        self.start_time = time.time()
        self.test_results = {}
        self.success_criteria = {
            "llm_itinerary": {"min_success_rate": 0.9, "max_avg_time": 2.0},
            "multi_city": {"min_success_rate": 0.85, "max_avg_time": 2.5},
            "semantic_search": {"min_relevance": 0.3, "max_search_time": 0.5},
            "cache_validation": {"min_improvement": 50, "max_final_time": 1.0},
            "load_performance": {"min_success_rate": 0.95, "max_avg_latency": 2.0},
            "system_stability": {"min_success_rate": 0.95, "max_time_variation": 0.3}
        }
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """
        Run all production tests in sequence.
        
        Returns:
            Comprehensive test results
        """
        print("🚀 V13.0-Stable-Semantic Production Test Suite")
        print("=" * 60)
        print(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Test sequence
        test_sequence = [
            ("LLM Itinerary Generation", self._run_llm_itinerary_tests),
            ("Multi-City Validation", self._run_multi_city_tests),
            ("Semantic Search Quality", self._run_semantic_search_tests),
            ("Cache Performance Validation", self._run_cache_validation_tests),
            ("Success Criteria Validation", self._run_success_criteria_validation),
            ("Performance Report Generation", self._generate_performance_report)
        ]
        
        overall_results = {
            "test_suite": "V13.0-Stable-Semantic-TestSuite",
            "start_time": datetime.now().isoformat(),
            "test_results": {},
            "overall_success": False,
            "production_ready": False,
            "recommendations": []
        }
        
        # Run each test
        for test_name, test_func in test_sequence:
            print(f"🧪 Running {test_name}...")
            print("-" * 40)
            
            try:
                start_time = time.time()
                result = await test_func()
                end_time = time.time()
                
                test_result = {
                    "success": result.get("success", True) if isinstance(result, dict) else True,
                    "duration": end_time - start_time,
                    "result": result
                }
                
                overall_results["test_results"][test_name.lower().replace(" ", "_")] = test_result
                
                status = "✅ PASSED" if test_result["success"] else "❌ FAILED"
                print(f"{status} in {test_result['duration']:.2f}s")
                
                if not test_result["success"]:
                    overall_results["recommendations"].append(f"Fix {test_name} issues")
                
            except Exception as e:
                print(f"❌ FAILED: {e}")
                overall_results["test_results"][test_name.lower().replace(" ", "_")] = {
                    "success": False,
                    "duration": 0,
                    "error": str(e)
                }
                overall_results["recommendations"].append(f"Fix {test_name} critical errors")
            
            print()
        
        # Calculate overall results
        overall_results["end_time"] = datetime.now().isoformat()
        overall_results["total_duration"] = time.time() - self.start_time
        
        # Determine overall success
        successful_tests = [r for r in overall_results["test_results"].values() if r.get("success", False)]
        overall_results["overall_success"] = len(successful_tests) >= len(test_sequence) * 0.8  # 80% pass rate
        
        # Check production readiness
        overall_results["production_ready"] = self._assess_production_readiness(overall_results)
        
        # Save results
        self._save_test_results(overall_results)
        
        # Print final summary
        self._print_final_summary(overall_results)
        
        return overall_results
    
    async def _run_llm_itinerary_tests(self) -> Dict[str, Any]:
        """Run LLM itinerary generation tests."""
        test_suite = LLMItineraryTestSuite()
        return await test_suite.run_comprehensive_test()
    
    async def _run_multi_city_tests(self) -> Dict[str, Any]:
        """Run multi-city validation tests."""
        test_suite = MultiCityLLMTestSuite()
        return await test_suite.run_multi_city_tests()
    
    async def _run_semantic_search_tests(self) -> Dict[str, Any]:
        """Run semantic search quality tests."""
        test_suite = SemanticSearchQualityTest()
        return await test_suite.run_comprehensive_tests()
    
    async def _run_cache_validation_tests(self) -> Dict[str, Any]:
        """Run cache validation tests."""
        test_suite = CacheValidationTestSuite()
        return await test_suite.run_comprehensive_cache_test()
    
    async def _run_success_criteria_validation(self) -> Dict[str, Any]:
        """Run success criteria validation."""
        validator = SuccessCriteriaValidator()
        return await validator.run_all_validations()
    
    async def _generate_performance_report(self) -> Dict[str, Any]:
        """Generate performance report."""
        generator = PerformanceReportGenerator()
        report_file = generator.generate_comprehensive_report()
        
        return {
            "success": report_file is not None,
            "report_file": report_file,
            "generated_at": datetime.now().isoformat()
        }
    
    def _assess_production_readiness(self, results: Dict[str, Any]) -> bool:
        """
        Assess if system is production ready.
        
        Args:
            results: Test results
            
        Returns:
            True if production ready
        """
        # Check overall success rate
        test_results = results.get("test_results", {})
        successful_tests = [r for r in test_results.values() if r.get("success", False)]
        
        if len(successful_tests) < len(test_results) * 0.8:
            return False
        
        # Check specific criteria
        success_criteria_results = test_results.get("success_criteria_validation", {}).get("result", {})
        overall_results = success_criteria_results.get("overall_results", {})
        
        return overall_results.get("production_ready", False)
    
    def _save_test_results(self, results: Dict[str, Any]) -> None:
        """
        Save test results to file.
        
        Args:
            results: Test results
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = f"v13_production_test_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save test results: {e}")
    
    def _print_final_summary(self, results: Dict[str, Any]) -> None:
        """
        Print final test summary.
        
        Args:
            results: Test results
        """
        print("=" * 60)
        print("🎯 PRODUCTION TEST SUITE SUMMARY")
        print("=" * 60)
        
        test_results = results.get("test_results", {})
        successful_tests = [r for r in test_results.values() if r.get("success", False)]
        
        print(f"📊 Overall Status: {'✅ PRODUCTION READY' if results.get('production_ready', False) else '❌ NOT READY'}")
        print(f"📈 Success Rate: {len(successful_tests)}/{len(test_results)} ({len(successful_tests)/len(test_results)*100:.1f}%)")
        print(f"⏱️ Total Duration: {results.get('total_duration', 0):.1f}s")
        
        print(f"\n📋 Test Results:")
        for test_name, result in test_results.items():
            status = "✅" if result.get("success", False) else "❌"
            duration = result.get("duration", 0)
            print(f"  {status} {test_name.replace('_', ' ').title()}: {duration:.2f}s")
        
        # Show key metrics
        success_criteria = test_results.get("success_criteria_validation", {}).get("result", {})
        overall = success_criteria.get("overall_results", {})
        
        if overall:
            print(f"\n🏆 Key Metrics:")
            print(f"  Overall Score: {overall.get('overall_percentage', 0):.1%}")
            print(f"  Grade: {overall.get('overall_grade', 'Unknown')}")
            print(f"  Production Ready: {'✅' if overall.get('production_ready', False) else '❌'}")
        
        # Recommendations
        recommendations = results.get("recommendations", [])
        if recommendations:
            print(f"\n💡 Recommendations:")
            for i, rec in enumerate(recommendations, 1):
                print(f"  {i}. {rec}")
        
        # Next steps
        if results.get("production_ready", False):
            print(f"\n🚀 Next Steps:")
            print(f"  1. Review performance report")
            print(f"  2. Deploy to staging environment")
            print(f"  3. Set up production monitoring")
            print(f"  4. Plan production rollout")
        else:
            print(f"\n🔧 Next Steps:")
            print(f"  1. Address failed test criteria")
            print(f"  2. Optimize performance bottlenecks")
            print(f"  3. Re-run validation tests")
            print(f"  4. Re-assess production readiness")
        
        print(f"\n📅 Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

async def main():
    """Main test runner."""
    runner = ProductionTestRunner()
    
    # Run all production tests
    results = await runner.run_all_tests()
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
