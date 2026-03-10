"""
V13.0 Multi-City LLM Test
Tests LLM itinerary generation across multiple cities.
"""

import asyncio
import sys
import os
import time
import json
from typing import Dict, List, Any
import statistics

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest

class MultiCityLLMTestSuite:
    """
    Multi-city LLM itinerary test suite.
    """
    
    def __init__(self):
        self.test_cities = [
            "Paris", "Tokyo", "New York", "London", "Rome",
            "Barcelona", "Bangkok", "Dubai", "Istanbul", "Delhi"
        ]
        
        self.test_results = []
        self.city_stats = {}
    
    async def test_city_itinerary(self, city: str) -> Dict[str, Any]:
        """
        Test itinerary generation for a single city.
        
        Args:
            city: City name
            
        Returns:
            Test result for the city
        """
        print(f"🌍 Testing LLM itinerary for {city}")
        
        start_time = time.time()
        
        try:
            # Create request with varied interests for each city
            interests = self._get_city_interests(city)
            traveler_type = "solo"
            days = 2
            
            request = V4GenerateRequest(
                destination=city,
                days=days,
                interests=interests,
                traveler_type=traveler_type
            )
            
            # Generate itinerary
            result = await generate_v4_itinerary(request)
            
            generation_time = time.time() - start_time
            
            # Validate result
            validation_result = self._validate_city_itinerary(result, city, days)
            
            # Check LLM output quality
            llm_quality = self._assess_llm_quality(result)
            
            # Check semantic search results
            semantic_results = self._check_semantic_search(result, interests)
            
            # Performance metrics
            performance_ok = generation_time < 2.0
            
            city_result = {
                "city": city,
                "days": days,
                "interests": interests,
                "traveler_type": traveler_type,
                "success": True,
                "generation_time": generation_time,
                "performance_ok": performance_ok,
                "validation": validation_result,
                "llm_quality": llm_quality,
                "semantic_results": semantic_results,
                "result": result
            }
            
            print(f"  ✅ Generated in {generation_time:.2f}s")
            print(f"  📊 Structure: {'✅' if validation_result['valid'] else '❌'}")
            print(f"  🤖 LLM Quality: {llm_quality['score']:.1%}")
            print(f"  🔍 Semantic: {semantic_results['relevance_score']:.1%}")
            
            return city_result
            
        except Exception as e:
            generation_time = time.time() - start_time
            
            city_result = {
                "city": city,
                "success": False,
                "generation_time": generation_time,
                "performance_ok": False,
                "error": str(e),
                "result": None
            }
            
            print(f"  ❌ Failed: {e}")
            return city_result
    
    def _get_city_interests(self, city: str) -> List[str]:
        """
        Get appropriate interests for each city.
        
        Args:
            city: City name
            
        Returns:
            List of interests
        """
        city_interests = {
            "Paris": ["culture", "heritage", "art"],
            "Tokyo": ["food", "culture", "technology"],
            "New York": ["art", "culture", "shopping"],
            "London": ["heritage", "culture", "museums"],
            "Rome": ["heritage", "history", "culture"],
            "Barcelona": ["culture", "architecture", "food"],
            "Bangkok": ["food", "culture", "temples"],
            "Dubai": ["shopping", "modern", "luxury"],
            "Istanbul": ["heritage", "culture", "history"],
            "Delhi": ["heritage", "culture", "food"]
        }
        
        return city_interests.get(city, ["culture", "heritage"])
    
    def _validate_city_itinerary(self, result: Dict[str, Any], expected_city: str, expected_days: int) -> Dict[str, Any]:
        """
        Validate city-specific itinerary structure.
        
        Args:
            result: Itinerary result
            expected_city: Expected city name
            expected_days: Expected number of days
            
        Returns:
            Validation result
        """
        validation = {
            "valid": True,
            "issues": [],
            "details": {}
        }
        
        if not isinstance(result, dict):
            validation["valid"] = False
            validation["issues"].append("Result is not a dictionary")
            return validation
        
        # Basic structure checks
        if result.get("destination") != expected_city:
            validation["valid"] = False
            validation["issues"].append(f"City mismatch: expected {expected_city}, got {result.get('destination')}")
        
        # Check version
        version = result.get("version", "")
        if "v13" not in version:
            validation["valid"] = False
            validation["issues"].append(f"Version mismatch: expected v13.x, got {version}")
        
        # Days structure
        days = result.get("days", [])
        if len(days) != expected_days:
            validation["valid"] = False
            validation["issues"].append(f"Days count mismatch: expected {expected_days}, got {len(days)}")
        
        # Activity validation
        total_activities = 0
        valid_activities = 0
        
        for i, day in enumerate(days):
            if not isinstance(day, dict):
                validation["valid"] = False
                validation["issues"].append(f"Day {i+1} is not a dictionary")
                continue
            
            activities = day.get("activities", [])
            total_activities += len(activities)
            
            for activity in activities:
                if isinstance(activity, dict) and activity.get("name"):
                    valid_activities += 1
                else:
                    validation["issues"].append(f"Invalid activity in day {i+1}")
        
        validation["details"] = {
            "total_activities": total_activities,
            "valid_activities": valid_activities,
            "activities_per_day": total_activities / expected_days if expected_days > 0 else 0
        }
        
        # Check if we have reasonable number of activities
        if total_activities < expected_days * 2:  # At least 2 activities per day
            validation["valid"] = False
            validation["issues"].append(f"Too few activities: {total_activities} for {expected_days} days")
        
        return validation
    
    def _assess_llm_quality(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess LLM output quality.
        
        Args:
            result: Itinerary result
            
        Returns:
            LLM quality assessment
        """
        quality = {
            "score": 0.0,
            "details": {
                "total_activities": 0,
                "well_formatted": 0,
                "good_descriptions": 0,
                "has_timing": 0,
                "has_duration": 0
            }
        }
        
        if not isinstance(result, dict):
            return quality
        
        days = result.get("days", [])
        
        for day in days:
            activities = day.get("activities", [])
            quality["details"]["total_activities"] += len(activities)
            
            for activity in activities:
                if not isinstance(activity, dict):
                    continue
                
                # Check for well-formatted activity
                required_fields = ["name", "description", "location", "category"]
                if all(activity.get(field) for field in required_fields):
                    quality["details"]["well_formatted"] += 1
                
                # Check description quality
                description = activity.get("description", "")
                if len(description) >= 20 and not description.startswith("Visit") and not description.startswith("Explore"):
                    quality["details"]["good_descriptions"] += 1
                
                # Check timing information
                if activity.get("time"):
                    quality["details"]["has_timing"] += 1
                
                if activity.get("duration"):
                    quality["details"]["has_duration"] += 1
        
        # Calculate quality score
        total = quality["details"]["total_activities"]
        if total > 0:
            formatted_ratio = quality["details"]["well_formatted"] / total
            desc_ratio = quality["details"]["good_descriptions"] / total
            timing_ratio = quality["details"]["has_timing"] / total
            duration_ratio = quality["details"]["has_duration"] / total
            
            # Weighted quality score
            quality["score"] = (
                formatted_ratio * 0.4 +
                desc_ratio * 0.3 +
                timing_ratio * 0.15 +
                duration_ratio * 0.15
            )
        
        return quality
    
    def _check_semantic_search(self, result: Dict[str, Any], interests: List[str]) -> Dict[str, Any]:
        """
        Check semantic search quality.
        
        Args:
            result: Itinerary result
            interests: User interests
            
        Returns:
            Semantic search assessment
        """
        semantic = {
            "relevance_score": 0.0,
            "details": {
                "total_pois": 0,
                "relevant_pois": 0,
                "interest_matches": {}
            }
        }
        
        if not isinstance(result, dict):
            return semantic
        
        # Extract POI information
        days = result.get("days", [])
        poi_texts = []
        
        for day in days:
            activities = day.get("activities", [])
            for activity in activities:
                poi_text = f"{activity.get('name', '')} {activity.get('description', '')} {activity.get('category', '')}"
                poi_texts.append(poi_text.lower())
        
        semantic["details"]["total_pois"] = len(poi_texts)
        
        # Interest keywords
        interest_keywords = {
            "culture": ["culture", "museum", "art", "gallery", "heritage", "historic"],
            "heritage": ["heritage", "historic", "monument", "castle", "palace", "church", "temple"],
            "art": ["art", "museum", "gallery", "painting", "sculpture", "exhibition"],
            "food": ["food", "restaurant", "cuisine", "dining", "cafe", "bistro", "market"],
            "shopping": ["shop", "store", "mall", "market", "boutique", "shopping"],
            "nature": ["park", "garden", "nature", "outdoor", "forest", "lake", "beach"],
            "technology": ["technology", "modern", "digital", "innovation", "science"],
            "architecture": ["architecture", "building", "modern", "design", "structure"],
            "temples": ["temple", "shrine", "religious", "spiritual", "worship"],
            "luxury": ["luxury", "premium", "high-end", "exclusive", "upscale"],
            "history": ["history", "historic", "ancient", "medieval", "archaeological"],
            "modern": ["modern", "contemporary", "new", "recent", "current"]
        }
        
        # Check relevance for each interest
        relevant_pois = set()
        
        for interest in interests:
            interest_lower = interest.lower()
            keywords = interest_keywords.get(interest_lower, [interest_lower])
            matches = 0
            
            for i, poi_text in enumerate(poi_texts):
                if any(keyword in poi_text for keyword in keywords):
                    matches += 1
                    relevant_pois.add(i)
            
            semantic["details"]["interest_matches"][interest] = {
                "matches": matches,
                "total_pois": len(poi_texts),
                "match_rate": matches / len(poi_texts) if poi_texts else 0
            }
        
        semantic["details"]["relevant_pois"] = len(relevant_pois)
        
        # Calculate overall relevance score
        if poi_texts:
            semantic["relevance_score"] = len(relevant_pois) / len(poi_texts)
        
        return semantic
    
    async def run_multi_city_tests(self) -> Dict[str, Any]:
        """
        Run tests across all cities.
        
        Returns:
            Multi-city test results
        """
        print("🌍 Starting Multi-City LLM Test Suite...")
        print(f"📊 Testing {len(self.test_cities)} cities")
        
        start_time = time.time()
        
        # Run all city tests
        tasks = []
        for city in self.test_cities:
            task = self.test_city_itinerary(city)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # Process results
        successful_tests = []
        failed_tests = []
        
        for result in results:
            if isinstance(result, Exception):
                failed_tests.append({"city": "Unknown", "error": str(result)})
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
        performance_stats = {
            "avg_time": statistics.mean(generation_times) if generation_times else 0,
            "median_time": statistics.median(generation_times) if generation_times else 0,
            "min_time": min(generation_times) if generation_times else 0,
            "max_time": max(generation_times) if generation_times else 0
        }
        
        # Quality statistics
        llm_scores = [r["llm_quality"]["score"] for r in successful_tests]
        semantic_scores = [r["semantic_results"]["relevance_score"] for r in successful_tests]
        
        quality_stats = {
            "avg_llm_quality": statistics.mean(llm_scores) if llm_scores else 0,
            "avg_semantic_relevance": statistics.mean(semantic_scores) if semantic_scores else 0
        }
        
        # City-specific statistics
        city_performance = {}
        for result in successful_tests:
            city = result["city"]
            city_performance[city] = {
                "generation_time": result["generation_time"],
                "llm_quality": result["llm_quality"]["score"],
                "semantic_relevance": result["semantic_results"]["relevance_score"],
                "activities_count": result["validation"]["details"]["total_activities"]
            }
        
        suite_results = {
            "test_config": {
                "total_cities": len(self.test_cities),
                "cities_tested": self.test_cities,
                "total_time": total_time
            },
            "results": {
                "total_tests": total_tests,
                "successful_tests": len(successful_tests),
                "failed_tests": len(failed_tests),
                "success_rate": success_rate
            },
            "performance": performance_stats,
            "quality": quality_stats,
            "city_performance": city_performance,
            "test_results": self.test_results
        }
        
        # Print summary
        print(f"\n📊 Multi-City LLM Test Results:")
        print(f"  Cities tested: {len(self.test_cities)}")
        print(f"  Successful: {len(successful_tests)}/{total_tests} ({success_rate:.1%})")
        print(f"  Failed: {len(failed_tests)}")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Avg generation time: {performance_stats['avg_time']:.2f}s")
        print(f"  Avg LLM quality: {quality_stats['avg_llm_quality']:.1%}")
        print(f"  Avg semantic relevance: {quality_stats['avg_semantic_relevance']:.1%}")
        
        return suite_results
    
    def save_test_results(self, results: Dict[str, Any]) -> None:
        """
        Save multi-city test results.
        
        Args:
            results: Test suite results
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = f"multi_city_llm_test_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Multi-city test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save test results: {e}")

async def main():
    """Main test runner."""
    test_suite = MultiCityLLMTestSuite()
    
    # Run multi-city tests
    results = await test_suite.run_multi_city_tests()
    
    # Save results
    test_suite.save_test_results(results)
    
    # Success criteria
    success_criteria = {
        "success_rate": results["results"]["success_rate"] >= 0.9,  # 90% success rate
        "avg_generation_time": results["performance"]["avg_time"] < 2.0,  # Under 2 seconds
        "avg_llm_quality": results["quality"]["avg_llm_quality"] >= 0.7,  # 70% quality
        "avg_semantic_relevance": results["quality"]["avg_semantic_relevance"] >= 0.3  # 30% relevance
    }
    
    print(f"\n🎯 Multi-City Success Criteria:")
    for criterion, passed in success_criteria.items():
        status = "✅" if passed else "❌"
        print(f"  {criterion}: {status}")
    
    all_passed = all(success_criteria.values())
    
    if all_passed:
        print(f"\n🎉 Multi-city LLM tests PASSED! System works across all cities.")
    else:
        print(f"\n⚠️ Some multi-city tests FAILED! System needs improvement.")
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
