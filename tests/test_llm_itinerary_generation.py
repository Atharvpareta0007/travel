"""
V13.0 LLM Itinerary Generation Test
Tests the full pipeline with LLM formatting validation.
"""

import asyncio
import sys
import os
import time
import json
from typing import Dict, Any

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest

class LLMItineraryTestSuite:
    """
    Test suite for LLM itinerary generation.
    """
    
    def __init__(self):
        self.test_results = []
        self.performance_metrics = []
    
    async def test_single_itinerary(self, destination: str, days: int, traveler_type: str, interests: list) -> Dict[str, Any]:
        """
        Test single itinerary generation with full validation.
        
        Args:
            destination: City name
            days: Number of days
            traveler_type: Type of traveler
            interests: List of interests
            
        Returns:
            Test result with validation details
        """
        print(f"🧪 Testing LLM itinerary for {destination} ({days} days, {traveler_type})")
        
        start_time = time.time()
        
        try:
            # Create request
            request = V4GenerateRequest(
                destination=destination,
                days=days,
                interests=interests,
                traveler_type=traveler_type
            )
            
            # Generate itinerary
            result = await generate_v4_itinerary(request)
            
            generation_time = time.time() - start_time
            
            # Validate result structure
            validation_result = self._validate_itinerary_structure(result, destination, days)
            
            # Validate LLM formatting quality
            llm_validation = self._validate_llm_formatting(result)
            
            # Validate semantic search quality
            semantic_validation = self._validate_semantic_quality(result, interests)
            
            # Performance check
            performance_ok = generation_time < 2.0
            
            test_result = {
                "destination": destination,
                "days": days,
                "traveler_type": traveler_type,
                "interests": interests,
                "success": True,
                "generation_time": generation_time,
                "performance_ok": performance_ok,
                "validation": validation_result,
                "llm_validation": llm_validation,
                "semantic_validation": semantic_validation,
                "result": result
            }
            
            print(f"  ✅ Generated in {generation_time:.2f}s")
            print(f"  📊 Structure: {'✅' if validation_result['valid'] else '❌'}")
            print(f"  🤖 LLM Quality: {'✅' if llm_validation['valid'] else '❌'}")
            print(f"  🔍 Semantic: {'✅' if semantic_validation['valid'] else '❌'}")
            
            return test_result
            
        except Exception as e:
            generation_time = time.time() - start_time
            
            test_result = {
                "destination": destination,
                "days": days,
                "traveler_type": traveler_type,
                "interests": interests,
                "success": False,
                "generation_time": generation_time,
                "performance_ok": False,
                "error": str(e),
                "result": None
            }
            
            print(f"  ❌ Failed: {e}")
            return test_result
    
    def _validate_itinerary_structure(self, result: Dict[str, Any], expected_destination: str, expected_days: int) -> Dict[str, Any]:
        """
        Validate basic itinerary structure.
        
        Args:
            result: Itinerary result
            expected_destination: Expected city name
            expected_days: Expected number of days
            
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
        
        # Check destination
        if result.get("destination") != expected_destination:
            validation["valid"] = False
            validation["issues"].append(f"Destination mismatch: expected {expected_destination}, got {result.get('destination')}")
        
        # Check version
        version = result.get("version", "")
        if "v13" not in version:
            validation["valid"] = False
            validation["issues"].append(f"Version mismatch: expected v13.x, got {version}")
        
        # Check days
        days = result.get("days", [])
        if len(days) != expected_days:
            validation["valid"] = False
            validation["issues"].append(f"Days count mismatch: expected {expected_days}, got {len(days)}")
        
        # Check day structure
        for i, day in enumerate(days):
            if not isinstance(day, dict):
                validation["valid"] = False
                validation["issues"].append(f"Day {i+1} is not a dictionary")
                continue
            
            if "day" not in day:
                validation["valid"] = False
                validation["issues"].append(f"Day {i+1} missing 'day' field")
            
            if "activities" not in day:
                validation["valid"] = False
                validation["issues"].append(f"Day {i+1} missing 'activities' field")
            elif not isinstance(day["activities"], list):
                validation["valid"] = False
                validation["issues"].append(f"Day {i+1} 'activities' is not a list")
            elif len(day["activities"]) == 0:
                validation["valid"] = False
                validation["issues"].append(f"Day {i+1} has no activities")
        
        return validation
    
    def _validate_llm_formatting(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate LLM formatting quality.
        
        Args:
            result: Itinerary result
            
        Returns:
            LLM validation result
        """
        validation = {
            "valid": True,
            "issues": [],
            "quality_score": 0.0
        }
        
        if not isinstance(result, dict):
            validation["valid"] = False
            validation["issues"].append("Result is not a dictionary")
            return validation
        
        # Check for LLM-formatted content
        days = result.get("days", [])
        total_activities = 0
        formatted_activities = 0
        
        for day in days:
            activities = day.get("activities", [])
            total_activities += len(activities)
            
            for activity in activities:
                # Check for required fields
                required_fields = ["name", "description", "location", "category"]
                missing_fields = [field for field in required_fields if field not in activity or not activity[field]]
                
                if not missing_fields:
                    formatted_activities += 1
                else:
                    validation["issues"].append(f"Activity missing fields: {missing_fields}")
                
                # Check description quality
                description = activity.get("description", "")
                if len(description) < 10:
                    validation["issues"].append(f"Activity description too short: {description[:30]}...")
        
        # Calculate quality score
        if total_activities > 0:
            validation["quality_score"] = formatted_activities / total_activities
            validation["valid"] = validation["quality_score"] >= 0.8  # 80% of activities well-formatted
        
        return validation
    
    def _validate_semantic_quality(self, result: Dict[str, Any], interests: list) -> Dict[str, Any]:
        """
        Validate semantic search quality based on interests.
        
        Args:
            result: Itinerary result
            interests: User interests
            
        Returns:
            Semantic validation result
        """
        validation = {
            "valid": True,
            "issues": [],
            "relevance_score": 0.0
        }
        
        if not isinstance(result, dict):
            validation["valid"] = False
            validation["issues"].append("Result is not a dictionary")
            return validation
        
        # Extract all POI names and categories
        days = result.get("days", [])
        all_pois = []
        
        for day in days:
            activities = day.get("activities", [])
            for activity in activities:
                poi_info = {
                    "name": activity.get("name", "").lower(),
                    "description": activity.get("description", "").lower(),
                    "category": activity.get("category", "").lower()
                }
                all_pois.append(poi_info)
        
        # Check relevance to interests
        relevant_pois = 0
        interest_keywords = {
            "culture": ["museum", "art", "gallery", "culture", "heritage", "historic"],
            "heritage": ["monument", "historic", "heritage", "castle", "palace", "church"],
            "food": ["restaurant", "food", "dining", "cuisine", "cafe", "bistro"],
            "nature": ["park", "garden", "nature", "outdoor", "forest", "lake"],
            "shopping": ["shop", "store", "mall", "market", "shopping", "boutique"]
        }
        
        for poi in all_pois:
            poi_text = f"{poi['name']} {poi['description']} {poi['category']}"
            
            for interest in interests:
                keywords = interest_keywords.get(interest.lower(), [])
                if any(keyword in poi_text for keyword in keywords):
                    relevant_pois += 1
                    break
        
        # Calculate relevance score
        if all_pois:
            validation["relevance_score"] = relevant_pois / len(all_pois)
            validation["valid"] = validation["relevance_score"] >= 0.3  # 30% relevance minimum
        
        return validation
    
    async def run_comprehensive_test(self) -> Dict[str, Any]:
        """
        Run comprehensive LLM itinerary tests.
        
        Returns:
            Test suite results
        """
        print("🚀 Starting LLM Itinerary Generation Test Suite...")
        
        # Test configurations
        test_configs = [
            {"destination": "Paris", "days": 2, "traveler_type": "solo", "interests": ["culture", "heritage"]},
            {"destination": "Tokyo", "days": 3, "traveler_type": "couple", "interests": ["food", "culture"]},
            {"destination": "New York", "days": 1, "traveler_type": "family", "interests": ["nature", "outdoors"]},
            {"destination": "London", "days": 4, "traveler_type": "backpacker", "interests": ["art", "museums"]},
            {"destination": "Rome", "days": 2, "traveler_type": "luxury", "interests": ["heritage", "shopping"]}
        ]
        
        # Run all tests
        tasks = []
        for config in test_configs:
            task = self.test_single_itinerary(**config)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        successful_tests = []
        failed_tests = []
        
        for result in results:
            if isinstance(result, Exception):
                failed_tests.append({"error": str(result)})
            else:
                self.test_results.append(result)
                if result["success"]:
                    successful_tests.append(result)
                else:
                    failed_tests.append(result)
        
        # Calculate statistics
        total_tests = len(self.test_results)
        success_rate = len(successful_tests) / total_tests if total_tests > 0 else 0
        
        # Performance statistics
        generation_times = [r["generation_time"] for r in successful_tests]
        avg_generation_time = sum(generation_times) / len(generation_times) if generation_times else 0
        
        # Quality statistics
        llm_quality_scores = [r["llm_validation"]["quality_score"] for r in successful_tests]
        avg_llm_quality = sum(llm_quality_scores) / len(llm_quality_scores) if llm_quality_scores else 0
        
        semantic_relevance_scores = [r["semantic_validation"]["relevance_score"] for r in successful_tests]
        avg_semantic_relevance = sum(semantic_relevance_scores) / len(semantic_relevance_scores) if semantic_relevance_scores else 0
        
        suite_results = {
            "total_tests": total_tests,
            "successful_tests": len(successful_tests),
            "failed_tests": len(failed_tests),
            "success_rate": success_rate,
            "performance": {
                "avg_generation_time": avg_generation_time,
                "min_generation_time": min(generation_times) if generation_times else 0,
                "max_generation_time": max(generation_times) if generation_times else 0
            },
            "quality": {
                "avg_llm_quality": avg_llm_quality,
                "avg_semantic_relevance": avg_semantic_relevance
            },
            "test_results": self.test_results
        }
        
        # Print summary
        print(f"\n📊 LLM Itinerary Test Results:")
        print(f"  Total tests: {total_tests}")
        print(f"  Successful: {len(successful_tests)} ({success_rate:.1%})")
        print(f"  Failed: {len(failed_tests)}")
        print(f"  Avg generation time: {avg_generation_time:.2f}s")
        print(f"  Avg LLM quality: {avg_llm_quality:.1%}")
        print(f"  Avg semantic relevance: {avg_semantic_relevance:.1%}")
        
        return suite_results
    
    def save_test_results(self, results: Dict[str, Any]) -> None:
        """
        Save test results to file.
        
        Args:
            results: Test suite results
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = f"llm_itinerary_test_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 LLM test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save test results: {e}")

async def main():
    """Main test runner."""
    test_suite = LLMItineraryTestSuite()
    
    # Run comprehensive tests
    results = await test_suite.run_comprehensive_test()
    
    # Save results
    test_suite.save_test_results(results)
    
    # Success criteria
    success_criteria = {
        "success_rate": results["success_rate"] >= 0.9,  # 90% success rate
        "avg_generation_time": results["performance"]["avg_generation_time"] < 2.0,  # Under 2 seconds
        "avg_llm_quality": results["quality"]["avg_llm_quality"] >= 0.8,  # 80% quality
        "avg_semantic_relevance": results["quality"]["avg_semantic_relevance"] >= 0.3  # 30% relevance
    }
    
    print(f"\n🎯 Success Criteria:")
    for criterion, passed in success_criteria.items():
        status = "✅" if passed else "❌"
        print(f"  {criterion}: {status}")
    
    all_passed = all(success_criteria.values())
    
    if all_passed:
        print(f"\n🎉 All LLM itinerary tests PASSED! System is ready for production.")
    else:
        print(f"\n⚠️ Some LLM tests FAILED! System needs improvement.")
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
