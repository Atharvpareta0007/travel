#!/usr/bin/env python3

import asyncio
import sys
import os
import json

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest

async def debug_validation():
    """Debug the validation issue by examining the actual output structure."""
    
    print("🔍 Debugging validation structure...")
    
    # Create request
    request = V4GenerateRequest(
        destination="Paris",
        days=2,
        interests=["culture", "heritage"],
        traveler_type="solo"
    )
    
    # Generate itinerary
    result = await generate_v4_itinerary(request)
    
    print(f"\n📊 Result type: {type(result)}")
    print(f"📊 Result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
    
    if isinstance(result, dict):
        # Check days structure
        days = result.get("days", [])
        print(f"\n📅 Days type: {type(days)}")
        print(f"📅 Days count: {len(days)}")
        
        if isinstance(days, list) and len(days) > 0:
            print(f"\n📅 First day type: {type(days[0])}")
            if isinstance(days[0], dict):
                print(f"📅 First day keys: {list(days[0].keys())}")
                print(f"📅 First day sample: {json.dumps(days[0], indent=2)[:500]}...")
        
        # Check if there are other structures
        for key in result.keys():
            if key not in ["destination", "version", "days", "city"]:
                print(f"\n🔍 Additional field '{key}': {type(result[key])}")
                if isinstance(result[key], (list, dict)):
                    print(f"   Sample: {str(result[key])[:200]}...")
    
    # Test validation normalizer
    from services.validation_normalizer_v13 import normalize_and_validate
    
    print(f"\n🔧 Testing validation normalizer...")
    normalized = normalize_and_validate(result, "Paris")
    
    print(f"\n📊 Normalized type: {type(normalized)}")
    print(f"📊 Normalized keys: {list(normalized.keys()) if isinstance(normalized, dict) else 'Not a dict'}")
    
    if isinstance(normalized, dict):
        norm_days = normalized.get("days", [])
        print(f"\n📅 Normalized days type: {type(norm_days)}")
        print(f"📅 Normalized days count: {len(norm_days)}")
        
        if isinstance(norm_days, list) and len(norm_days) > 0:
            print(f"\n📅 Normalized first day type: {type(norm_days[0])}")
            if isinstance(norm_days[0], dict):
                print(f"📅 Normalized first day keys: {list(norm_days[0].keys())}")
                print(f"📅 Normalized first day sample: {json.dumps(norm_days[0], indent=2)[:500]}...")

if __name__ == "__main__":
    asyncio.run(debug_validation())
