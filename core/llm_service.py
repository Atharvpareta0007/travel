import json
import requests
from typing import Optional, Dict, Any


class LLMService:
    def __init__(self, ollama_url="http://localhost:11434/api/generate", model="llama3.1:8b"):
        self.ollama_url = ollama_url
        self.model = model

    # ─────────────────────────────────────────────────────────────
    # SYSTEM PROMPT (Permanent — compact for 8B models)
    # ─────────────────────────────────────────────────────────────
    SYSTEM_PROMPT = """You are a deterministic B2B Travel Itinerary JSON generator.

RULES:
- Use ONLY provided POIs and restaurants (by their id and name)
- Each day: 08:00–21:00, minimum 6 schedule blocks
- Each day MUST have lunch (~13:00) and dinner (~19:00)
- Never repeat POI ids across days
- All times must be strings like "08:00", "09:30"
- Return STRICT JSON only, no markdown, no commentary

TRAVELER PACING:
- solo: cultural, flexible | couple: scenic, romantic | family: short blocks, experiential | friends: markets, street food, energetic"""

    def build_user_prompt(self, request_data: dict) -> str:
        """Build a compact user prompt to minimize token count."""

        destination = request_data.get("destination", "Unknown")
        mode = request_data.get("mode", "generate")
        trip_profile = request_data.get("trip_profile", {})
        candidate_pois = request_data.get("candidate_pois", [])
        candidate_restaurants = request_data.get("candidate_restaurants", [])
        version = request_data.get("version", 1)
        num_days = trip_profile.get('days', 2)
        traveler_type = trip_profile.get('traveler_type', 'solo')
        pace = trip_profile.get('pace', 'moderate')
        interests = trip_profile.get('interests', [])

        # Compact POI list: just id, name, category
        poi_lines = []
        for p in candidate_pois:
            poi_lines.append(f"  {{\"id\":{p['id']},\"name\":\"{p['name']}\",\"category\":\"{p.get('category','general')}\"}}")
        pois_str = "[\n" + ",\n".join(poi_lines) + "\n]"

        # Compact restaurant list: just id, name
        rest_lines = []
        for r in candidate_restaurants:
            rest_lines.append(f"  {{\"id\":{r['id']},\"name\":\"{r['name']}\"}}")
        rests_str = "[\n" + ",\n".join(rest_lines) + "\n]"

        prompt = f"""Generate a {num_days}-day itinerary for {destination}.
Traveler: {traveler_type}, Pace: {pace}, Interests: {', '.join(interests) if interests else 'general'}

AVAILABLE POIs (use these ids and names):
{pois_str}

AVAILABLE RESTAURANTS (use these ids and names for meals):
{rests_str}

Return this exact JSON structure:
{{"version":{version},"destination":"{destination}","summary":{{"trip_theme":"<theme>","traveler_type":"{traveler_type}","pace":"{pace}","total_days":{num_days}}},"days":[{{"day_number":1,"theme":"<theme>","schedule":[{{"start_time":"08:00","end_time":"09:30","poi_id":<id>,"activity_name":"<name>","category":"<cat>","area_cluster":"","notes":"<note>"}}],"meals":{{"lunch":{{"time":"13:00","restaurant_id":<id>,"name":"<name>"}},"dinner":{{"time":"19:00","restaurant_id":<id>,"name":"<name>"}}}},"ai_actions_available":["Make this day more relaxed","Focus on food","Add adventure"]}}],"global_suggestions":[]}}

IMPORTANT: All start_time and end_time values MUST be strings like "08:00", never integers. Include both lunch AND dinner for every day."""
        return prompt

    def format_itinerary(self, request_dict: dict) -> str:
        """Send the structured request to Ollama and return the raw LLM response."""

        user_prompt = self.build_user_prompt(request_dict)

        payload = {
            "model": self.model,
            "system": self.SYSTEM_PROMPT,
            "prompt": user_prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.25,
                "top_p": 0.9,
                "repeat_penalty": 1.1,
                "num_ctx": 4096,
                "num_predict": 2000,  # Cap output length
            }
        }

        try:
            response = requests.post(self.ollama_url, json=payload, timeout=180)
            response.raise_for_status()
            result = response.json()
            return result.get("response", "")
        except Exception as e:
            return json.dumps({
                "error": "LLM_CONNECTION_ERROR",
                "message": str(e)
            })
