"""
V13.0 Locust Load Test File
Load testing for travel itinerary generation API.
"""

import random
import json
import time
from locust import HttpUser, task, between
from typing import Dict, List, Any

# Test cities for load testing
CITIES = [
    "Paris", "Tokyo", "New York", "London", "Rome",
    "Barcelona", "Bangkok", "Dubai", "Istanbul", "Delhi"
]

# Traveler types
TRAVELER_TYPES = ["solo", "couple", "family", "backpacker", "luxury"]

# Interest combinations
INTEREST_COMBINATIONS = [
    ["culture", "heritage"],
    ["food", "dining"],
    ["nature", "outdoors"],
    ["art", "museums"],
    ["shopping", "nightlife"],
    ["heritage", "history"],
    ["local", "authentic"],
    ["adventure", "activities"]
]

class TravelItineraryUser(HttpUser):
    """
    Simulated user for travel itinerary API load testing.
    """
    
    # Fixed host for local testing
    host = "http://localhost:8000"
    wait_time = between(1, 3)  # Wait 1-3 seconds between requests
    
    def on_start(self):
        """Called when a simulated user starts."""
        print(f"🚀 User starting load test against {self.host}")
    
    @task(3)  # Higher weight for main endpoint
    def generate_itinerary(self):
        """Generate itinerary - main task."""
        # Random test parameters
        city = random.choice(CITIES)
        days = random.randint(1, 5)  # 1-5 days
        traveler_type = random.choice(TRAVELER_TYPES)
        interests = random.choice(INTEREST_COMBINATIONS)
        
        payload = {
            "destination": city,
            "days": days,
            "interests": interests,
            "traveler_type": traveler_type
        }
        
        start_time = time.time()
        
        with self.client.post(
            "/api/v13/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/api/v13/generate-itinerary"
        ) as response:
            end_time = time.time()
            request_time = end_time - start_time
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    
                    # Validate response structure
                    if self._validate_itinerary_response(result, city, days):
                        response.success()
                        print(f"✅ {city} ({days}d) - {request_time:.2f}s")
                    else:
                        response.failure("Invalid response structure")
                        print(f"❌ {city} - Invalid structure")
                        
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
                    print(f"❌ {city} - Invalid JSON")
                    
            else:
                response.failure(f"HTTP {response.status_code}")
                print(f"❌ {city} - HTTP {response.status_code}")
    
    @task(1)  # Lower weight for health check
    def health_check(self):
        """Health check endpoint."""
        with self.client.get("/health", catch_response=True, name="/health") as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
    
    @task(1)  # Lower weight for stats
    def get_stats(self):
        """Get system stats."""
        with self.client.get("/api/v13/stats", catch_response=True, name="/api/v13/stats") as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
    
    def _validate_itinerary_response(self, result: Dict[str, Any], expected_city: str, expected_days: int) -> bool:
        """
        Validate itinerary response structure.
        
        Args:
            result: Response JSON
            expected_city: Expected city name
            expected_days: Expected number of days
            
        Returns:
            True if valid
        """
        if not isinstance(result, dict):
            return False
        
        # Check required fields
        if "destination" not in result or "days" not in result:
            return False
        
        # Check city match
        if result.get("destination") != expected_city:
            return False
        
        # Check days count
        days = result.get("days", [])
        if not isinstance(days, list) or len(days) != expected_days:
            return False
        
        # Check day structure
        for day in days:
            if not isinstance(day, dict) or "activities" not in day:
                return False
            
            activities = day.get("activities", [])
            if not isinstance(activities, list):
                return False
        
        return True

class AdvancedTravelUser(TravelItineraryUser):
    """
    Advanced user with more complex behavior patterns.
    """
    
    wait_time = between(0.5, 2)  # Faster requests
    
    @task(2)
    def generate_complex_itinerary(self):
        """Generate more complex itineraries."""
        # Complex scenarios
        city = random.choice(CITIES)
        days = random.randint(3, 7)  # Longer trips
        traveler_type = random.choice(["family", "couple", "luxury"])
        
        # Multiple interests
        interests = random.sample(INTEREST_COMBINATIONS, k=2)
        interests = list(set([item for sublist in interests for item in sublist]))  # Flatten and deduplicate
        
        payload = {
            "destination": city,
            "days": days,
            "interests": interests[:4],  # Limit to 4 interests
            "traveler_type": traveler_type
        }
        
        with self.client.post(
            "/api/v13/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/api/v13/generate-itinerary-complex"
        ) as response:
            if response.status_code == 200:
                try:
                    result = response.json()
                    if self._validate_itinerary_response(result, city, days):
                        response.success()
                    else:
                        response.failure("Invalid complex response")
                except:
                    response.failure("Complex response parsing failed")
            else:
                response.failure(f"Complex request HTTP {response.status_code}")
    
    @task(1)
    def test_edge_cases(self):
        """Test edge cases and error handling."""
        edge_cases = [
            {"destination": "", "days": 1, "interests": [], "traveler_type": "solo"},  # Empty city
            {"destination": "NonExistentCity", "days": 0, "interests": ["culture"], "traveler_type": "solo"},  # Invalid days
            {"destination": "Paris", "days": 15, "interests": ["culture"], "traveler_type": "solo"},  # Too many days
            {"destination": "Paris", "days": 2, "interests": [], "traveler_type": "invalid_type"},  # Invalid traveler type
        ]
        
        payload = random.choice(edge_cases)
        
        with self.client.post(
            "/api/v13/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/generate-itinerary-edge"
        ) as response:
            # Edge cases should fail gracefully
            if response.status_code in [400, 422]:
                response.success()  # Expected failure
            elif response.status_code == 200:
                # Unexpected success, but still valid if structure is correct
                try:
                    result = response.json()
                    if isinstance(result, dict):
                        response.success()
                    else:
                        response.failure("Edge case returned invalid structure")
                except:
                    response.failure("Edge case response parsing failed")
            else:
                response.failure(f"Edge case HTTP {response.status_code}")

class StressTestUser(HttpUser):
    """
    High-intensity stress test user.
    """
    
    wait_time = between(0.1, 0.5)  # Very fast requests
    
    @task
    def rapid_itinerary_generation(self):
        """Rapid fire requests for stress testing."""
        city = random.choice(CITIES[:5])  # Focus on top 5 cities
        days = random.randint(1, 3)  # Shorter trips for speed
        
        payload = {
            "destination": city,
            "days": days,
            "interests": ["culture"],  # Simple interests
            "traveler_type": "solo"
        }
        
        with self.client.post(
            "/api/v13/generate-itinerary",
            json=payload,
            catch_response=True,
            name="/generate-itinerary-stress"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Stress test HTTP {response.status_code}")

# User classes for different load testing scenarios
class LightLoadUser(TravelItineraryUser):
    """Light load user - normal behavior."""
    weight = 1

class MediumLoadUser(AdvancedTravelUser):
    """Medium load user - more complex requests."""
    weight = 2

class HeavyLoadUser(StressTestUser):
    """Heavy load user - stress testing."""
    weight = 3

# Configuration for different test scenarios
TEST_SCENARIOS = {
    "light_load": {
        "user_classes": [LightLoadUser],
        "users": 10,
        "spawn_rate": 2,
        "run_time": "5m"
    },
    "medium_load": {
        "user_classes": [LightLoadUser, MediumLoadUser],
        "users": 50,
        "spawn_rate": 5,
        "run_time": "10m"
    },
    "heavy_load": {
        "user_classes": [LightLoadUser, MediumLoadUser, HeavyLoadUser],
        "users": 100,
        "spawn_rate": 10,
        "run_time": "15m"
    },
    "stress_test": {
        "user_classes": [HeavyLoadUser],
        "users": 200,
        "spawn_rate": 20,
        "run_time": "5m"
    }
}

# Custom event listeners for detailed metrics
def on_request_success(request_type, name, response_time, response_length, **kwargs):
    """Called on successful request."""
    # Log successful requests for analysis
    pass

def on_request_failure(request_type, name, response_time, response_length, exception, **kwargs):
    """Called on failed request."""
    # Log failed requests for analysis
    print(f"❌ Request failed: {name} - {exception}")

def on_locust_start(environment):
    """Called when Locust starts."""
    print("🚀 Locust load test starting...")
    print(f"📊 Target: {environment.host}")
    print(f"👥 Users: {environment.parsed_options.num_users}")
    print(f"⚡ Spawn rate: {environment.parsed_options.spawn_rate}")

def on_locust_stop(environment):
    """Called when Locust stops."""
    print("🏁 Locust load test completed")
    print("📊 Check the web interface for detailed results")

# Register event listeners
from locust import events
events.request.add_listener(on_request_success)
events.request.add_listener(on_request_failure)
events.test_start.add_listener(on_locust_start)
events.test_stop.add_listener(on_locust_stop)
