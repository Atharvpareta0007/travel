# ═══════════════════════════════════════════════════════════════
# Entity-Locked LLM Wrapper with Inference Context Builder
#
# Flow:
#   1. InferenceContextBuilder assembles all backend data:
#      - Wikipedia extracts (from DB, already enriched offline)
#      - Foursquare tags (hours, features, description)
#      - Curated city knowledge (static, never hallucinated)
#      - Traveler profile (type, interests)
#   2. build_llm_prompt() serializes into a token-efficient prompt
#   3. LLM generates descriptions ONLY (entity-locked)
#   4. Validator rejects any hallucinated POI names
#   5. Price regex strips any cost mentions
#   6. Template fallback applied if LLM response rejected
# ═══════════════════════════════════════════════════════════════

import json
import re
import logging
import requests
from typing import Dict, List, Optional, Set

from engine.inference_context import InferenceContextBuilder, build_llm_prompt

logger = logging.getLogger(__name__)

# ── System prompt: minimal, strict ─────────────────────────────
SYSTEM_PROMPT = (
    "You are a travel copywriter with expert knowledge of world destinations.\n"
    "You will receive a structured schedule with factual context for each place.\n\n"
    "YOUR TASKS:\n"
    "  1. Write 1-2 sentences per activity using the provided FACT/INFO lines.\n"
    "  2. Write one compelling day_summary sentence.\n"
    "  3. Match tone to the TRAVELER profile.\n\n"
    "HARD RULES:\n"
    "  ✗ No invented places. Use EXACT activity names from the schedule.\n"
    "  ✗ No prices, costs, or fees.\n"
    "  ✗ No restaurants not in the schedule.\n"
    "  ✗ Return valid JSON ONLY. Zero markdown.\n"
)

PRICE_PATTERN = re.compile(
    r"(₹[\d,]+|Rs\.?\s*\d|US?\$\d|€\d|£\d|free entry|entry fee|"
    r"costs?\s+\w|per person|per head|\d+\s*rupee)",
    re.IGNORECASE,
)


class EntityLockedLLMWrapper:
    def __init__(
        self,
        ollama_url: str = "http://localhost:11434/api/generate",
        model: str = "llama3.1:8b",
        db_path: Optional[str] = None,
    ):
        self.url      = ollama_url
        self.model    = model
        self._builder = InferenceContextBuilder(db_path=db_path)

    def enhance_day(
        self,
        day: Dict,
        destination: str,
        traveler_type: str,
        interests: List[str],
    ) -> Dict:
        """
        Full pipeline:
        1. Build enriched context from backend data
        2. Serialize into structured LLM prompt
        3. Call LLM with token cap
        4. Validate output (no hallucinated names, no prices)
        5. Apply or fall back to templates
        """
        # ── Step 1: Inference context (all backend knowledge) ──
        context = self._builder.build(day, destination, traveler_type, interests)

        # ── Step 2: Serialize to prompt ────────────────────────
        prompt = build_llm_prompt(context)

        # ── Step 3: LLM call ───────────────────────────────────
        allowed_names = self._allowed_names(day)
        raw = self._call_llm(prompt)

        if raw is None:
            logger.warning(f"LLM call failed for day {day.get('day_number')} — using fallback")
            return self._apply_fallback(day, destination, context)

        # ── Step 4: Validate ───────────────────────────────────
        validated = self._validate(raw, allowed_names)
        if validated is None:
            logger.warning(
                f"LLM response REJECTED (hallucination) for day {day.get('day_number')} — fallback"
            )
            return self._apply_fallback(day, destination, context)

        # ── Step 5: Apply ──────────────────────────────────────
        return self._apply(day, validated, context)

    # ── Helpers ─────────────────────────────────────────────────
    def _allowed_names(self, day: Dict) -> Set[str]:
        names = set()
        for b in day.get("schedule", []):
            n = (b.get("activity_name") or "").strip().lower()
            if n:
                names.add(n)
        return names

    def _call_llm(self, prompt: str) -> Optional[Dict]:
        payload = {
            "model":  self.model,
            "prompt": SYSTEM_PROMPT + "\n\n" + prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.25,
                "num_predict": 450,   # hard token cap per day
                "num_ctx":     2048,
                "top_p":       0.85,
            },
        }
        try:
            r = requests.post(self.url, json=payload, timeout=120)
            r.raise_for_status()
            text = r.json().get("response", "")
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("LLM returned invalid JSON")
            return None
        except Exception as e:
            logger.warning(f"LLM call error: {e}")
            return None

    def _validate(self, data: Dict, allowed: Set[str]) -> Optional[Dict]:
        """
        Anti-hallucination checks:
        1. Every activity key must be in allowed_names (substring OK)
        2. Strip price patterns from descriptions silently
        3. Return None to reject entire response if unknown name found
        """
        activities = data.get("activities", {})
        clean_activities = {}

        for name, info in activities.items():
            name_lower = name.strip().lower()
            # Exact match
            if name_lower in allowed:
                pass
            else:
                # Substring match — LLM may trim long names
                if not any(name_lower in a or a in name_lower for a in allowed):
                    logger.warning(f"  → REJECTED: hallucinated name {name!r}")
                    return None

            # Clean prices from description
            desc = (info or {}).get("description", "")
            if PRICE_PATTERN.search(desc):
                desc = PRICE_PATTERN.sub("", desc).strip()
            clean_activities[name] = {"description": desc, "tip": (info or {}).get("tip", "")}

        data["activities"] = clean_activities
        return data

    def _apply(self, day: Dict, llm_data: Dict, context: Dict) -> Dict:
        """Apply validated LLM output back onto the day schedule."""
        # Set day title/summary from both LLM + context theme
        day["day_summary"] = llm_data.get("day_summary", "")
        day["day_theme"]   = context.get("day_theme", "")
        acts = llm_data.get("activities", {})

        for block in day.get("schedule", []):
            name = (block.get("activity_name") or "").strip()
            # Exact match first, then substring
            match = acts.get(name) or next(
                (v for k, v in acts.items() if k.lower() in name.lower() or name.lower() in k.lower()),
                None,
            )
            if match and isinstance(match, dict):
                block["description"] = match.get("description", "")
                block["tip"]         = match.get("tip", "")

        return day

    def _apply_fallback(self, day: Dict, destination: str, context: Dict) -> Dict:
        """
        Template-based fallback when LLM fails or is rejected.
        Uses Wikipedia summary from context if available — still factual.
        """
        day.setdefault("day_summary", f"A rich day exploring the highlights of {destination}.")
        day["day_theme"] = context.get("day_theme", "")

        # Build a name→wiki lookup from context
        wiki_lookup = {
            act["name"].lower(): act.get("wiki_summary", "")
            for act in context.get("activities", [])
        }
        cat_templates = {
            "monument":   "A significant historical monument reflecting the heritage of {dest}.",
            "museum":     "An engaging museum that brings local history, art and culture to life.",
            "attraction": "One of {dest}'s most iconic attractions, drawing visitors from around the world.",
            "viewpoint":  "A scenic viewpoint offering sweeping panoramic views of {dest} and its surroundings.",
            "cinema":     "A popular entertainment and cultural landmark in the heart of {dest}.",
            "shopping":   "A vibrant shopping hub blending local crafts, markets and branded stores.",
            "garden":     "A peaceful garden offering a welcome respite from the city's energy.",
            "religious":  "A revered religious site of great spiritual and architectural significance.",
            "meal":       "A well-regarded local dining spot serving authentic flavors of {dest}.",
            "general":    "A notable destination that captures the character of {dest}.",
        }
        for block in day.get("schedule", []):
            if block.get("description"):
                continue
            name = (block.get("activity_name") or "").strip()
            # Prefer Wikipedia summary if available
            wiki = wiki_lookup.get(name.lower(), "")
            if wiki and len(wiki) > 40:
                block["description"] = wiki[:200].rstrip(".") + "."
            else:
                cat   = block.get("category", "general")
                tmpl  = cat_templates.get(cat, cat_templates["general"])
                block["description"] = tmpl.format(dest=destination)

        return day
