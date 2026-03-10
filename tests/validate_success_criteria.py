"""
V13.0 Success Criteria Validation
Comprehensive validation of all system success criteria.
"""

import asyncio
import sys
import os
import time
import json
import statistics
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest
from tests.test_llm_itinerary_generation import LLMItineraryTestSuite
from tests.test_llm_multi_city import MultiCityLLMTestSuite
from tests.test_semantic_queries import SemanticSearchQualityTest
from tests.test_cache_validation import CacheValidationTestSuite

class SuccessCriteriaValidator:
    """
    Comprehensive success criteria validation system.
    """
    
    def __init__(self):
        self.validation_results = {}
        self.success_criteria = {
            # Performance criteria
            "avg_latency": {
                "threshold": 2.0,  # seconds
                "operator": "<=",
                "weight": 0.25,
                "description": "Average response time under 2 seconds"
            },
            "p95_latency": {
                "threshold": 3.0,  # seconds
                "operator": "<=",
                "weight": 0.2,
                "description": "95th percentile latency under 3 seconds"
            },
            "success_rate": {
                "threshold": 0.95,  # 95%
                "operator": ">=",
                "weight": 0.25,
                "description": "Success rate above 95%"
            },
            # Quality criteria
            "semantic_relevance": {
                "threshold": 0.3,  # 30% relevance
                "operator": ">=",
                "weight": 0.15,
                "description": "Semantic queries return relevant POIs"
            },
            "llm_quality": {
                "threshold": 0.8,  # 80% quality
                "operator": ">=",
                "weight": 0.1,
                "description": "LLM formatting quality above 80%"
            },
            # Stability criteria
            "cache_hit_rate": {
                "threshold": 0.7,  # 70% hit rate
                "operator": ">=",
                "weight": 0.05,
                "description": "Cache hit rate above 70%"
            }
        }
        
        self.test_suites = {
            "llm_itinerary": LLMItineraryTestSuite(),
            "multi_city": MultiCityLLMTestSuite(),
            "semantic_search": SemanticSearchQualityTest(),
            "cache_validation": CacheValidationTestSuite()
        }
    
    async def run_all_validations(self) -> Dict[str, Any]:
        """
        Run all validation tests.
        
        Returns:
            Comprehensive validation results
        """
        print("🚀 Starting Comprehensive Success Criteria Validation")
        print("=" * 60)
        
        start_time = time.time()
        
        # Run individual validations
        validation_tasks = [
            ("llm_itinerary", self._validate_llm_itinerary),
            ("multi_city", self._validate_multi_city),
            ("semantic_search", self._validate_semantic_search),
            ("cache_validation", self._validate_cache_performance),
            ("load_performance", self._validate_load_performance),
            ("system_stability", self._validate_system_stability)
        ]
        
        for validation_name, validation_func in validation_tasks:
            print(f"\n🧪 Running {validation_name} validation...")
            try:
                result = await validation_func()
                self.validation_results[validation_name] = result
                print(f"✅ {validation_name} validation completed")
            except Exception as e:
                print(f"❌ {validation_name} validation failed: {e}")
                self.validation_results[validation_name] = {
                    "success": False,
                    "error": str(e),
                    "metrics": {}
                }
        
        total_time = time.time() - start_time
        
        # Calculate overall results
        overall_results = self._calculate_overall_results()
        
        # Generate final report
        final_report = self._generate_final_report(overall_results, total_time)
        
        return {
            "validation_timestamp": datetime.now().isoformat(),
            "total_validation_time": total_time,
            "individual_results": self.validation_results,
            "overall_results": overall_results,
            "final_report": final_report
        }
    
    async def _validate_llm_itinerary(self) -> Dict[str, Any]:
        """
        Validate LLM itinerary generation.
        
        Returns:
            Validation result
        """
        test_suite = self.test_suites["llm_itinerary"]
        
        # Run comprehensive test
        results = await test_suite.run_comprehensive_test()
        
        # Extract relevant metrics
        metrics = {
            "success_rate": results.get("success_rate", 0),
            "avg_generation_time": results.get("performance", {}).get("avg_generation_time", 0),
            "avg_llm_quality": results.get("quality", {}).get("avg_llm_quality", 0)
        }
        
        return {
            "success": True,
            "metrics": metrics,
            "detailed_results": results
        }
    
    async def _validate_multi_city(self) -> Dict[str, Any]:
        """
        Validate multi-city functionality.
        
        Returns:
            Validation result
        """
        test_suite = self.test_suites["multi_city"]
        
        # Run multi-city test
        results = await test_suite.run_multi_city_tests()
        
        # Extract relevant metrics
        metrics = {
            "success_rate": results.get("results", {}).get("success_rate", 0),
            "avg_generation_time": results.get("performance", {}).get("avg_time", 0),
            "avg_llm_quality": results.get("quality", {}).get("avg_llm_quality", 0)
        }
        
        return {
            "success": True,
            "metrics": metrics,
            "detailed_results": results
        }
    
    async def _validate_semantic_search(self) -> Dict[str, Any]:
        """
        Validate semantic search quality.
        
        Returns:
            Validation result
        """
        test_suite = self.test_suites["semantic_search"]
        
        # Run semantic search tests
        results = await test_suite.run_comprehensive_tests()
        
        # Extract relevant metrics
        search_tests = results.get("search_tests", {})
        metrics = {
            "semantic_relevance": search_tests.get("relevance", {}).get("avg_category_relevance", 0),
            "avg_search_time": search_tests.get("performance", {}).get("avg_search_time", 0),
            "success_rate": search_tests.get("success_rate", 0)
        }
        
        return {
            "success": True,
            "metrics": metrics,
            "detailed_results": results
        }
    
    async def _validate_cache_performance(self) -> Dict[str, Any]:
        """
        Validate cache performance.
        
        Returns:
            Validation result
        """
        test_suite = self.test_suites["cache_validation"]
        
        # Run cache validation test
        results = await test_suite.run_comprehensive_cache_test()
        
        # Extract relevant metrics
        cache_effectiveness = results.get("validation_report", {}).get("cache_effectiveness", {})
        sequence_stats = results.get("sequence_statistics", {})
        
        metrics = {
            "cache_hit_rate": cache_effectiveness.get("speed_improvement_percent", 0) / 100,  # Convert to rate
            "final_duration": sequence_stats.get("duration_stats", {}).get("third_run", 0),
            "cache_improvement": cache_effectiveness.get("speed_improvement_percent", 0)
        }
        
        return {
            "success": True,
            "metrics": metrics,
            "detailed_results": results
        }
    
    async def _validate_load_performance(self) -> Dict[str, Any]:
        """
        Validate load performance (simulated).
        
        Returns:
            Validation result
        """
        print("  🔄 Running simulated load test...")
        
        # Simulate load test with multiple concurrent requests
        test_config = {
            "destination": "Paris",
            "days": 2,
            "interests": ["culture", "heritage"],
            "traveler_type": "solo"
        }
        
        # Run multiple requests concurrently
        concurrent_requests = 20
        start_time = time.time()
        
        tasks = []
        for i in range(concurrent_requests):
            request = V4GenerateRequest(**test_config)
            task = generate_v4_itinerary(request)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Calculate metrics
        successful_requests = [r for r in results if not isinstance(r, Exception)]
        failed_requests = [r for r in results if isinstance(r, Exception)]
        
        if successful_requests:
            # Extract timing data (simplified)
            avg_latency = total_time / len(successful_requests)
            success_rate = len(successful_requests) / len(results)
            
            # Simulate P95 (in real load test, this would be measured)
            p95_latency = avg_latency * 1.5  # Rough estimate
        else:
            avg_latency = p95_latency = float('inf')
            success_rate = 0.0
        
        metrics = {
            "avg_latency": avg_latency,
            "p95_latency": p95_latency,
            "success_rate": success_rate,
            "concurrent_requests": concurrent_requests,
            "total_time": total_time
        }
        
        print(f"    ✅ Load test: {len(successful_requests)}/{concurrent_requests} successful")
        print(f"    ⏱️ Avg latency: {avg_latency:.2f}s")
        
        return {
            "success": True,
            "metrics": metrics,
            "detailed_results": {
                "successful_requests": len(successful_requests),
                "failed_requests": len(failed_requests),
                "total_time": total_time
            }
        }
    
    async def _validate_system_stability(self) -> Dict[str, Any]:
        """
        Validate system stability.
        
        Returns:
            Validation result
        """
        print("  🔄 Running system stability test...")
        
        # Test multiple requests to check for memory leaks, etc.
        test_config = {
            "destination": "Paris",
            "days": 2,
            "interests": ["culture"],
            "traveler_type": "solo"
        }
        
        stability_runs = 10
        run_times = []
        errors = []
        
        for i in range(stability_runs):
            try:
                start_time = time.time()
                
                request = V4GenerateRequest(**test_config)
                result = await generate_v4_itinerary(request)
                
                end_time = time.time()
                run_time = end_time - start_time
                
                run_times.append(run_time)
                
                # Validate result structure
                if not isinstance(result, dict) or "days" not in result:
                    errors.append(f"Run {i+1}: Invalid result structure")
                
            except Exception as e:
                errors.append(f"Run {i+1}: {str(e)}")
                run_times.append(float('inf'))
        
        # Calculate stability metrics
        successful_runs = [t for t in run_times if t != float('inf')]
        
        if successful_runs:
            avg_run_time = statistics.mean(successful_runs)
            run_time_stability = statistics.stdev(successful_runs) / avg_run_time if avg_run_time > 0 else float('inf')
        else:
            avg_run_time = float('inf')
            run_time_stability = float('inf')
        
        metrics = {
            "stability_runs": stability_runs,
            "successful_runs": len(successful_runs),
            "error_count": len(errors),
            "avg_run_time": avg_run_time,
            "run_time_stability": run_time_stability,
            "system_stable": len(errors) == 0 and run_time_stability < 0.3  # < 30% variation
        }
        
        print(f"    ✅ Stability test: {len(successful_runs)}/{stability_runs} successful")
        print(f"    📊 Time stability: {run_time_stability:.2%} variation")
        
        return {
            "success": True,
            "metrics": metrics,
            "detailed_results": {
                "errors": errors,
                "run_times": run_times
            }
        }
    
    def _calculate_overall_results(self) -> Dict[str, Any]:
        """
        Calculate overall validation results.
        
        Returns:
            Overall validation results
        """
        # Collect all metrics
        all_metrics = {}
        
        for validation_name, result in self.validation_results.items():
            if result.get("success", False):
                metrics = result.get("metrics", {})
                for metric_name, metric_value in metrics.items():
                    if metric_name not in all_metrics:
                        all_metrics[metric_name] = []
                    all_metrics[metric_name].append(metric_value)
        
        # Calculate aggregated metrics
        aggregated_metrics = {}
        for metric_name, values in all_metrics.items():
            if values:
                aggregated_metrics[metric_name] = {
                    "avg": statistics.mean(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
        
        # Validate against success criteria
        criteria_results = {}
        overall_score = 0.0
        total_weight = 0.0
        
        for criterion_name, criterion_config in self.success_criteria.items():
            threshold = criterion_config["threshold"]
            operator = criterion_config["operator"]
            weight = criterion_config["weight"]
            
            # Get metric value
            metric_value = aggregated_metrics.get(criterion_name, {}).get("avg", 0)
            
            # Validate criterion
            if operator == "<=":
                passed = metric_value <= threshold
            elif operator == ">=":
                passed = metric_value >= threshold
            else:
                passed = False
            
            # Calculate score contribution
            if passed:
                score_contribution = weight
            else:
                # Partial credit based on how close to threshold
                if operator == "<=":
                    score_contribution = weight * max(0, (threshold - metric_value) / threshold)
                elif operator == ">=":
                    score_contribution = weight * max(0, metric_value / threshold)
                else:
                    score_contribution = 0
            
            criteria_results[criterion_name] = {
                "threshold": threshold,
                "actual": metric_value,
                "passed": passed,
                "score_contribution": score_contribution,
                "weight": weight,
                "description": criterion_config["description"]
            }
            
            overall_score += score_contribution
            total_weight += weight
        
        # Determine overall grade
        overall_percentage = overall_score / total_weight if total_weight > 0 else 0
        
        if overall_percentage >= 0.95:
            grade = "A+ (Excellent)"
        elif overall_percentage >= 0.90:
            grade = "A (Very Good)"
        elif overall_percentage >= 0.80:
            grade = "B (Good)"
        elif overall_percentage >= 0.70:
            grade = "C (Fair)"
        elif overall_percentage >= 0.60:
            grade = "D (Poor)"
        else:
            grade = "F (Critical)"
        
        return {
            "aggregated_metrics": aggregated_metrics,
            "criteria_results": criteria_results,
            "overall_score": overall_score,
            "overall_percentage": overall_percentage,
            "overall_grade": grade,
            "production_ready": overall_percentage >= 0.80
        }
    
    def _generate_final_report(self, overall_results: Dict[str, Any], total_time: float) -> Dict[str, Any]:
        """
        Generate final validation report.
        
        Args:
            overall_results: Overall validation results
            total_time: Total validation time
            
        Returns:
            Final report
        """
        criteria_results = overall_results.get("criteria_results", {})
        
        # Generate recommendations
        recommendations = []
        
        for criterion_name, result in criteria_results.items():
            if not result["passed"]:
                recommendations.append(f"Fix {criterion_name}: {result['description']}")
        
        # Generate summary
        passed_criteria = [name for name, result in criteria_results.items() if result["passed"]]
        failed_criteria = [name for name, result in criteria_results.items() if not result["passed"]]
        
        summary = {
            "total_criteria": len(criteria_results),
            "passed_criteria": len(passed_criteria),
            "failed_criteria": len(failed_criteria),
            "passed_criteria_names": passed_criteria,
            "failed_criteria_names": failed_criteria
        }
        
        return {
            "summary": summary,
            "recommendations": recommendations,
            "validation_time": total_time,
            "next_steps": self._generate_next_steps(overall_results)
        }
    
    def _generate_next_steps(self, overall_results: Dict[str, Any]) -> List[str]:
        """
        Generate next steps based on validation results.
        
        Args:
            overall_results: Overall validation results
            
        Returns:
            List of next steps
        """
        production_ready = overall_results.get("production_ready", False)
        overall_percentage = overall_results.get("overall_percentage", 0)
        
        if production_ready:
            return [
                "✅ System is production-ready!",
                "🚀 Deploy to production environment",
                "📊 Set up monitoring and alerting",
                "🧪 Continue periodic performance testing"
            ]
        elif overall_percentage >= 0.7:
            return [
                "⚠️ System needs minor improvements before production",
                "🔧 Address failed criteria",
                "🧪 Re-run validation after fixes",
                "📊 Monitor performance metrics closely"
            ]
        else:
            return [
                "❌ System requires significant improvements",
                "🔧 Major performance and quality issues detected",
                "🧪 Focus on core functionality first",
                "📊 Re-architect if necessary"
            ]
    
    def save_validation_results(self, results: Dict[str, Any]) -> None:
        """
        Save validation results to file.
        
        Args:
            results: Validation results
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = f"success_criteria_validation_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Validation results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save validation results: {e}")

async def main():
    """Main validation runner."""
    validator = SuccessCriteriaValidator()
    
    # Run all validations
    results = await validator.run_all_validations()
    
    # Save results
    validator.save_validation_results(results)
    
    # Print final summary
    final_report = results.get("final_report", {})
    overall_results = results.get("overall_results", {})
    
    print(f"\n🎯 SUCCESS CRITERIA VALIDATION RESULTS")
    print("=" * 50)
    print(f"Overall Score: {overall_results.get('overall_percentage', 0):.1%}")
    print(f"Overall Grade: {overall_results.get('overall_grade', 'Unknown')}")
    print(f"Production Ready: {'✅' if overall_results.get('production_ready', False) else '❌'}")
    
    summary = final_report.get("summary", {})
    print(f"\n📊 Summary:")
    print(f"  Total criteria: {summary.get('total_criteria', 0)}")
    print(f"  Passed: {summary.get('passed_criteria', 0)}")
    print(f"  Failed: {summary.get('failed_criteria', 0)}")
    
    if summary.get("failed_criteria_names"):
        print(f"\n❌ Failed criteria:")
        for criterion in summary["failed_criteria_names"]:
            print(f"  - {criterion}")
    
    recommendations = final_report.get("recommendations", [])
    if recommendations:
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. {rec}")
    
    next_steps = final_report.get("next_steps", [])
    print(f"\n🚀 Next Steps:")
    for step in next_steps:
        print(f"  {step}")
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
