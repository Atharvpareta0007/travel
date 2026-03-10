"""
V9.6 Experience Manager - Prevents duplicate experiences across itinerary days.
"""

from typing import List, Dict, Set, Optional
import random

class ExperienceManager:
    """Manages experience selection with deduplication across all days."""
    
    def __init__(self):
        self.used_experiences: Set[str] = set()
        self.experience_pool: List[Dict] = []
        self.city_experiences: Dict[str, List[Dict]] = {}
        self.global_used_experiences: Set[str] = set()  # Global across all cities
        self.itinerary_used_experiences: Set[str] = set()  # Global across current itinerary
    
    def load_experiences(self, city: str) -> None:
        """
        Load available experiences for a specific city.
        
        Args:
            city: City name to load experiences for
        """
        # City-specific experience pools
        city_pools = {
            'paris': [
                {'name': 'Seine River Cruise', 'duration': 90, 'type': 'scenic', 'description': 'Romantic cruise along the Seine with city views'},
                {'name': 'Louvre Skip-the-Line Tour', 'duration': 180, 'type': 'cultural', 'description': 'Guided tour of the world-famous museum'},
                {'name': 'Montmartre Walking Tour', 'duration': 120, 'type': 'cultural', 'description': 'Explore the artistic heart of Paris'},
                {'name': 'French Cooking Class', 'duration': 150, 'type': 'food', 'description': 'Learn to make classic French dishes'},
                {'name': 'Versailles Day Trip', 'duration': 240, 'type': 'cultural', 'description': 'Visit the magnificent palace and gardens'},
                {'name': 'Cabaret Show', 'duration': 120, 'type': 'entertainment', 'description': 'Evening entertainment at Moulin Rouge'},
                {'name': 'Wine Tasting Experience', 'duration': 90, 'type': 'food', 'description': 'Sample French wines with expert guidance'},
                {'name': 'Street Food Tour', 'duration': 180, 'type': 'food', 'description': 'Taste Parisian street food specialties'},
                {'name': 'Photography Workshop', 'duration': 120, 'type': 'creative', 'description': 'Capture Paris through your lens'},
                {'name': 'Vintage Shopping Tour', 'duration': 150, 'type': 'shopping', 'description': 'Discover vintage shops and boutiques'}
            ],
            'tokyo': [
                {'name': 'Tsukiji Fish Market Tour', 'duration': 120, 'type': 'food', 'description': 'Early morning tour of the famous fish market'},
                {'name': 'Tea Ceremony Experience', 'duration': 90, 'type': 'cultural', 'description': 'Traditional Japanese tea ceremony'},
                {'name': 'Sushi Making Class', 'duration': 180, 'type': 'food', 'description': 'Learn to make authentic sushi'},
                {'name': 'Mount Fuji Day Trip', 'duration': 480, 'type': 'scenic', 'description': 'Full day trip to Japan\'s iconic mountain'},
                {'name': 'Robot Restaurant Show', 'duration': 90, 'type': 'entertainment', 'description': 'Futuristic dining entertainment'},
                {'name': 'Temple Walking Tour', 'duration': 150, 'type': 'cultural', 'description': 'Visit historic temples in Asakusa'},
                {'name': 'Ramen Workshop', 'duration': 120, 'type': 'food', 'description': 'Learn to make perfect ramen'},
                {'name': 'Anime District Tour', 'duration': 180, 'type': 'cultural', 'description': 'Explore Akihabara anime culture'},
                {'name': 'Onsen Experience', 'duration': 120, 'type': 'relaxation', 'description': 'Traditional Japanese hot springs'},
                {'name': 'Ninja Experience', 'duration': 90, 'type': 'entertainment', 'description': 'Learn ninja skills and techniques'}
            ],
            'new york': [
                {'name': 'Broadway Show', 'duration': 180, 'type': 'entertainment', 'description': 'World-class theater performance'},
                {'name': 'Central Park Bike Tour', 'duration': 120, 'type': 'scenic', 'description': 'Bike tour of the famous park'},
                {'name': 'Food Truck Tour', 'duration': 150, 'type': 'food', 'description': 'Taste NYC\'s best food trucks'},
                {'name': 'Museum Mile Walking Tour', 'duration': 180, 'type': 'cultural', 'description': 'Visit famous museums along 5th Avenue'},
                {'name': 'Helicopter Tour', 'duration': 30, 'type': 'scenic', 'description': 'Aerial view of Manhattan'},
                {'name': 'Brooklyn Bridge Walk', 'duration': 90, 'type': 'scenic', 'description': 'Walk across the iconic bridge'},
                {'name': 'Jazz Club Evening', 'duration': 120, 'type': 'entertainment', 'description': 'Live jazz in historic Greenwich Village'},
                {'name': 'Art Gallery Tour', 'duration': 120, 'type': 'cultural', 'description': 'Contemporary art galleries in Chelsea'},
                {'name': 'Pizza Making Class', 'duration': 90, 'type': 'food', 'description': 'Learn NYC-style pizza making'},
                {'name': 'High Line Park Walk', 'duration': 60, 'type': 'scenic', 'description': 'Elevated park on former railway'}
            ]
        }
        
        # Default generic experiences if city not in pools
        default_experiences = [
            {'name': 'Street Food Walking Tour', 'duration': 120, 'type': 'food', 'description': 'Taste local street food specialties'},
            {'name': 'Sunset River Cruise', 'duration': 90, 'type': 'scenic', 'description': 'Scenic boat ride at sunset'},
            {'name': 'Local Market Visit', 'duration': 60, 'type': 'cultural', 'description': 'Explore local market and culture'},
            {'name': 'Cooking Class', 'duration': 180, 'type': 'food', 'description': 'Learn to make local dishes'},
            {'name': 'Photography Walk', 'duration': 120, 'type': 'creative', 'description': 'Capture city highlights through photography'},
            {'name': 'Historical Walking Tour', 'duration': 150, 'type': 'cultural', 'description': 'Guided tour of historical sites'},
            {'name': 'Nature Hike', 'duration': 120, 'type': 'scenic', 'description': 'Explore nearby natural areas'},
            {'name': 'Art Workshop', 'duration': 120, 'type': 'creative', 'description': 'Create local art with experts'},
            {'name': 'Wine/Beer Tasting', 'duration': 90, 'type': 'food', 'description': 'Sample local beverages'},
            {'name': 'Shopping District Tour', 'duration': 150, 'type': 'shopping', 'description': 'Explore popular shopping areas'}
        ]
        
        city_lower = city.lower()
        self.experience_pool = city_pools.get(city_lower, default_experiences.copy())
        self.city_experiences[city_lower] = self.experience_pool.copy()
        
        print(f"🎭 Loaded {len(self.experience_pool)} experiences for {city}")
    
    def get_next_experience(self, exp_type: Optional[str] = None, duration_max: Optional[int] = None) -> Optional[Dict]:
        """
        Get next unused experience matching criteria.
        Enhanced to prevent duplicates across days.
        
        Args:
            exp_type: Preferred experience type (food, cultural, scenic, etc.)
            duration_max: Maximum duration in minutes
            
        Returns:
            Experience dictionary or None if no suitable experiences available
        """
        available = []
        
        for exp in self.experience_pool:
            exp_name = exp['name']
            
            # Skip if already used globally (across all itineraries)
            if exp_name in self.global_used_experiences:
                print(f"  ⚠️ Skipping {exp_name} - already used globally")
                continue
            
            # Skip if already used in current itinerary
            if exp_name in self.itinerary_used_experiences:
                print(f"  ⚠️ Skipping {exp_name} - already used in current itinerary")
                continue
            
            # Skip if already used today
            if exp_name in self.used_experiences:
                print(f"  ⚠️ Skipping {exp_name} - already used today")
                continue
            
            # Filter by type if specified
            if exp_type and exp['type'] != exp_type:
                continue
            
            # Filter by duration if specified
            if duration_max and exp['duration'] > duration_max:
                continue
            
            available.append(exp)
        
        if not available:
            print(f"🎭 No available experiences for type={exp_type}, duration_max={duration_max}")
            return None
        
        # Sort by priority (if available) or random selection
        if available and 'priority' in available[0]:
            available.sort(key=lambda x: x.get('priority', 0), reverse=True)
            selected = available[0]
        else:
            # Pick random from available (or first if only one)
            if len(available) == 1:
                selected = available[0]
            else:
                selected = random.choice(available)
        
        # Mark as used globally, in current itinerary, and today
        exp_name = selected['name']
        self.global_used_experiences.add(exp_name)
        self.itinerary_used_experiences.add(exp_name)
        self.used_experiences.add(exp_name)
        
        print(f"🎭 Selected experience: {exp_name} ({selected['type']}, {selected['duration']}min)")
        print(f"🎭 Global experiences used: {len(self.global_used_experiences)}")
        print(f"🎭 Current itinerary experiences: {len(self.itinerary_used_experiences)}")
        print(f"🎭 Today's experiences: {len(self.used_experiences)}")
        
        return selected
    
    def get_experience_by_name(self, name: str) -> Optional[Dict]:
        """
        Get specific experience by name.
        
        Args:
            name: Experience name to find
            
        Returns:
            Experience dictionary or None
        """
        for exp in self.experience_pool:
            if exp['name'].lower() == name.lower():
                return exp
        return None
    
    def mark_used(self, experience_name: str) -> None:
        """
        Manually mark an experience as used.
        
        Args:
            experience_name: Name of experience to mark as used
        """
        self.used_experiences.add(experience_name)
        print(f"🎭 Marked experience as used: {experience_name}")
    
    def is_available(self, experience_name: str) -> bool:
        """
        Check if experience is still available.
        
        Args:
            experience_name: Name of experience to check
            
        Returns:
            True if experience is available (not used)
        """
        return experience_name not in self.used_experiences
    
    def get_available_experiences(self, exp_type: Optional[str] = None) -> List[Dict]:
        """
        Get list of all available experiences.
        
        Args:
            exp_type: Filter by experience type
            
        Returns:
            List of available experiences
        """
        available = []
        
        for exp in self.experience_pool:
            if exp['name'] in self.used_experiences:
                continue
            
            if exp_type and exp['type'] != exp_type:
                continue
            
            available.append(exp)
        
        return available
    
    def reset(self) -> None:
        """Reset for new itinerary (keep global registry)."""
        self.used_experiences.clear()
        self.itinerary_used_experiences.clear()
        # Keep global_used_experiences intact for cross-itinerary deduplication
        # Keep global_used_experiences to prevent repeats across itineraries
        print("🎭 Reset experience manager for new itinerary")
        print(f"🎭 Global experience registry: {len(self.global_used_experiences)} experiences used")
    
    def get_stats(self) -> Dict:
        """Get current usage statistics."""
        total_experiences = len(self.experience_pool)
        used_experiences = len(self.used_experiences)
        available_experiences = total_experiences - used_experiences
        
        # Count by type
        type_counts = {}
        for exp in self.experience_pool:
            exp_type = exp['type']
            type_counts[exp_type] = type_counts.get(exp_type, 0) + 1
        
        used_type_counts = {}
        for exp_name in self.used_experiences:
            exp = self.get_experience_by_name(exp_name)
            if exp:
                exp_type = exp['type']
                used_type_counts[exp_type] = used_type_counts.get(exp_type, 0) + 1
        
        return {
            'total_experiences': total_experiences,
            'used_experiences': used_experiences,
            'available_experiences': available_experiences,
            'usage_percentage': (used_experiences / total_experiences * 100) if total_experiences > 0 else 0,
            'type_distribution': type_counts,
            'used_type_distribution': used_type_counts,
            'used_names': list(self.used_experiences)
        }
    
    def suggest_experiences(self, count: int = 3, exp_type: Optional[str] = None) -> List[Dict]:
        """
        Suggest available experiences.
        
        Args:
            count: Number of suggestions to return
            exp_type: Preferred experience type
            
        Returns:
            List of suggested experiences
        """
        available = self.get_available_experiences(exp_type)
        
        # Sort by type diversity and duration
        if exp_type:
            # If type specified, sort by duration
            available.sort(key=lambda x: x['duration'])
        else:
            # Prefer diverse types
            available.sort(key=lambda x: (x['type'], x['duration']))
        
        return available[:count]

# Global instance for use across the pipeline
experience_manager = ExperienceManager()
