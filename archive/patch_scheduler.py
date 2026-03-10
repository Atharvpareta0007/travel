import re

with open("services/scheduler.py", "r", encoding="utf-8") as f:
    text = f.read()

# Chunk 1
old1 = '''    # V5.0 Religious anchor policy based on ratio:
    # - religious_ratio > 0.4: religious anchors allowed normally
    # - else religious anchors require top 15% authority
    religious_ratio = float(valid[0].get("religious_ratio", 0.0)) if valid else 0.0
    allow_religious_anchors_normally = religious_ratio > 0.4

    authority_scores = sorted(
        [(p.get("authority_score") or 0.0) for p in valid],
        reverse=True
    )

    # Hard anchor gate: always from top 10% city authority (V5.1)
    top10_n = max(1, int(math.ceil(len(authority_scores) * 0.10))) if authority_scores else 1
    top10_threshold = authority_scores[top10_n - 1] if authority_scores else 0.0

    # Additional religious gate: top 15% authority when ratio <= 0.4
    top_n = max(1, int(math.ceil(len(authority_scores) * 0.15))) if authority_scores else 1
    top15_threshold = authority_scores[top_n - 1] if authority_scores else 0.0
    anchor_mode = (
        "religious_allowed_normally"
        if allow_religious_anchors_normally
        else "religious_requires_top15_authority"
    )

    _debug("\\n--- V5.0 ANCHOR SELECTION DEBUG ---")
    _debug(f"Religious ratio: {religious_ratio:.2%}")
    _debug(f"Anchor eligibility mode: {anchor_mode}")
    _debug(f"Anchor top-10% threshold: {top10_threshold:.1f}")
    if not allow_religious_anchors_normally:
        _debug(f"Religious anchor threshold (top 15% authority): {top15_threshold:.1f}")'''

new1 = '''    # V4.9 Religious anchor policy based on archetype:
    # - religious_core_city: religious anchors allowed normally
    # - else: religious anchors require top 10% authority
    city_archetype = valid[0].get("city_archetype", "balanced_city") if valid else "balanced_city"
    allow_religious_anchors_normally = (city_archetype == "religious_core_city")

    authority_scores = sorted(
        [(p.get("authority_score") or 0.0) for p in valid],
        reverse=True
    )

    # Hard anchor gate: always from top 10% city authority (V4.9)
    top10_n = max(1, int(math.ceil(len(authority_scores) * 0.10))) if authority_scores else 1
    top10_threshold = authority_scores[top10_n - 1] if authority_scores else 0.0

    anchor_mode = (
        "religious_allowed_normally"
        if allow_religious_anchors_normally
        else "religious_requires_top10_authority"
    )

    _debug("\\n--- V4.9 ANCHOR SELECTION DEBUG ---")
    _debug(f"City Archetype: {city_archetype}")
    _debug(f"Anchor eligibility mode: {anchor_mode}")
    _debug(f"Anchor top-10% threshold: {top10_threshold:.1f}")'''

# Chunk 2
old2 = '''        # V4.8 Heritage Priority Override + V4.9 Adaptive Override
        if is_rel:
            if allow_religious_anchors_normally:
                anchor_reason = "religious_allowed_ratio_gt_40pct"
            elif (p.get("authority_score") or 0.0) < top15_threshold:
                _debug(
                    f"Anchor reject: {name} | reason=religious_not_in_top15_authority "
                    f"| authority={(p.get('authority_score') or 0.0):.1f}"
                )
                continue
            else:
                anchor_reason = "religious_allowed_top15_authority"'''

new2 = '''        # V4.8 Heritage Priority Override + V4.9 Adaptive Override
        if is_rel:
            if allow_religious_anchors_normally:
                anchor_reason = "religious_allowed_archetype"
            elif (p.get("authority_score") or 0.0) < top10_threshold:
                _debug(
                    f"Anchor reject: {name} | reason=religious_not_in_top10_authority "
                    f"| authority={(p.get('authority_score') or 0.0):.1f}"
                )
                continue
            else:
                anchor_reason = "religious_allowed_top10_authority"'''

# Chunk 3
old3 = '''            is_rel = p.get("is_religious", p.get("category") in RELIGIOUS_CATS)
            if is_rel and (not allow_religious_anchors_normally) and (p.get("authority_score") or 0.0) < top15_threshold:
                continue
            if is_rel:
                if allow_religious_anchors_normally:
                    p["_anchor_selection_reason"] = "religious_allowed_ratio_gt_40pct;fallback_pool"
                else:
                    p["_anchor_selection_reason"] = "religious_allowed_top15_authority;fallback_pool"'''

new3 = '''            is_rel = p.get("is_religious", p.get("category") in RELIGIOUS_CATS)
            if is_rel and (not allow_religious_anchors_normally) and (p.get("authority_score") or 0.0) < top10_threshold:
                continue
            if is_rel:
                if allow_religious_anchors_normally:
                    p["_anchor_selection_reason"] = "religious_allowed_archetype;fallback_pool"
                else:
                    p["_anchor_selection_reason"] = "religious_allowed_top10_authority;fallback_pool"'''

# Chunk 4
old4 = '''    # V5.0 Dynamic Daily Religious Cap from ratio
    religious_ratio = float(pois[0].get("religious_ratio", 0.0)) if pois else 0.0
    if religious_ratio < 0.2:
        max_religious = 1
    elif religious_ratio < 0.4:
        max_religious = 2
    else:
        max_religious = 3
    _debug(f"Day {day_number} daily religious cap: {max_religious} (ratio={religious_ratio:.2%})")'''

new4 = '''    # V4.9 Dynamic Daily Religious Cap from Archetype
    city_archetype = pois[0].get("city_archetype", "balanced_city") if pois else "balanced_city"
    if city_archetype == "religious_core_city":
        max_religious = 2
    else:
        max_religious = 1
    _debug(f"Day {day_number} daily religious cap: {max_religious} (archetype={city_archetype})")'''

text = text.replace(old1, new1)
text = text.replace(old2, new2)
text = text.replace(old3, new3)
text = text.replace(old4, new4)

with open("services/scheduler.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Done")
