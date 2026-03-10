#!/usr/bin/env python3

import asyncio
import sys
import os
import time
import requests
import json

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest

async def test_api_connection():
    """Test if API is working correctly."""
    
    print("🔍 Testing API Connection...")
    
    # Test 1: Health check
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ Health check passed")
            print(f"   Response: {response.json()}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False
    
    # Test 2: Direct function call
    try:
        print("\n🧪 Testing direct function call...")
        start_time = time.time()
        
        request = V4GenerateRequest(
            destination="Paris",
            days=2,
            interests=["culture", "heritage"],
            traveler_type="solo"
        )
        
        result = await generate_v4_itinerary(request)
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"✅ Direct function call passed")
        print(f"   Duration: {duration:.2f}s")
        print(f"   Result type: {type(result)}")
        
        if isinstance(result, dict):
            print(f"   Destination: {result.get('destination', 'N/A')}")
            print(f"   Version: {result.get('version', 'N/A')}")
            print(f"   Days: {len(result.get('days', []))}")
        
    except Exception as e:
        print(f"❌ Direct function call error: {e}")
        return False
    
    # Test 3: HTTP API call
    try:
        print("\n🌐 Testing HTTP API call...")
        start_time = time.time()
        
        payload = {
            "destination": "Paris",
            "days": 2,
            "interests": ["culture", "heritage"],
            "traveler_type": "solo"
        }
        
        response = requests.post(
            "http://localhost:8000/api/v13/generate-itinerary",
            json=payload,
            timeout=30
        )
        
        end_time = time.time()
        duration = end_time - start_time
        
        if response.status_code == 200:
            print(f"✅ HTTP API call passed")
            print(f"   Duration: {duration:.2f}s")
            print(f"   Status: {response.status_code}")
            
            result = response.json()
            print(f"   Destination: {result.get('destination', 'N/A')}")
            print(f"   Version: {result.get('version', 'N/A')}")
            print(f"   Days: {len(result.get('days', []))}")
        else:
            print(f"❌ HTTP API call failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ HTTP API call error: {e}")
        return False
    
    print("\n🎉 All API tests passed!")
    return True

if __name__ == "__main__":
    asyncio.run(test_api_connection())
