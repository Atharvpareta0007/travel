"""
V10.0 Global Experience Registry
Prevents duplicate experiences across entire itinerary generation.
"""

from typing import Dict, List, Set, Optional
import time

class GlobalExperienceRegistry:
    """
    Global registry to prevent duplicate experiences across all itineraries.
    """
    
    def __init__(self):
        self.global_used_experiences: Set[str] = set()
        self.itinerary_used_experiences: Set[str] = set()
        self.experience_injection_log: List[Dict] = []
        self.registry_start_time = time.time()
    
    def reset_for_new_itinerary(self):
        """Reset for new itinerary while preserving global registry."""
        self.itinerary_used_experiences.clear()
        print(f"🎭 Reset experience registry for new itinerary")
        print(f"🎭 Global experiences used: {len(self.global_used_experiences)}")
    
    def is_experience_available(self, experience_name: str) -> bool:
        """
        Check if experience is available for injection.
        
        Args:
            experience_name: Name of the experience
            
        Returns:
            True if experience can be used, False if already used
        """
        # Check global registry first
        if experience_name in self.global_used_experiences:
            print(f"  ⚠️ Experience '{experience_name}' already used globally")
            return False
        
        # Check current itinerary registry
        if experience_name in self.itinerary_used_experiences:
            print(f"  ⚠️ Experience '{experience_name}' already used in current itinerary")
            return False
        
        return True
    
    def register_experience(self, experience: Dict, context: str = "injection") -> bool:
        """
        Register an experience as used.
        
        Args:
            experience: Experience dictionary
            context: Context where experience was used
            
        Returns:
            True if successfully registered, False if already used
        """
        experience_name = experience.get('name', '')
        
        if not self.is_experience_available(experience_name):
            return False
        
        # Add to both registries
        self.global_used_experiences.add(experience_name)
        self.itinerary_used_experiences.add(experience_name)
        
        # Log the injection
        log_entry = {
            'experience_name': experience_name,
            'context': context,
            'timestamp': time.time(),
            'type': experience.get('type', 'unknown'),
            'duration': experience.get('duration', 0)
        }
        self.experience_injection_log.append(log_entry)
        
        print(f"  ✅ Registered experience: {experience_name} ({experience.get('type', 'unknown')}, {experience.get('duration', 0)}min)")
        print(f"  📊 Global total: {len(self.global_used_experiences)} | Itinerary total: {len(self.itinerary_used_experiences)}")
        
        return True
    
    def get_available_experiences(self, experiences: List[Dict]) -> List[Dict]:
        """
        Filter experiences to only available ones.
        
        Args:
            experiences: List of available experiences
            
        Returns:
            List of experiences that haven't been used
        """
        available = []
        
        for exp in experiences:
            exp_name = exp.get('name', '')
            if self.is_experience_available(exp_name):
                available.append(exp)
            else:
                print(f"  ⚠️ Skipping used experience: {exp_name}")
        
        print(f"📊 Experience availability: {len(available)}/{len(experiences)} available")
        return available
    
    def get_registry_stats(self) -> Dict:
        """
        Get registry statistics.
        
        Returns:
            Registry statistics dictionary
        """
        runtime = time.time() - self.registry_start_time
        
        # Analyze experience types
        type_counts = {}
        for log_entry in self.experience_injection_log:
            exp_type = log_entry.get('type', 'unknown')
            type_counts[exp_type] = type_counts.get(exp_type, 0) + 1
        
        return {
            'global_used_count': len(self.global_used_experiences),
            'itinerary_used_count': len(self.itinerary_used_experiences),
            'total_injections': len(self.experience_injection_log),
            'registry_runtime': runtime,
            'experience_types': type_counts,
            'recent_injections': self.experience_injection_log[-5:]  # Last 5 injections
        }
    
    def export_registry_state(self) -> Dict:
        """
        Export current registry state for persistence.
        
        Returns:
            Registry state dictionary
        """
        return {
            'global_used_experiences': list(self.global_used_experiences),
            'itinerary_used_experiences': list(self.itinerary_used_experiences),
            'injection_log': self.experience_injection_log,
            'export_timestamp': time.time()
        }
    
    def import_registry_state(self, state: Dict):
        """
        Import registry state from persistence.
        
        Args:
            state: Registry state dictionary
        """
        self.global_used_experiences = set(state.get('global_used_experiences', []))
        self.itinerary_used_experiences = set(state.get('itinerary_used_experiences', []))
        self.experience_injection_log = state.get('injection_log', [])
        print(f"🎭 Imported registry state: {len(self.global_used_experiences)} global experiences")

# Global registry instance
global_experience_registry = GlobalExperienceRegistry()

def reset_experience_registry():
    """Reset the global experience registry for new itinerary."""
    global_experience_registry.reset_for_new_itinerary()

def reset_experience_registry_completely():
    """Completely reset the global experience registry (for testing)."""
    global_experience_registry.global_used_experiences.clear()
    global_experience_registry.itinerary_used_experiences.clear()
    global_experience_registry.experience_injection_log.clear()
    print(f"🎭 Completely reset experience registry")

def register_experience(experience: Dict, context: str = "injection") -> bool:
    """
    Register an experience in the global registry.
    
    Args:
        experience: Experience dictionary
        context: Context where experience was used
        
    Returns:
        True if successfully registered
    """
    return global_experience_registry.register_experience(experience, context)

def filter_available_experiences(experiences: List[Dict]) -> List[Dict]:
    """
    Filter experiences to only available ones.
    
    Args:
        experiences: List of available experiences
        
    Returns:
        List of available experiences
    """
    return global_experience_registry.get_available_experiences(experiences)

def get_experience_registry_stats() -> Dict:
    """Get current experience registry statistics."""
    return global_experience_registry.get_registry_stats()
