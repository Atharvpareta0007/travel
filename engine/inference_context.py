# ═══════════════════════════════════════════════════════════════
# Inference Context Builder
#
# Purpose: Pre-process all available backend data BEFORE the LLM
# sees anything. Produces a structured, token-efficient context
# block so the model generates factual, specific descriptions
# instead of generic filler.
#
# Data sourced entirely from:
#   - Wikipedia summaries  (already in DB after enrichment)
#   - POI tags             (category, themes from Foursquare)
#   - Curated city facts   (static, never hallucinated)
#   - User traveler profile (interests, type)
#
# The LLM receives: refined context + allowed activity list.
# It returns: descriptions only.
# ═══════════════════════════════════════════════════════════════

import json
import sqlite3
import logging
import os
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

# Default DB path — relative to working directory (same as rest of app)
_DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(__file__)), "hospitality_dataset.db")


# ── City-level context (factual, curated) ─────────────────────
CITY_CONTEXT: Dict[str, str] = {
    "jaipur":       "Known as the Pink City, famous for Rajput palaces, vibrant bazaars, and traditional Rajasthani cuisine.",
    "delhi":        "India's capital blending Mughal heritage, colonial architecture, world-class museums, and diverse street food.",
    "new delhi":    "India's capital blending Mughal heritage, colonial architecture, world-class museums, and diverse street food.",
    "mumbai":       "India's financial hub with Art Deco seafronts, Bollywood culture, coastal seafood, and a 24-hour energy.",
    "agra":         "Home to the Taj Mahal, Agra Fort, and Mughal craftsmanship set along the Yamuna river.",
    "udaipur":      "The City of Lakes — romantic palaces, mewar heritage, boat rides on Lake Pichola.",
    "jodhpur":      "The Blue City — Mehrangarh Fort towering over indigo-painted houses and spice markets.",
    "varanasi":     "One of the world's oldest living cities, sacred ghats on the Ganges, silk weaving and philosophy.",
    "goa":          "Beaches, Portuguese colonial churches, cashew feni, and a laid-back coastal lifestyle.",
    "bangalore":    "India's Silicon Valley with craft breweries, startup culture, parks, and outstanding South Indian food.",
    "bengaluru":    "India's Silicon Valley with craft breweries, startup culture, parks, and outstanding South Indian food.",
    "hyderabad":    "Nizam heritage, Charminar, pearl markets, and the world-famous Hyderabadi biryani.",
    "chennai":      "Gateway to South India — Dravidian temples, classical Carnatic music, and coastal cuisine.",
    "kolkata":      "City of Joy — colonial grandeur, literary culture, Durga Puja festivals, and Bengali sweets.",
    "kochi":        "Kerala's port city blending Dutch, Portuguese, and Jewish heritage with backwater culture.",
    "mysore":       "The City of Palaces — Mysore Palace, sandalwood, silk and the grand Dasara festival.",
    "mysuru":       "The City of Palaces — Mysore Palace, sandalwood, silk and the grand Dasara festival.",
    "amritsar":     "Spiritual heart of Sikhism — Golden Temple, Wagah Border, Punjabi cuisine and warmth.",
    "shimla":       "Former British summer capital in the Himalayas, toy train, colonial architecture, apple orchards.",
    "manali":       "Himalayan adventure hub — skiing, trekking, Rohtang Pass and mountain monasteries.",
    "rishikesh":    "Yoga capital of the world — Ganges rafting, ashrams, suspension bridges and spiritual retreats.",
    "haridwar":     "Sacred city on the Ganges, Har Ki Pauri ghat, Kumbh Mela and evening aarti rituals.",
    "pune":         "Maharashtra's cultural heart — Shaniwar Wada, hill forts, IT culture and street cuisine.",
    "ahmedabad":    "Gujarat's largest city — Sabarmati Ashram, pols, world-class kite festival and vegetarian food.",
    "paris":        "The City of Light — Eiffel Tower, Louvre, Montmartre, haute cuisine, and riverside elegance.",
    "london":       "Britain's capital — the Thames, royal palaces, world museums, West End theatre, and global food.",
    "new york":     "The city that never sleeps — Central Park, iconic skyline, Broadway, and unforgettable diversity.",
    "tokyo":        "Ultra-modern city layered with ancient temples, precision culture, and the world's finest food.",
    "dubai":        "Futuristic skyline, desert safaris, gold souks, and luxury experiences in the Arabian Gulf.",
    "singapore":    "City-state of hawker culture, vertical gardens, colonial heritage and cutting-edge architecture.",
    "bangkok":      "Vibrant temples, floating markets, street food paradise and a legendary nightlife scene.",
    "bali":         "Island of the Gods — rice terraces, Hindu temples, surf breaks and wellness retreats.",
    "rome":         "The Eternal City — Colosseum, Vatican, piazzas, gelato and two millennia of living history.",
    "barcelona":    "Gaudí's living canvas — Sagrada Família, Gothic Quarter, tapas, La Boqueria and Barca.",
    "istanbul":     "Where East meets West — Hagia Sophia, bazaars, Bosphorus and Ottoman grandeur.",
    "amsterdam":    "Canals, cycling, world-class museums, tulips, and a liberal, creative spirit.",
    "hong kong":    "Vertical harbor city — Star Ferry, dim sum, Victoria Peak and a spectacular night skyline.",
    "seoul":        "K-pop, ancient palaces, kimchi stews, shopping districts, and cutting-edge tech culture.",
    "sydney":       "Harbour bridge, opera house, Bondi Beach, multicultural food and outdoor lifestyle.",
}

# ── Traveler profile context ────────────────────────────────────
TRAVELER_CONTEXT: Dict[str, str] = {
    "solo":     "a solo traveler looking for independence, local immersion, and off-the-beaten-path experiences",
    "couples":  "a couple seeking romantic spots, scenic walks, and intimate dining experiences",
    "family":   "a family with children who need safe, educational, and fun experiences at a comfortable pace",
    "friends":  "a group of friends who want vibrant culture, great food, and memorable shared experiences",
    "business": "a business traveler with limited time who values efficiency, comfort, and iconic highlights",
    "senior":   "senior travelers who prefer comfortable pacing, cultural depth, and accessible attractions",
    "adventure":"an adventure seeker wanting active outdoor experiences, local challenges, and unique thrills",
    "luxury":   "luxury travelers expecting premium experiences, fine dining, and exclusive access",
}


class InferenceContextBuilder:
    """
    Assembles all available backend data for a day's schedule into
    a tight, structured context block for the LLM.

    Output: a context dict that becomes the LLM's entire knowledge
    base for generating descriptions — no hallucination required.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or _DEFAULT_DB


    def build(
        self,
        day: Dict[str, Any],
        destination: str,
        traveler_type: str,
        interests: List[str],
    ) -> Dict[str, Any]:
        """
        Main entry point. Returns a rich context dict containing:
        - city_context: why this city is special
        - traveler_profile: who the traveler is
        - activities: list of dicts with all known facts per POI
        - day_theme: inferred from categories seen
        """
        city_ctx = CITY_CONTEXT.get(destination.strip().lower(), "")
        traveler_ctx = TRAVELER_CONTEXT.get(traveler_type.strip().lower(),
                       f"a {traveler_type} traveler")
        interest_str = ", ".join(interests) if interests else "general exploration"

        activities = []
        category_counts: Dict[str, int] = {}

        for block in day.get("schedule", []):
            if block.get("is_meal"):
                activities.append(self._meal_context(block))
                continue

            rich = self._poi_context(block)
            activities.append(rich)
            cat = block.get("category", "general")
            category_counts[cat] = category_counts.get(cat, 0) + 1

        # Infer day theme from dominant categories
        day_theme = self._infer_theme(category_counts, interests)

        return {
            "destination":      destination,
            "city_context":     city_ctx,
            "traveler_profile": traveler_ctx,
            "interests":        interest_str,
            "day_number":       day.get("day_number", 1),
            "day_theme":        day_theme,
            "activities":       activities,
        }

    # ── Per-POI context ────────────────────────────────────────
    def _poi_context(self, block: Dict) -> Dict:
        poi_id   = block.get("poi_id")
        name     = block.get("activity_name", "")
        category = block.get("category", "general")
        is_anchor = block.get("is_anchor", False)

        # Pull DB-stored Wikipedia summary + tags
        wiki_summary = ""
        tags_parsed: Dict = {}
        if poi_id is not None:
            wiki_summary, tags_parsed = self._fetch_poi_facts(poi_id)

        # Derive known facts from tags
        known_facts = self._extract_facts_from_tags(tags_parsed, category)

        return {
            "name":         name,
            "category":     category,
            "is_landmark":  is_anchor,
            "wiki_summary": wiki_summary[:300] if wiki_summary else "",
            "known_facts":  known_facts,
            "start_time":   block.get("start_time", ""),
            "duration_min": self._block_duration_min(block),
        }

    def _meal_context(self, block: Dict) -> Dict:
        name    = block.get("activity_name", "")
        cuisine = ""
        notes   = block.get("notes", "")
        if "Cuisine:" in notes:
            cuisine = notes.split("Cuisine:")[-1].strip()
        return {
            "name":         name,
            "category":     "meal",
            "is_landmark":  False,
            "wiki_summary": "",
            "known_facts":  [f"Serves {cuisine} cuisine"] if cuisine else [],
            "start_time":   block.get("start_time", ""),
            "duration_min": 60,
        }

    # ── DB lookup ──────────────────────────────────────────────
    def _fetch_poi_facts(self, poi_id: int):
        """Fetch wikipedia_summary and tags from DB by poi rowid."""
        if poi_id < 0:
            return "", {}   # curated restaurant IDs are negative
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cur  = conn.cursor()
            cur.execute("""
                SELECT wikipedia_summary, tags
                FROM pois WHERE rowid = ?
            """, (poi_id,))
            row = cur.fetchone()
            conn.close()
            if not row:
                return "", {}
            wiki = row["wikipedia_summary"] or ""
            try:
                tags = json.loads(row["tags"] or "{}")
            except Exception:
                tags = {}
            return wiki, tags
        except Exception as e:
            logger.debug(f"DB fetch for poi_id={poi_id}: {e}")
            return "", {}

    # ── Tag fact extraction ───────────────────────────────────
    @staticmethod
    def _extract_facts_from_tags(tags: Dict, category: str) -> List[str]:
        """
        Pull human-readable facts from Foursquare tags dict.
        Returns a list of short fact strings (≤5).
        """
        facts = []
        if not tags:
            return facts

        # Common Foursquare tag fields
        for key in ("opening_hours", "hours"):
            val = tags.get(key)
            if val and isinstance(val, str):
                facts.append(f"Open: {val[:60]}")
                break

        for key in ("description", "short_description", "overview"):
            val = tags.get(key)
            if val and isinstance(val, str) and len(val) > 20:
                facts.append(val[:120])
                break

        for key in ("attribute", "attributes"):
            val = tags.get(key)
            if isinstance(val, list):
                sub = [str(v) for v in val[:3] if v]
                if sub:
                    facts.append("Features: " + ", ".join(sub))
                break
            elif isinstance(val, str) and val:
                facts.append("Features: " + val[:60])

        for key in ("website", "url"):
            val = tags.get(key)
            if val:
                facts.append(f"More info: {val[:60]}")
                break

        return facts[:5]

    # ── Utils ─────────────────────────────────────────────────
    @staticmethod
    def _block_duration_min(block: Dict) -> int:
        try:
            s = block.get("start_time", "08:00")
            e = block.get("end_time",   "09:15")
            sh, sm = map(int, s.split(":"))
            eh, em = map(int, e.split(":"))
            return max((eh * 60 + em) - (sh * 60 + sm), 15)
        except Exception:
            return 75

    @staticmethod
    def _infer_theme(counts: Dict[str, int], interests: List[str]) -> str:
        """Derive a short day theme from category mix and user interests."""
        if not counts:
            return "exploration"
        dominant = max(counts, key=counts.get)
        theme_map = {
            "monument":   "History & Heritage",
            "museum":     "Culture & Learning",
            "viewpoint":  "Scenic Beauty",
            "attraction": "Must-See Highlights",
            "cinema":     "Arts & Entertainment",
            "shopping":   "Markets & Shopping",
            "garden":     "Gardens & Nature",
            "religious":  "Spirituality & Temples",
            "adventure":  "Outdoor Adventure",
        }
        base = theme_map.get(dominant, "City Exploration")
        if interests:
            return f"{base} · {', '.join(interests[:2]).title()}"
        return base


# ── Prompt serializer ─────────────────────────────────────────
def build_llm_prompt(context: Dict[str, Any]) -> str:
    """
    Convert the context dict into a well-structured, token-efficient
    prompt string for the LLM. Target: ≤ 350 tokens total input.
    """
    lines = [
        f"DESTINATION: {context['destination']}",
        f"CITY: {context['city_context']}" if context['city_context'] else "",
        f"TRAVELER: {context['traveler_profile']}",
        f"INTERESTS: {context['interests']}",
        f"DAY {context['day_number']} THEME: {context['day_theme']}",
        "",
        "SCHEDULE (do NOT modify, add, or remove items):",
    ]

    for act in context["activities"]:
        name     = act["name"]
        cat      = act["category"].upper()
        t        = act["start_time"]
        dur      = act["duration_min"]
        landmark = " ★ LANDMARK" if act.get("is_landmark") else ""
        lines.append(f"\n[{t}] {name} ({cat}, {dur}min){landmark}")

        if act["wiki_summary"]:
            lines.append(f"  FACT: {act['wiki_summary']}")
        for fact in act["known_facts"]:
            lines.append(f"  INFO: {fact}")

    lines += [
        "",
        "TASK: For each schedule item, write a 1–2 sentence description.",
        "Also write one sentence as 'day_summary'.",
        "Use the FACT and INFO lines to write specific, accurate content.",
        "Tone should match the TRAVELER profile.",
        "",
        "Return ONLY this JSON (no markdown, no extra keys):",
        '{',
        '  "day_summary": "<one engaging sentence>",',
        '  "activities": {',
        '    "<exact activity name>": {"description": "<1-2 sentences>"},',
        '    ...',
        '  }',
        '}',
    ]

    return "\n".join(line for line in lines if line is not None)
