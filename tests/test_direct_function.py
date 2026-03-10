#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Testing direct function call...")

try:
    from api.main import generate_v4_itinerary
    print("✅ generate_v4_itinerary import successful")
    
    # Test calling the function directly
    class MockRequest:
        def __init__(self):
            self.destination = "Paris"
            self.days = 2
            self.interests = ["culture", "heritage"]
            self.traveler_type = "solo"
    
    mock_request = MockRequest()
    
    async def test_function():
        result = await generate_v4_itinerary(mock_request)
        print("✅ Function call successful")
        print(f"Result type: {type(result)}")
        return result
    
    asyncio.run(test_function())
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
