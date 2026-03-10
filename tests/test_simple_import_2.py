#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Testing simple import...")

try:
    from api.main import V4GenerateRequest
    print("✅ V4GenerateRequest import successful")
    
    # Test creating a request
    request = V4GenerateRequest(
        destination="Paris",
        days=2,
        interests=["culture", "heritage"],
        traveler_type="solo"
    )
    print("✅ V4GenerateRequest created successfully")
    
    # Test accessing methods
    print("Available methods:", [method for method in dir(request) if not method.startswith('_')])
    
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()
