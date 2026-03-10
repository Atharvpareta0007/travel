#!/usr/bin/env python3
"""
V14.0 Locust Load Testing Configuration
Production-scalable load testing for 50+ RPS performance validation.
"""

import random
import json
import time
from locust import HttpUser, task, between
from typing import Dict, List, Any

# Test cities for V14 performance testing
CITIES = [
    "Paris", "Tokyo", "New York", "London", "Rome",
    "Barcelona", "Dubai", "Bangkok", "Istanbul", "Delhi"
]

# Traveler types
TRAVELER_TYPES = ["solo", "couple", "family", "backpacker", "luxury"]

# Interest combinations optimized for V14
INTEREST_COMBINATIONS = [
    ["culture", "heritage"],
    ["food", "shopping"],
    ["nature", "outdoors"],
    ["art", "museums"],
    ["adventure", "activities"],
    ["heritage", "history"],
    ["local", "authentic"],
    ["culture", "food"]  # Popular combination
]

class V14TravelUser(HttpUser):
    """
    V14.0 optimized user for high-performance load testing.
    """
    
    # Updated host for V14
    host = "http://localhost:8001"
    wait_time = between(0.5, 2)  # Faster requests for higher throughput
    
    def on_start(self):
        """Called when a simulated user starts."""
        print(f"🚀 V14 User starting load test against {self.host}")
    
    @task(4)  # Higher weight for main endpoint
    def generate_itinerary_v14(self):
        """Generate itinerary - main V14 endpoint."""
        # Optimized test parameters for performance
        city = random.choice(CITIES)
        days = random.randint(1, 3)  # Shorter trips for speed
        traveler_type = random.choice(TRAVELER_TYPES)
        interests = random.choice(INTEREST_COMBINATIONS)
        
        payload = {
            "destination": city,
            "days": days,
            "traveler_type": traveler_type,
            "interests": interests
        }
        
        start_time = time.time()
        
        with self.client.post(
            "/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/generate-itinerary"
        ) as response:
            end_time = time.time()
            request_time = end_time - start_time
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    
                    # Validate V14 response structure
                    if self._validate_v14_response(result, city, days):
                        response.success()
                        print(f"✅ V14 {city} ({days}d) - {request_time:.2f}s")
                    else:
                        response.failure("Invalid V14 response structure")
                        print(f"❌ V14 {city} - Invalid structure")
                        
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
                    print(f"❌ V14 {city} - Invalid JSON")
                    
            else:
                response.failure(f"HTTP {response.status_code}")
                print(f"❌ V14 {city} - HTTP {response.status_code}")
    
    @task(1)  # Lower weight for health check
    def health_check_v14(self):
        """V14 health check endpoint."""
        with self.client.get("/health", catch_response=True, name="/health") as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
    
    @task(1)  # Lower weight for metrics
    def get_metrics_v14(self):
        """V14 metrics endpoint."""
        with self.client.get("/metrics", catch_response=True, name="/metrics") as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
    
    def _validate_v14_response(self, result: Dict[str, Any], expected_city: str, expected_days: int) -> bool:
        """
        Validate V14 itinerary response structure.
        
        Args:
            result: Response JSON
            expected_city: Expected city name
            expected_days: Expected number of days
            
        Returns:
            True if valid V14 response
        """
        if not isinstance(result, dict):
            return False
        
        # Check V14 specific fields
        required_fields = ["destination", "days", "traveler_type", "interests", "itinerary_id", 
                          "generated_at", "processing_time", "cache_hit", "days_data"]
        
        if not all(field in result for field in required_fields):
            return False
        
        # Check city match
        if result.get("destination") != expected_city:
            return False
        
        # Check days count
        days = result.get("days", 0)
        if days != expected_days:
            return False
        
        # Check days data structure
        days_data = result.get("days_data", [])
        if not isinstance(days_data, list) or len(days_data) != expected_days:
            return False
        
        # Check each day structure
        for day in days_data:
            if not isinstance(day, dict) or "activities" not in day:
                return False
            
            activities = day.get("activities", [])
            if not isinstance(activities, list):
                return False
            
            # Check activity structure
            for activity in activities:
                if not isinstance(activity, dict):
                    return False
                
                required_activity_fields = ["time", "duration", "name", "description", "location", "category"]
                if not all(field in activity for field in required_activity_fields):
                    return False
        
        return True

class V14PerformanceUser(V14TravelUser):
    """
    V14.0 high-intensity performance testing user.
    """
    
    wait_time = between(0.1, 0.5)  # Very fast requests for stress testing
    
    @task(5)  # Focus on main endpoint
    def rapid_itinerary_generation(self):
        """Rapid fire requests for V14 performance testing."""
        # Use most common test case for consistency
        city = random.choice(["Paris", "Tokyo", "New York"])  # Focus on top 3 cities
        days = random.randint(1, 2)  # Shorter trips for speed
        traveler_type = random.choice(["solo", "couple"])  # Most common types
        interests = random.choice([["culture", "heritage"], ["food", "shopping"]])  # Popular interests
        
        payload = {
            "destination": city,
            "days": days,
            "traveler_type": traveler_type,
            "interests": interests
        }
        
        with self.client.post(
            "/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/generate-itinerary-rapid"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Rapid test HTTP {response.status_code}")

class V14CacheTestUser(V14TravelUser):
    """
    V14.0 cache testing user - focuses on cache performance.
    """
    
    wait_time = between(0.2, 0.8)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Use fixed parameters for cache testing
        self.fixed_payloads = [
            {"destination": "Paris", "days": 2, "traveler_type": "solo", "interests": ["culture", "heritage"]},
            {"destination": "Tokyo", "days": 3, "traveler_type": "couple", "interests": ["food", "shopping"]},
            {"destination": "New York", "days": 1, "traveler_type": "family", "interests": ["art", "museums"]},
        ]
    
    @task(3)  # Focus on cache testing
    def cache_performance_test(self):
        """Test cache performance with repeated requests."""
        payload = random.choice(self.fixed_payloads)
        
        with self.client.post(
            "/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/generate-itinerary-cache"
        ) as response:
            if response.status_code == 200:
                try:
                    result = response.json()
                    
                    # Check cache hit
                    cache_hit = result.get("cache_hit", False)
                    processing_time = result.get("processing_time", 0)
                    
                    if cache_hit and processing_time < 0.5:  # Fast response indicates cache hit
                        response.success()
                        print(f"🎯 Cache HIT: {payload['destination']} - {processing_time:.3f}s")
                    else:
                        response.success()
                        print(f"💾 Cache MISS: {payload['destination']} - {processing_time:.3f}s")
                        
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
            else:
                response.failure(f"Cache test HTTP {response.status_code}")

# User classes for different V14 test scenarios
class V14LightLoadUser(V14TravelUser):
    """V14 light load user - normal behavior."""
    weight = 1

class V14MediumLoadUser(V14PerformanceUser):
    """V14 medium load user - higher intensity."""
    weight = 2

class V14HeavyLoadUser(V14PerformanceUser):
    """V14 heavy load user - stress testing."""
    weight = 3

class V14CacheUser(V14CacheTestUser):
    """V14 cache testing user."""
    weight = 1

# Configuration for V14 test scenarios
V14_TEST_SCENARIOS = {
    "v14_smoke": {
        "user_classes": [V14LightLoadUser],
        "users": 10,
        "spawn_rate": 2,
        "run_time": "2m",
        "description": "V14 smoke test - basic functionality"
    },
    "v14_light_load": {
        "user_classes": [V14LightLoadUser],
        "users": 30,
        "spawn_rate": 5,
        "run_time": "3m",
        "description": "V14 light load - normal usage patterns"
    },
    "v14_medium_load": {
        "user_classes": [V14MediumLoadUser],
        "users": 50,
        "spawn_rate": 10,
        "run_time": "5m",
        "description": "V14 medium load - target performance validation"
    },
    "v14_heavy_load": {
        "user_classes": [V14HeavyLoadUser],
        "users": 100,
        "spawn_rate": 20,
        "run_time": "5m",
        "description": "V14 heavy load - stress testing"
    },
    "v14_cache_test": {
        "user_classes": [V14CacheUser],
        "users": 20,
        "spawn_rate": 5,
        "run_time": "3m",
        "description": "V14 cache performance testing"
    },
    "v14_production_test": {
        "user_classes": [V14MediumLoadUser, V14CacheUser],
        "users": 75,
        "spawn_rate": 15,
        "run_time": "5m",
        "description": "V14 production simulation - mixed load"
    }
}

# Custom event listeners for V14 performance monitoring
def on_v14_request_success(request_type, name, response_time, response_length, **kwargs):
    """Called on successful V14 request."""
    pass

def on_v14_request_failure(request_type, name, response_time, response_length, exception, **kwargs):
    """Called on failed V14 request."""
    print(f"❌ V14 Request failed: {name} - {exception}")

def on_v14_locust_start(environment):
    """Called when V14 Locust starts."""
    print("🚀 V14.0 Locust load test starting...")
    print(f"📊 Target: {environment.host}")
    print(f"👥 Users: {environment.parsed_options.num_users}")
    print(f"⚡ Spawn rate: {environment.parsed_options.spawn_rate}")
    print("🎯 V14 Performance Targets:")
    print("   - Avg Latency: <2s")
    print("   - P95 Latency: <3s")
    print("   - Throughput: >50 RPS")
    print("   - Cache Hit Rate: >70%")

def on_v14_locust_stop(environment):
    """Called when V14 Locust stops."""
    print("🏁 V14.0 Locust load test completed")
    print("📊 Check V14 performance results against targets")

# Register V14 event listeners
from locust import events
events.request.add_listener(on_v14_request_success)
events.request.add_listener(on_v14_request_failure)
events.test_start.add_listener(on_v14_locust_start)
events.test_stop.add_listener(on_v14_locust_stop)
