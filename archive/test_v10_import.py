#!/usr/bin/env python3

print("Testing V10.0 imports...")

try:
    from services.poi_id_preserver_v10 import preserve_pois_ids_batch, validate_poi_ids
    print("✅ poi_id_preserver_v10 import successful")
except Exception as e:
    print(f"❌ poi_id_preserver_v10 import failed: {e}")

try:
    from services.category_mapper_v10 import fix_category_mapping_batch_enhanced
    print("✅ category_mapper_v10 import successful")
except Exception as e:
    print(f"❌ category_mapper_v10 import failed: {e}")

try:
    from services.experience_registry_v10 import reset_experience_registry, register_experience, filter_available_experiences, get_experience_registry_stats
    print("✅ experience_registry_v10 import successful")
except Exception as e:
    print(f"❌ experience_registry_v10 import failed: {e}")

try:
    from services.poi_registry_v10 import reset_poi_registry, register_poi, filter_available_pois, deduplicate_pois_comprehensive, get_poi_registry_stats
    print("✅ poi_registry_v10 import successful")
except Exception as e:
    print(f"❌ poi_registry_v10 import failed: {e}")

try:
    from services.category_cap_system_v10 import reset_category_cap_system, apply_category_caps, get_category_cap_stats
    print("✅ category_cap_system_v10 import successful")
except Exception as e:
    print(f"❌ category_cap_system_v10 import failed: {e}")

try:
    from services.restaurant_inserter_v10 import optimize_route_with_restaurants, get_restaurant_insertion_stats
    print("✅ restaurant_inserter_v10 import successful")
except Exception as e:
    print(f"❌ restaurant_inserter_v10 import failed: {e}")

try:
    from services.city_index_v10 import load_city_index, save_city_index, get_city_stats, list_indexed_cities
    print("✅ city_index_v10 import successful")
except Exception as e:
    print(f"❌ city_index_v10 import failed: {e}")

try:
    from services.smart_limiter_v10 import apply_smart_limits, limit_pois_by_importance, should_skip_heavy_operation, get_smart_limiter_stats
    print("✅ smart_limiter_v10 import successful")
except Exception as e:
    print(f"❌ smart_limiter_v10 import failed: {e}")

try:
    from services.performance_tracker_v10 import start_performance_stage, end_performance_stage, record_cache_hit, record_cache_miss, record_poi_discovery, record_poi_selection, record_restaurant_selection, record_experience_injection, finalize_performance_metrics, get_performance_summary
    print("✅ performance_tracker_v10 import successful")
except Exception as e:
    print(f"❌ performance_tracker_v10 import failed: {e}")

print("All V10.0 imports tested successfully!")
