from typing import List, Dict, Any
from sqlalchemy.orm import Session
from models import POI, Restaurant, Itinerary, DayBlock
from datetime import time, timedelta, datetime
import random

class PlannerService:
    def __init__(self, db: Session):
        self.db = db

    def cluster_pois_by_proximity(self, pois: List[POI], k=3) -> List[List[POI]]:
        """
        Simple deterministic clustering (greedy) based on lat/lon.
        """
        if not pois: return []
        clusters = []
        remaining = list(pois)
        
        while remaining:
            center = remaining.pop(0)
            current_cluster = [center]
            # Find closest items to center
            remaining.sort(key=lambda p: (p.latitude - center.latitude)**2 + (p.longitude - center.longitude)**2)
            
            # Take up to 5 nearby POIs for a day
            to_add = remaining[:5]
            current_cluster.extend(to_add)
            for p in to_add: remaining.remove(p)
            
            clusters.append(current_cluster)
        return clusters

    def create_itinerary(self, city_id: int, num_days: int, traveler_type: str) -> Dict[str, Any]:
        """
        Main deterministic generation logic.
        """
        all_pois = self.db.query(POI).filter(POI.city_id == city_id).order_by(POI.popularity.desc()).all()
        all_restaurants = self.db.query(Restaurant).filter(Restaurant.city_id == city_id).all()
        
        # Pacing rules
        pacing_slots = {
            "solo": 8,
            "friends": 7,
            "couple": 6,
            "family": 5
        }
        slots_per_day = pacing_slots.get(traveler_type, 6)
        
        clusters = self.cluster_pois_by_proximity(all_pois)
        
        itinerary_data = {
            "summary": {"city_id": city_id, "days": num_days, "traveler_type": traveler_type},
            "days": []
        }
        
        for i in range(min(num_days, len(clusters))):
            cluster = clusters[i]
            day_schedule = []
            start_time = datetime.strptime("08:00", "%H:%M")
            
            for idx, poi in enumerate(cluster[:slots_per_day]):
                current_time = start_time + timedelta(hours=idx*1.5)
                day_schedule.append({
                    "time": current_time.strftime("%H:%M"),
                    "poi_id": poi.id,
                    "poi_name": poi.name,
                    "activity": f"Visit {poi.name}"
                })
            
            # Inject Meals
            lunch_res = random.choice(all_restaurants) if all_restaurants else None
            dinner_res = random.choice(all_restaurants) if all_restaurants else None
            
            meals = {
                "lunch": {"time": "13:00", "restaurant": lunch_res.name if lunch_res else "Local Cafe"},
                "dinner": {"time": "20:00", "restaurant": dinner_res.name if dinner_res else "Fine Dining"}
            }
            
            itinerary_data["days"].append({
                "day_number": i + 1,
                "schedule": day_schedule,
                "meals": meals,
                "redesign_options": ["Focus on History", "Outdoor Activities", "Relaxed Pace"]
            })
            
        return itinerary_data

    def redesign_day(self, itinerary_id: int, day_number: int, instruction: str):
        """
        Simulates redesign by swapping POIs or shifting times.
        """
        # In a real app, this would use the LLM block
        day = self.db.query(DayBlock).filter(DayBlock.itinerary_id == itinerary_id, DayBlock.day_number == day_number).first()
        if day:
            day.schedule[0]['activity'] += f" (Redesigned: {instruction})"
            self.db.commit()
        return day
