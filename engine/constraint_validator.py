# ═══════════════════════════════════════════════════════════════
# Constraint Validator — Post-build itinerary validation
# Checks: duplicates, placeholder names, meal presence,
#         anchor rules, minimum blocks, no LLM-invented content
# ═══════════════════════════════════════════════════════════════

from typing import Dict, List, Set
from engine.anchor_enforcer import validate_anchor_rules

PLACEHOLDER_NAMES = {"local restaurant", "tbd", "n/a", "", "unknown"}


def validate_itinerary(
    itinerary: Dict,
    destination: str,
    num_days: int = 0,
) -> List[str]:
    """
    Run all constraint checks on a built itinerary.
    Returns a list of violation strings. Empty list = valid.
    """
    errors: List[str]   = []
    seen_poi_ids: Set[int] = set()
    seen_poi_names: Set[str] = set()
    days = itinerary.get("days", [])
    num_days = num_days or len(days)

    for day in days:
        n        = day.get("day_number", "?")
        schedule = day.get("schedule", [])
        non_meal = [b for b in schedule if not b.get("is_meal")]
        meals    = [b for b in schedule if b.get("is_meal")]

        # ── Minimum activities ─────────────────────────────────
        if len(non_meal) < 3:
            errors.append(f"DAY_{n}_LOW_BLOCKS: only {len(non_meal)} activities (min 3)")

        # ── Meals present ──────────────────────────────────────
        if len(meals) < 2:
            errors.append(f"DAY_{n}_MISSING_MEAL: only {len(meals)} meals (need 2)")

        for block in schedule:
            name = block.get("activity_name", "").strip()
            pid  = block.get("poi_id")

            # ── Placeholder names ───────────────────────────────
            if name.lower() in PLACEHOLDER_NAMES:
                errors.append(f"DAY_{n}_PLACEHOLDER: {name!r}")

            # ── Cross-day POI duplication (by ID) ──────────────
            if pid is not None:
                if pid in seen_poi_ids:
                    errors.append(f"DAY_{n}_DUPE_POI_ID: poi_id={pid} ({name!r})")
                seen_poi_ids.add(pid)

            # ── Cross-day POI duplication (by name) ────────────
            name_key = name.lower()
            if name_key and name_key not in PLACEHOLDER_NAMES:
                if name_key in seen_poi_names:
                    errors.append(f"DAY_{n}_DUPE_POI_NAME: {name!r}")
                seen_poi_names.add(name_key)

    # ── Diversity checks (B2B Spec) ────────────────────────────
    from engine.planner import ROLE_CATEGORIES, DIVERSITY_ROLES

    for day in days:
        n = day.get("day_number", "?")
        schedule = day.get("schedule", [])
        cats = {b.get("category", "") for b in schedule if not b.get("is_meal")}
        
        for role in DIVERSITY_ROLES:
            role_cats = ROLE_CATEGORIES.get(role, set())
            has_role = any(c in role_cats for c in cats)
            if not has_role:
                # Food experience fallback: if no market, check if we have lunch/dinner
                if role == "food_experience":
                    has_meal = any(b.get("is_meal") for b in schedule)
                    if has_meal:
                        continue
                errors.append(f"DAY_{n}_MISSING_DIVERSITY: role {role!r} missing")

    # ── Anchor rules ───────────────────────────────────────────
    anchor_violations = validate_anchor_rules(days, num_days)
    errors.extend(anchor_violations)

    return errors
