"""
V13.0 Cache Validation Test
Tests cache performance and behavior across multiple requests.
"""

import asyncio
import sys
import os
import time
import json
from typing import Dict, List, Any, Optional
import statistics

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest
from services.city_index_v10 import load_city_index, save_city_index, get_city_stats
from services.semantic_vector_retriever_v13 import build_semantic_index, load_semantic_index, get_semantic_index_stats
from services.vector_index_storage_v13 import vector_index_exists, is_vector_index_stale
from services.performance_tracker_v13 import get_performance_summary

class CacheValidationTestSuite:
    """
    Comprehensive cache validation and performance testing.
    """
    
    def __init__(self):
        self.test_city = "Paris"
        self.test_config = {
            "destination": "Paris",
            "days": 2,
            "interests": ["culture", "heritage"],
            "traveler_type": "solo"
        }
        self.test_results = []
    
    async def clear_all_caches(self) -> bool:
        """
        Clear all caches for clean testing.
        
        Returns:
            True if caches cleared successfully
        """
        print("🧹 Clearing all caches...")
        
        try:
            # Clear city index cache
            city_index_file = f"data/cities/{self.test_city.lower()}_index.pkl"
            if os.path.exists(city_index_file):
                os.remove(city_index_file)
                print(f"  ✅ Removed city index cache")
            
            # Clear vector index cache
            vector_index_file = f"data/vectors/{self.test_city.lower()}_vector.pkl"
            if os.path.exists(vector_index_file):
                os.remove(vector_index_file)
                print(f"  ✅ Removed vector index cache")
            
            # Clear any other cache files
            cache_files = [
                f"data/cities/{self.test_city.lower()}_cache.json",
                f"data/vectors/{self.test_city.lower()}_semantic.pkl"
            ]
            
            for cache_file in cache_files:
                if os.path.exists(cache_file):
                    os.remove(cache_file)
                    print(f"  ✅ Removed cache file: {cache_file}")
            
            print("✅ All caches cleared")
            return True
            
        except Exception as e:
            print(f"❌ Failed to clear caches: {e}")
            return False
    
    async def run_cache_test_sequence(self) -> Dict[str, Any]:
        """
        Run the complete cache test sequence.
        
        Returns:
            Cache test results
        """
        print(f"🚀 Starting Cache Validation Test Sequence for {self.test_city}")
        print("=" * 60)
        
        # Test sequence
        test_sequence = [
            {"run": 1, "expected_behavior": "OSM fetch + vector build", "expected_time_range": (3.0, 10.0)},
            {"run": 2, "expected_behavior": "city index cache hit", "expected_time_range": (0.5, 2.0)},
            {"run": 3, "expected_behavior": "vector index cache hit", "expected_time_range": (0.1, 1.0)}
        ]
        
        sequence_results = []
        
        for test_step in test_sequence:
            print(f"\n📍 Run {test_step['run']}: {test_step['expected_behavior']}")
            print(f"⏱️ Expected time range: {test_step['expected_time_range'][0]}-{test_step['expected_time_range'][1]}s")
            
            # Run the test
            result = await self._run_single_cache_test(test_step['run'], test_step)
            sequence_results.append(result)
            
            # Validate behavior
            self._validate_cache_behavior(result, test_step)
            
            # Small delay between runs
            await asyncio.sleep(1)
        
        # Calculate sequence statistics
        sequence_stats = self._calculate_sequence_statistics(sequence_results)
        
        # Generate cache validation report
        validation_report = self._generate_cache_validation_report(sequence_results, sequence_stats)
        
        return {
            "test_city": self.test_city,
            "test_config": self.test_config,
            "sequence_results": sequence_results,
            "sequence_statistics": sequence_stats,
            "validation_report": validation_report
        }
    
    async def _run_single_cache_test(self, run_number: int, test_step: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run a single cache test.
        
        Args:
            run_number: Run number
            test_step: Test step configuration
            
        Returns:
            Test result
        """
        start_time = time.time()
        
        try:
            # Create request
            request = V4GenerateRequest(**self.test_config)
            
            # Generate itinerary
            result = await generate_v4_itinerary(request)
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Check cache states
            cache_states = self._check_cache_states()
            
            # Get performance metrics
            perf_metrics = get_performance_summary()
            
            # Validate result
            validation_result = self._validate_result_structure(result)
            
            test_result = {
                "run_number": run_number,
                "success": True,
                "duration": duration,
                "expected_behavior": test_step["expected_behavior"],
                "expected_time_range": test_step["expected_time_range"],
                "cache_states": cache_states,
                "performance_metrics": perf_metrics,
                "validation_result": validation_result,
                "result": result
            }
            
            print(f"  ⏱️ Duration: {duration:.2f}s")
            print(f"  📊 Cache states: {cache_states}")
            print(f"  ✅ Result structure: {'Valid' if validation_result['valid'] else 'Invalid'}")
            
            return test_result
            
        except Exception as e:
            duration = time.time() - start_time
            
            test_result = {
                "run_number": run_number,
                "success": False,
                "duration": duration,
                "expected_behavior": test_step["expected_behavior"],
                "expected_time_range": test_step["expected_time_range"],
                "error": str(e),
                "cache_states": self._check_cache_states(),
                "result": None
            }
            
            print(f"  ❌ Failed: {e}")
            return test_result
    
    def _check_cache_states(self) -> Dict[str, bool]:
        """
        Check current cache states.
        
        Returns:
            Cache states dictionary
        """
        cache_states = {
            "city_index_exists": False,
            "vector_index_exists": False,
            "city_index_loaded": False,
            "vector_index_loaded": False
        }
        
        try:
            # Check city index
            city_index_data = load_city_index(self.test_city)
            cache_states["city_index_exists"] = city_index_data is not None
            cache_states["city_index_loaded"] = city_index_data is not None
            
            # Check vector index
            vector_index_data = load_semantic_index(self.test_city)
            cache_states["vector_index_exists"] = vector_index_data is not None
            cache_states["vector_index_loaded"] = vector_index_data is not None
            
        except Exception as e:
            print(f"  ⚠️ Cache state check failed: {e}")
        
        return cache_states
    
    def _validate_result_structure(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate result structure.
        
        Args:
            result: Itinerary result
            
        Returns:
            Validation result
        """
        validation = {
            "valid": True,
            "issues": []
        }
        
        if not isinstance(result, dict):
            validation["valid"] = False
            validation["issues"].append("Result is not a dictionary")
            return validation
        
        # Check required fields
        required_fields = ["destination", "version", "days"]
        for field in required_fields:
            if field not in result:
                validation["valid"] = False
                validation["issues"].append(f"Missing field: {field}")
        
        # Check days structure
        days = result.get("days", [])
        if not isinstance(days, list):
            validation["valid"] = False
            validation["issues"].append("Days is not a list")
        elif len(days) != self.test_config["days"]:
            validation["valid"] = False
            validation["issues"].append(f"Days count mismatch: expected {self.test_config['days']}, got {len(days)}")
        
        return validation
    
    def _validate_cache_behavior(self, result: Dict[str, Any], test_step: Dict[str, Any]) -> None:
        """
        Validate cache behavior against expectations.
        
        Args:
            result: Test result
            test_step: Test step configuration
        """
        run_number = result["run_number"]
        duration = result["duration"]
        cache_states = result["cache_states"]
        expected_behavior = test_step["expected_behavior"]
        expected_time_range = test_step["expected_time_range"]
        
        # Validate timing
        time_in_range = expected_time_range[0] <= duration <= expected_time_range[1]
        
        # Validate cache behavior
        behavior_correct = False
        
        if run_number == 1:
            # First run: should be slow (OSM + vector build)
            behavior_correct = (
                not cache_states["city_index_exists"] and
                not cache_states["vector_index_exists"] and
                not time_in_range  # Should be slower than expected range
            )
        elif run_number == 2:
            # Second run: should be fast (city index cache)
            behavior_correct = (
                cache_states["city_index_exists"] and
                cache_states["city_index_loaded"] and
                time_in_range
            )
        elif run_number == 3:
            # Third run: should be very fast (vector index cache)
            behavior_correct = (
                cache_states["vector_index_exists"] and
                cache_states["vector_index_loaded"] and
                time_in_range
            )
        
        # Print validation results
        print(f"  🔍 Cache behavior validation:")
        print(f"    Expected: {expected_behavior}")
        print(f"    Timing: {'✅' if time_in_range else '❌'} ({duration:.2f}s)")
        print(f"    Behavior: {'✅' if behavior_correct else '❌'}")
        
        if not behavior_correct:
            print(f"    ⚠️ Cache behavior doesn't match expectations")
            print(f"    Cache states: {cache_states}")
    
    def _calculate_sequence_statistics(self, sequence_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate statistics across the test sequence.
        
        Args:
            sequence_results: List of test results
            
        Returns:
            Sequence statistics
        """
        successful_runs = [r for r in sequence_results if r.get("success", False)]
        
        if not successful_runs:
            return {
                "total_runs": len(sequence_results),
                "successful_runs": 0,
                "success_rate": 0.0
            }
        
        durations = [r["duration"] for r in successful_runs]
        
        # Calculate improvement
        if len(durations) >= 2:
            first_run_duration = durations[0]
            second_run_duration = durations[1] if len(durations) > 1 else first_run_duration
            third_run_duration = durations[2] if len(durations) > 2 else second_run_duration
            
            cache_improvement_1 = (first_run_duration - second_run_duration) / first_run_duration * 100
            cache_improvement_2 = (second_run_duration - third_run_duration) / second_run_duration * 100
            total_improvement = (first_run_duration - third_run_duration) / first_run_duration * 100
        else:
            cache_improvement_1 = cache_improvement_2 = total_improvement = 0
        
        return {
            "total_runs": len(sequence_results),
            "successful_runs": len(successful_runs),
            "success_rate": len(successful_runs) / len(sequence_results),
            "duration_stats": {
                "first_run": durations[0] if durations else 0,
                "second_run": durations[1] if len(durations) > 1 else 0,
                "third_run": durations[2] if len(durations) > 2 else 0,
                "min_duration": min(durations),
                "max_duration": max(durations),
                "avg_duration": statistics.mean(durations)
            },
            "cache_improvement": {
                "first_to_second": cache_improvement_1,
                "second_to_third": cache_improvement_2,
                "total_improvement": total_improvement
            },
            "target_achieved": durations[-1] < 1.0 if durations else False  # Target: < 1 second
        }
    
    def _generate_cache_validation_report(self, sequence_results: List[Dict[str, Any]], sequence_stats: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive cache validation report.
        
        Args:
            sequence_results: Test sequence results
            sequence_stats: Sequence statistics
            
        Returns:
            Validation report
        """
        # Analyze cache effectiveness
        cache_effectiveness = self._analyze_cache_effectiveness(sequence_results)
        
        # Performance analysis
        performance_analysis = self._analyze_performance_trends(sequence_results)
        
        # Cache behavior validation
        behavior_validation = self._validate_expected_behaviors(sequence_results)
        
        # Overall assessment
        overall_assessment = self._generate_overall_assessment(sequence_stats, cache_effectiveness)
        
        return {
            "cache_effectiveness": cache_effectiveness,
            "performance_analysis": performance_analysis,
            "behavior_validation": behavior_validation,
            "overall_assessment": overall_assessment,
            "recommendations": self._generate_recommendations(sequence_stats, cache_effectiveness)
        }
    
    def _analyze_cache_effectiveness(self, sequence_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze cache effectiveness.
        
        Args:
            sequence_results: Test sequence results
            
        Returns:
            Cache effectiveness analysis
        """
        if len(sequence_results) < 2:
            return {"effective": False, "reason": "Insufficient data"}
        
        durations = [r["duration"] for r in sequence_results if r.get("success", False)]
        
        if len(durations) < 2:
            return {"effective": False, "reason": "No successful runs"}
        
        # Calculate effectiveness metrics
        first_duration = durations[0]
        last_duration = durations[-1]
        
        speed_improvement = (first_duration - last_duration) / first_duration * 100
        time_saved = first_duration - last_duration
        
        # Check if target achieved
        target_achieved = last_duration < 1.0  # Target: < 1 second
        
        return {
            "effective": speed_improvement > 50 and target_achieved,
            "speed_improvement_percent": speed_improvement,
            "time_saved_seconds": time_saved,
            "target_achieved": target_achieved,
            "final_duration": last_duration,
            "initial_duration": first_duration
        }
    
    def _analyze_performance_trends(self, sequence_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze performance trends.
        
        Args:
            sequence_results: Test sequence results
            
        Returns:
            Performance trend analysis
        """
        successful_results = [r for r in sequence_results if r.get("success", False)]
        
        if len(successful_results) < 2:
            return {"trend": "insufficient_data"}
        
        durations = [r["duration"] for r in successful_results]
        
        # Calculate trend
        if len(durations) == 3:
            # Check if consistently decreasing
            decreasing = durations[0] > durations[1] > durations[2]
            
            # Calculate trend slope
            x = [1, 2, 3]
            slope = (durations[2] - durations[0]) / 2  # Simple linear trend
            
            trend_type = "decreasing" if decreasing else "stable" if abs(slope) < 0.1 else "increasing"
            
            return {
                "trend": trend_type,
                "slope": slope,
                "consistency": decreasing,
                "variation_coefficient": statistics.stdev(durations) / statistics.mean(durations) if statistics.mean(durations) > 0 else 0
            }
        
        return {"trend": "insufficient_runs"}
    
    def _validate_expected_behaviors(self, sequence_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate expected cache behaviors.
        
        Args:
            sequence_results: Test sequence results
            
        Returns:
            Behavior validation results
        """
        behaviors_validated = {
            "run_1_osm_build": False,
            "run_2_city_cache": False,
            "run_3_vector_cache": False,
            "overall_valid": False
        }
        
        for result in sequence_results:
            run_number = result["run_number"]
            cache_states = result.get("cache_states", {})
            duration = result.get("duration", 0)
            
            if run_number == 1:
                # First run: should not have caches
                behaviors_validated["run_1_osm_build"] = (
                    not cache_states.get("city_index_exists", True) and
                    not cache_states.get("vector_index_exists", True) and
                    duration > 2.0  # Should be slow
                )
            elif run_number == 2:
                # Second run: should have city cache
                behaviors_validated["run_2_city_cache"] = (
                    cache_states.get("city_index_exists", False) and
                    cache_states.get("city_index_loaded", False) and
                    duration < 3.0  # Should be faster
                )
            elif run_number == 3:
                # Third run: should have vector cache
                behaviors_validated["run_3_vector_cache"] = (
                    cache_states.get("vector_index_exists", False) and
                    cache_states.get("vector_index_loaded", False) and
                    duration < 1.5  # Should be very fast
                )
        
        behaviors_validated["overall_valid"] = all([
            behaviors_validated["run_1_osm_build"],
            behaviors_validated["run_2_city_cache"],
            behaviors_validated["run_3_vector_cache"]
        ])
        
        return behaviors_validated
    
    def _generate_overall_assessment(self, sequence_stats: Dict[str, Any], cache_effectiveness: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate overall assessment.
        
        Args:
            sequence_stats: Sequence statistics
            cache_effectiveness: Cache effectiveness analysis
            
        Returns:
            Overall assessment
        """
        success_rate = sequence_stats.get("success_rate", 0)
        total_improvement = sequence_stats.get("cache_improvement", {}).get("total_improvement", 0)
        target_achieved = sequence_stats.get("target_achieved", False)
        cache_effective = cache_effectiveness.get("effective", False)
        
        # Calculate overall score
        score_components = {
            "success_rate": success_rate,
            "improvement": min(total_improvement / 100, 1.0),  # Normalize to 0-1
            "target_achieved": 1.0 if target_achieved else 0.0,
            "cache_effective": 1.0 if cache_effective else 0.0
        }
        
        overall_score = sum(score_components.values()) / len(score_components)
        
        # Determine grade
        if overall_score >= 0.9:
            grade = "A+ (Excellent)"
        elif overall_score >= 0.8:
            grade = "A (Very Good)"
        elif overall_score >= 0.7:
            grade = "B (Good)"
        elif overall_score >= 0.6:
            grade = "C (Fair)"
        else:
            grade = "D (Poor)"
        
        return {
            "overall_score": overall_score,
            "grade": grade,
            "score_components": score_components,
            "production_ready": overall_score >= 0.8 and target_achieved
        }
    
    def _generate_recommendations(self, sequence_stats: Dict[str, Any], cache_effectiveness: Dict[str, Any]) -> List[str]:
        """
        Generate recommendations based on test results.
        
        Args:
            sequence_stats: Sequence statistics
            cache_effectiveness: Cache effectiveness analysis
            
        Returns:
            List of recommendations
        """
        recommendations = []
        
        success_rate = sequence_stats.get("success_rate", 0)
        total_improvement = sequence_stats.get("cache_improvement", {}).get("total_improvement", 0)
        target_achieved = sequence_stats.get("target_achieved", False)
        
        if success_rate < 1.0:
            recommendations.append("Some requests failed. Review error logs and improve error handling.")
        
        if total_improvement < 50:
            recommendations.append("Cache improvement is minimal. Review caching strategy implementation.")
        
        if not target_achieved:
            recommendations.append("Target runtime (< 1s) not achieved. Optimize vector search and caching.")
        
        if not cache_effectiveness.get("effective", False):
            recommendations.append("Cache system not working effectively. Debug cache loading and saving.")
        
        if sequence_stats.get("duration_stats", {}).get("avg_duration", 0) > 2.0:
            recommendations.append("Average runtime too high. Consider performance optimizations.")
        
        if not recommendations:
            recommendations.append("Cache system working well! Continue monitoring performance.")
        
        return recommendations
    
    async def run_comprehensive_cache_test(self) -> Dict[str, Any]:
        """
        Run comprehensive cache validation test.
        
        Returns:
            Comprehensive test results
        """
        print("🚀 Starting Comprehensive Cache Validation Test...")
        
        # Clear caches first
        if not await self.clear_all_caches():
            return {"success": False, "error": "Failed to clear caches"}
        
        # Run cache test sequence
        cache_results = await self.run_cache_test_sequence()
        
        # Save results
        self._save_cache_test_results(cache_results)
        
        return cache_results
    
    def _save_cache_test_results(self, results: Dict[str, Any]) -> None:
        """
        Save cache test results to file.
        
        Args:
            results: Test results
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = f"cache_validation_test_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Cache test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save test results: {e}")

async def main():
    """Main test runner."""
    test_suite = CacheValidationTestSuite()
    
    # Run comprehensive cache test
    results = await test_suite.run_comprehensive_cache_test()
    
    # Print summary
    validation_report = results.get("validation_report", {})
    overall_assessment = validation_report.get("overall_assessment", {})
    
    print(f"\n📊 Cache Validation Summary:")
    print(f"  Overall Score: {overall_assessment.get('overall_score', 0):.1%}")
    print(f"  Grade: {overall_assessment.get('grade', 'Unknown')}")
    print(f"  Production Ready: {'✅' if overall_assessment.get('production_ready', False) else '❌'}")
    
    recommendations = validation_report.get("recommendations", [])
    if recommendations:
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. {rec}")
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
