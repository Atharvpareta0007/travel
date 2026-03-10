"""
V13.0 Experience Injection
Optimized experience injection with pre-filtering.
"""

from typing import Dict, List, Any
from services.experience_registry_v10 import global_experience_registry

def filter_available_experiences(experiences: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Filter experiences to only include available ones.
    
    Args:
        experiences: List of all experiences
        
    Returns:
        List of available experiences
    """
    print(f"🔍 Filtering {len(experiences)} experiences for availability...")
    
    available_experiences = [
        exp for exp in experiences
        if global_experience_registry.is_experience_available(exp.get("name", ""))
    ]
    
    print(f"  Available experiences: {len(available_experiences)}/{len(experiences)}")
    
    # Show which experiences were filtered out
    filtered_count = len(experiences) - len(available_experiences)
    if filtered_count > 0:
        used_experiences = [
            exp.get("name", "Unknown") 
            for exp in experiences 
            if not global_experience_registry.is_experience_available(exp.get("name", ""))
        ]
        print(f"  Filtered out: {used_experiences}")
    
    return available_experiences

def inject_experiences_optimized(
    days_data: List[Dict[str, Any]], 
    available_experiences: List[Dict[str, Any]], 
    max_per_day: int = 2
) -> int:
    """
    Optimized experience injection with pre-filtered experiences.
    
    Args:
        days_data: List of day data
        available_experiences: Pre-filtered available experiences
        max_per_day: Maximum experiences per day
        
    Returns:
        Total number of experiences injected
    """
    if not available_experiences:
        print("  No available experiences to inject")
        return 0
    
    print(f"🎭 Injecting experiences into {len(days_data)} days...")
    
    injected_count = 0
    used_experiences = set()
    
    for day_data in days_data:
        day_experiences = []
        
        # Select experiences for this day
        for exp in available_experiences[:max_per_day]:
            exp_name = exp.get("name", "")
            
            # Skip if already used in this itinerary
            if exp_name in used_experiences:
                print(f"    ⚠️ Skipping already used experience: {exp_name}")
                continue
            
            # Register and add experience
            if exp_name and global_experience_registry.register_experience({"name": exp_name}, "day_injection"):
                day_experiences.append(exp)
                used_experiences.add(exp_name)
                injected_count += 1
                print(f"    ✅ Injected: {exp_name}")
            else:
                print(f"    ⚠️ Failed to register: {exp_name}")
        
        # Add experiences to day
        if "experiences" not in day_data:
            day_data["experiences"] = []
        day_data["experiences"].extend(day_experiences)
    
    print(f"  Total experiences injected: {injected_count}")
    return injected_count

def optimize_experience_injection(
    days_data: List[Dict[str, Any]], 
    all_experiences: List[Dict[str, Any]], 
    max_per_day: int = 2
) -> int:
    """
    Complete optimized experience injection pipeline.
    
    Args:
        days_data: List of day data
        all_experiences: All available experiences
        max_per_day: Maximum experiences per day
        
    Returns:
        Total number of experiences injected
    """
    print(f"🎭 Starting optimized experience injection...")
    
    # Step 1: Filter available experiences
    available_experiences = filter_available_experiences(all_experiences)
    
    # Step 2: Inject experiences
    injected_count = inject_experiences_optimized(days_data, available_experiences, max_per_day)
    
    print(f"✅ Experience injection complete: {injected_count} experiences added")
    return injected_count

# Global functions for easy import
def inject_experiences_v13(days_data: List[Dict[str, Any]], experiences: List[Dict[str, Any]]) -> int:
    """Inject experiences using V13.0 optimized method."""
    return optimize_experience_injection(days_data, experiences)
