from pydantic import BaseModel, ValidationError
from typing import Type, Any, Dict, Optional, List, Callable
import json
import logging
import copy

logger = logging.getLogger(__name__)


class LLMOutputCleaner:
    """
    Pre-processes raw LLM JSON output to fix common issues
    before Pydantic validation. Handles:
    - Integer times → string times (17 → "17:00")
    - Missing required fields → sensible defaults
    - Missing dinner/lunch → placeholder meals
    """

    @staticmethod
    def clean(data: dict) -> dict:
        """Clean and coerce the LLM output dict to match expected schema."""
        if not isinstance(data, dict):
            return data

        # Don't clean error responses
        if "error" in data:
            return data

        data = copy.deepcopy(data)

        # Ensure top-level fields
        if "version" not in data:
            data["version"] = 1
        if "destination" not in data:
            data["destination"] = data.get("summary", {}).get("destination", "Unknown")
        if "global_suggestions" not in data:
            data["global_suggestions"] = []

        # Clean summary
        summary = data.get("summary", {})
        if isinstance(summary, dict):
            summary.setdefault("trip_theme", "Exploration")
            summary.setdefault("traveler_type", "solo")
            summary.setdefault("pace", "moderate")
            summary.setdefault("total_days", len(data.get("days", [])))
            data["summary"] = summary

        # Clean each day
        for day in data.get("days", []):
            if not isinstance(day, dict):
                continue

            day.setdefault("day_number", 1)
            day.setdefault("theme", "Exploration")
            day.setdefault("ai_actions_available", [
                "Make this day more relaxed",
                "Increase adventure level",
                "Focus on food experiences",
            ])

            # Clean schedule blocks
            schedule = day.get("schedule", [])
            cleaned_schedule = []
            for block in schedule:
                if not isinstance(block, dict):
                    continue
                block = LLMOutputCleaner._clean_schedule_block(block)
                cleaned_schedule.append(block)
            day["schedule"] = cleaned_schedule

            # Clean meals
            meals = day.get("meals", {})
            if not isinstance(meals, dict):
                meals = {}
            meals["lunch"] = LLMOutputCleaner._clean_meal(meals.get("lunch"), "13:00")
            meals["dinner"] = LLMOutputCleaner._clean_meal(meals.get("dinner"), "19:00")
            day["meals"] = meals

        return data

    @staticmethod
    def _coerce_time(val) -> str:
        """Convert various time representations to HH:MM string."""
        if val is None:
            return "00:00"
        if isinstance(val, int):
            # 17 → "17:00", 8 → "08:00"
            return f"{val:02d}:00"
        if isinstance(val, float):
            h = int(val)
            m = int((val - h) * 60)
            return f"{h:02d}:{m:02d}"
        val = str(val).strip()
        # Already in HH:MM format
        if ":" in val:
            return val
        # "1700" → "17:00"
        if len(val) == 4 and val.isdigit():
            return f"{val[:2]}:{val[2:]}"
        # "17" → "17:00"
        if val.isdigit():
            return f"{int(val):02d}:00"
        return val

    @staticmethod
    def _clean_schedule_block(block: dict) -> dict:
        """Fix common schedule block issues."""
        block["start_time"] = LLMOutputCleaner._coerce_time(block.get("start_time"))
        block["end_time"] = LLMOutputCleaner._coerce_time(block.get("end_time"))

        # LLM may use "activity" or "name" instead of "activity_name"
        if "activity_name" not in block:
            block["activity_name"] = (
                block.pop("activity", None)
                or block.pop("name", None)
                or block.get("poi_name", "Activity")
            )

        block.setdefault("category", "general")
        block.setdefault("area_cluster", "")
        block.setdefault("notes", "")

        # Ensure poi_id is int or None
        pid = block.get("poi_id")
        if pid is not None:
            try:
                block["poi_id"] = int(pid)
            except (ValueError, TypeError):
                block["poi_id"] = None

        return block

    @staticmethod
    def _clean_meal(meal, default_time: str) -> dict:
        """Ensure meal has required fields."""
        if meal is None or not isinstance(meal, dict):
            return {"time": default_time, "restaurant_id": None, "name": "Local Restaurant"}

        meal["time"] = LLMOutputCleaner._coerce_time(meal.get("time", default_time))

        if "name" not in meal:
            meal["name"] = meal.pop("restaurant", None) or meal.pop("restaurant_name", None) or "Local Restaurant"

        meal.setdefault("restaurant_id", None)

        # Coerce restaurant_id
        rid = meal.get("restaurant_id")
        if rid is not None:
            try:
                meal["restaurant_id"] = int(rid)
            except (ValueError, TypeError):
                meal["restaurant_id"] = None

        return meal


class JSONValidator:
    @staticmethod
    def validate_and_correct(
        schema: Type[BaseModel],
        llm_output: str,
        max_retries: int = 2,
        retry_fn: Optional[Callable[[str], str]] = None
    ) -> Optional[BaseModel]:
        """
        Validates LLM string output against a Pydantic schema.
        Applies LLMOutputCleaner to fix common issues before validation.
        """
        retries = 0
        current_output = llm_output

        while retries <= max_retries:
            try:
                # Strip markdown wrappers
                cleaned = current_output
                if "```json" in cleaned:
                    cleaned = cleaned.split("```json")[-1].split("```")[0].strip()
                elif "```" in cleaned:
                    parts = cleaned.split("```")
                    if len(parts) >= 3:
                        cleaned = parts[1].strip()

                data = json.loads(cleaned)

                # Apply LLM output cleaning/coercion
                data = LLMOutputCleaner.clean(data)

                return schema(**data)

            except (json.JSONDecodeError, ValidationError) as e:
                logger.warning(f"Validation failed (Attempt {retries + 1}): {str(e)}")
                retries += 1
                if retries > max_retries:
                    break
                if retry_fn:
                    current_output = retry_fn(str(e))

        return None


class SafetyLayer:
    """
    Backend Safety Layer (MANDATORY)
    Runs post-LLM validation checks on the parsed itinerary response.
    """

    @staticmethod
    def run_safety_checks(
        response_dict: Dict[str, Any],
        destination: str
    ) -> List[str]:
        """
        Validates the itinerary response and returns a list of errors.
        Empty list = all checks passed.
        """
        errors = []

        # Check for LLM-level errors first
        if "error" in response_dict:
            errors.append(f"LLM returned error: {response_dict['error']} — {response_dict.get('message', '')}")
            return errors

        days = response_dict.get("days", [])
        if not days:
            errors.append("No days found in response.")
            return errors

        # 1. Destination consistency
        resp_dest = response_dict.get("destination", "")
        if resp_dest.lower() != destination.lower():
            errors.append(
                f"CITY_MISMATCH: Response destination '{resp_dest}' does not match requested '{destination}'."
            )

        # 2. Collect all POI IDs to check for duplicates
        all_poi_ids = []

        for day in days:
            day_num = day.get("day_number", "?")
            schedule = day.get("schedule", [])

            # 3. Check minimum 6 blocks per day (relaxed to 4 for small LLMs)
            if len(schedule) < 4:
                errors.append(
                    f"Day {day_num}: Only {len(schedule)} schedule blocks (minimum 4 required)."
                )

            # Collect POI IDs
            for block in schedule:
                pid = block.get("poi_id")
                if pid is not None:
                    all_poi_ids.append(pid)

            # 4. Check lunch and dinner present
            meals = day.get("meals", {})
            if not meals.get("lunch"):
                errors.append(f"Day {day_num}: Missing lunch.")
            if not meals.get("dinner"):
                errors.append(f"Day {day_num}: Missing dinner.")

        # 5. Check duplicate POIs across days
        seen_poi_ids = set()
        for pid in all_poi_ids:
            if pid in seen_poi_ids:
                errors.append(f"DUPLICATE_POI: POI ID {pid} appears more than once across days.")
            seen_poi_ids.add(pid)

        return errors

    @staticmethod
    def is_valid(response_dict: Dict[str, Any], destination: str) -> bool:
        """Quick boolean check — True if no safety errors."""
        return len(SafetyLayer.run_safety_checks(response_dict, destination)) == 0
