"""
POI Data Integrity Audit Test
Verifies that POI data is preserved throughout the entire pipeline
"""

import json
from services.time_scheduler_v91 import reorder_day
from services.weather_modifier import apply_weather_modifier
from services.prompt_modifier import apply_prompt_modifier
from services.day_allocator_v9 import allocate_pois_across_days
from services.anchor_lock import build_locked_day

def create_test_pois():
    """Create test POIs with full data structure."""
    return [
        {
            "id": "poi_1",
            "name": "Test Temple",
            "lat": 25.3176,
            "lon": 82.9739,
            "category": "temple",
            "authority_score": 85.5,
            "wikipedia_score": 45000,
            "v8_final_score": 189.2,
            "v8_tier": "tier_1",
            "travel_priority": "ICON",
            "normalized_name": "test_temple",
            "tags": {"amenity": "place_of_worship", "religion": "hindu"},
            "is_global_landmark": False,
            "description": "A beautiful test temple"
        },
        {
            "id": "poi_2", 
            "name": "Test Museum",
            "lat": 25.3276,
            "lon": 82.9839,
            "category": "museum",
            "authority_score": 78.2,
            "wikipedia_score": 32000,
            "v8_final_score": 176.9,
            "v8_tier": "tier_2",
            "travel_priority": "MAJOR_ATTRACTION",
            "normalized_name": "test_museum",
            "tags": {"tourism": "museum"},
            "is_global_landmark": False,
            "description": "A fascinating test museum"
        },
        {
            "id": "poi_3",
            "name": "Test Ghat",
            "lat": 25.3076,
            "lon": 82.9639,
            "category": "ghat",
            "authority_score": 72.1,
            "wikipedia_score": 28000,
            "v8_final_score": 174.3,
            "v8_tier": "tier_3",
            "travel_priority": "FILLER",
            "normalized_name": "test_ghat",
            "tags": {"waterway": "riverbank"},
            "is_global_landmark": False,
            "description": "A serene test ghat"
        }
    ]

def verify_poi_integrity(original_pois, processed_pois, stage_name):
    """Verify that all POI data is preserved after processing."""
    print(f"\n🔍 Auditing {stage_name}")
    
    # Check count
    assert len(processed_pois) == len(original_pois), f"POI count mismatch: {len(processed_pois)} vs {len(original_pois)}"
    
    # Create mapping by ID for comparison (since order may change)
    original_by_id = {poi["id"]: poi for poi in original_pois}
    processed_by_id = {poi["id"]: poi for poi in processed_pois}
    
    # Check each POI by ID
    for poi_id in original_by_id:
        assert poi_id in processed_by_id, f"POI {poi_id} missing from processed result"
        
        orig = original_by_id[poi_id]
        proc = processed_by_id[poi_id]
        
        # Core fields must exist
        assert proc.get("name") == orig["name"], f"POI {poi_id}: name mismatch"
        assert proc.get("id") == orig["id"], f"POI {poi_id}: id mismatch"
        assert proc.get("lat") == orig["lat"], f"POI {poi_id}: lat mismatch"
        assert proc.get("lon") == orig["lon"], f"POI {poi_id}: lon mismatch"
        assert proc.get("category") == orig["category"], f"POI {poi_id}: category mismatch"
        
        # Metadata fields should be preserved
        assert proc.get("authority_score") == orig["authority_score"], f"POI {poi_id}: authority_score mismatch"
        assert proc.get("wikipedia_score") == orig["wikipedia_score"], f"POI {poi_id}: wikipedia_score mismatch"
        assert proc.get("v8_tier") == orig["v8_tier"], f"POI {poi_id}: v8_tier mismatch"
        assert proc.get("travel_priority") == orig["travel_priority"], f"POI {poi_id}: travel_priority mismatch"
        assert proc.get("normalized_name") == orig["normalized_name"], f"POI {poi_id}: normalized_name mismatch"
        
        # Tags should be preserved
        assert proc.get("tags") == orig["tags"], f"POI {poi_id}: tags mismatch"
        
        # Description should be preserved
        assert proc.get("description") == orig["description"], f"POI {poi_id}: description mismatch"
    
    print(f"✅ {stage_name}: All {len(original_pois)} POIs data integrity verified")

def test_weather_modifier_integrity():
    """Test weather modifier preserves POI data."""
    pois = create_test_pois()
    weather_data = {"temperature": 35, "rain_probability": 40, "uv_index": 8}
    
    modified = apply_weather_modifier(pois, weather_data)
    verify_poi_integrity(pois, modified, "Weather Modifier")
    
    # Check that weather modifier added its field
    for poi in modified:
        assert "weather_modifier" in poi, "Weather modifier field missing"
        assert isinstance(poi["weather_modifier"], float), "Weather modifier should be float"

def test_prompt_modifier_integrity():
    """Test prompt modifier preserves POI data."""
    pois = create_test_pois()
    prompt = "spiritual romantic sunset"
    
    modified = apply_prompt_modifier(pois, prompt)
    verify_poi_integrity(pois, modified, "Prompt Modifier")
    
    # Check that prompt modifier added its field
    for poi in modified:
        assert "theme_modifier" in poi, "Theme modifier field missing"
        assert isinstance(poi["theme_modifier"], float), "Theme modifier should be float"

def test_time_scheduler_integrity():
    """Test time scheduler preserves POI data."""
    pois = create_test_pois()
    
    reordered = reorder_day(pois, debug=True)
    verify_poi_integrity(pois, reordered, "Time Scheduler")
    
    # Check that time scheduler added its field
    for poi in reordered:
        assert "time_bucket" in poi, "Time bucket field missing"
        assert poi["time_bucket"] in ["morning", "afternoon", "evening", "flex"], f"Invalid time bucket: {poi['time_bucket']}"

def test_day_allocation_integrity():
    """Test day allocator preserves POI data."""
    pois = create_test_pois()
    
    buckets = allocate_pois_across_days(pois, 2)
    total_allocated = sum(len(bucket) for bucket in buckets)
    
    assert total_allocated == len(pois), f"Day allocation count mismatch: {total_allocated} vs {len(pois)}"
    
    # Verify integrity across all buckets
    allocated_pois = []
    for i, bucket in enumerate(buckets):
        if bucket:  # Only verify non-empty buckets
            # Find which original POIs are in this bucket
            bucket_ids = {poi["id"] for poi in bucket}
            original_in_bucket = [poi for poi in pois if poi["id"] in bucket_ids]
            verify_poi_integrity(original_in_bucket, bucket, f"Day Allocation Bucket {i+1}")
        allocated_pois.extend(bucket)
    
    # Check no duplicates
    allocated_ids = [poi["id"] for poi in allocated_pois]
    assert len(allocated_ids) == len(set(allocated_ids)), "Duplicate POIs found in allocation"

def test_anchor_lock_integrity():
    """Test anchor lock preserves POI data."""
    pois = create_test_pois()
    
    locked_day = build_locked_day(
        day_number=1,
        cluster_pois=pois,
        global_pool=pois,
        used_names=set(),
        max_slots=3
    )
    
    verify_poi_integrity(pois[:len(locked_day)], locked_day, "Anchor Lock")

def test_full_pipeline_integrity():
    """Test full pipeline preserves POI data."""
    pois = create_test_pois()
    current_pois = pois.copy()
    
    print("🚀 Testing Full POI Pipeline Integrity")
    print(f"Starting with {len(pois)} POIs")
    
    # Stage 1: Weather Modifier
    weather_data = {"temperature": 38, "rain_probability": 70, "uv_index": 10}
    current_pois = apply_weather_modifier(current_pois, weather_data)
    
    # Stage 2: Prompt Modifier  
    current_pois = apply_prompt_modifier(current_pois, "romantic spiritual")
    
    # Stage 3: Day Allocation
    buckets = allocate_pois_across_days(current_pois, 2)
    
    # Stage 4: Process each day
    for i, bucket in enumerate(buckets):
        # Stage 5: Anchor Lock
        locked = build_locked_day(
            day_number=i+1,
            cluster_pois=bucket,
            global_pool=current_pois,
            used_names=set(),
            max_slots=len(bucket)
        )
        
        # Stage 6: Time Scheduler
        reordered = reorder_day(locked, weather_data=weather_data, user_prompt="romantic")
        
        # Verify final integrity
        verify_poi_integrity(bucket, reordered, f"Full Pipeline Day {i+1}")
    
    print("\n🎉 Full pipeline integrity test PASSED")

def test_edge_cases():
    """Test edge cases for data integrity."""
    print("\n🧪 Testing Edge Cases")
    
    # Empty POI list
    empty_result = reorder_day([])
    assert len(empty_result) == 0, "Empty POI list should remain empty"
    
    # Single POI
    single_poi = create_test_pois()[:1]
    single_result = reorder_day(single_poi)
    verify_poi_integrity(single_poi, single_result, "Single POI")
    
    # POI with missing optional fields
    minimal_poi = {
        "id": "minimal_1",
        "name": "Minimal POI",
        "lat": 25.0,
        "lon": 82.0,
        "category": "attraction"
    }
    
    minimal_result = reorder_day([minimal_poi])
    assert minimal_result[0]["name"] == "Minimal POI", "Minimal POI name should be preserved"
    assert minimal_result[0]["id"] == "minimal_1", "Minimal POI id should be preserved"
    
    print("✅ Edge cases passed")

if __name__ == "__main__":
    print("🔍 POI DATA INTEGRITY AUDIT")
    print("=" * 50)
    
    try:
        test_weather_modifier_integrity()
        test_prompt_modifier_integrity()
        test_time_scheduler_integrity()
        test_day_allocation_integrity()
        test_anchor_lock_integrity()
        test_full_pipeline_integrity()
        test_edge_cases()
        
        print("\n🎉 ALL INTEGRITY TESTS PASSED!")
        print("✅ POI data is preserved throughout the entire pipeline")
        
    except AssertionError as e:
        print(f"\n❌ INTEGRITY TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n💥 UNEXPECTED ERROR: {e}")
        raise
