"""Colour coordination + transparent scoring.

Every number in the styling score comes from a rule in this file. The rules are
written down in docs/SCORING.md and returned with every analysis so the customer
can see exactly why they got their score.
"""
from __future__ import annotations

from .colors import hue_distance

SIGNIFICANT_SHARE = 0.08  # a colour must cover >= 8% of the outfit to count as a "main" colour

# Maximum points per component. If a component cannot be assessed (e.g. completeness
# without a clothing detector) it is left out and the rest are rescaled to 100.
WEIGHTS = {"harmony": 35, "palette": 25, "contrast": 20, "completeness": 20}


def analyze_coordination(palette: list[dict]) -> dict:
    significant = [c for c in palette if c["share"] >= SIGNIFICANT_SHARE] or palette[:1]
    neutrals = [c for c in significant if c["is_neutral"]]
    chromatic = [c for c in significant if not c["is_neutral"]]
    neutral_share = round(sum(c["share"] for c in palette if c["is_neutral"]), 3)
    hues = [c["h"] for c in chromatic]

    mean_sat = sum(c["s"] for c in chromatic) / len(chromatic) if chromatic else 0.0
    max_dist = 0.0
    for i in range(len(hues)):
        for j in range(i + 1, len(hues)):
            max_dist = max(max_dist, hue_distance(hues[i], hues[j]))

    if not chromatic:
        kind, label, score = "neutral", "Neutral palette", 0.90
        text = "All main colours are neutrals (black, white, grey, beige or navy), which always coordinate."
    elif len(chromatic) == 1:
        if neutrals:
            kind, label, score = "neutral_accent", "Neutral base with one accent colour", 0.95
            text = f"{chromatic[0]['name']} is the only colour accent against a neutral base, a reliably balanced approach."
        else:
            kind, label, score = "single_colour", "Single-colour outfit", 0.88
            text = f"The outfit is built around one colour family ({chromatic[0]['name']})."
    elif max_dist <= 35:
        kind, label, score = "analogous", "Tonal / analogous colours", 0.90
        text = "The colours sit next to each other on the colour wheel, which looks cohesive and intentional."
    elif len(chromatic) == 2 and abs(max_dist - 180) <= 25:
        kind, label, score = "complementary", "Complementary colours", 0.85
        text = f"{chromatic[0]['name']} and {chromatic[1]['name']} are opposite on the colour wheel, a classic high-contrast pairing."
    elif len(chromatic) == 2 and 100 <= max_dist <= 155:
        kind, label, score = "contrasting", "Contrasting colour pair", 0.65
        text = f"{chromatic[0]['name']} and {chromatic[1]['name']} contrast strongly; this can work but needs care."
        if mean_sat < 0.35:
            score += 0.12
    elif len(chromatic) == 2:
        kind, label, score = "clashing", "Colours that may clash", 0.35
        text = (
            f"{chromatic[0]['name']} and {chromatic[1]['name']} are close enough to compete but far enough apart "
            "to look unintentional."
        )
        if mean_sat < 0.35:
            score += 0.2
    else:
        if mean_sat > 0.5:
            kind, label, score = "busy", "Busy multi-colour palette", 0.30
            text = "Three or more saturated colours compete for attention."
        else:
            kind, label, score = "muted_multi", "Muted multi-colour palette", 0.55
            text = "Several colours are in play, but they are muted enough to stay calm."

    # Tonal contrast: difference between the lightest and darkest main colours.
    values = [c["v"] for c in significant]
    diff = max(values) - min(values) if len(values) > 1 else 0.0
    if len(significant) == 1:
        contrast_score, contrast_text = 0.6, "A single dominant tone: simple, but with little light/dark definition."
    else:
        contrast_score = max(0.0, min(1.0, 0.45 + diff * 1.4))
        if diff < 0.15:
            contrast_text = "The main colours are very close in lightness, so the outfit may look flat."
        elif diff < 0.4:
            contrast_text = "A moderate light/dark difference gives the outfit some definition."
        else:
            contrast_text = "A strong light/dark difference gives the outfit clear definition."

    n = len(significant)
    if n <= 3:
        palette_score, palette_text = 1.0, f"{n} main colour{'s' if n != 1 else ''}: a controlled, cohesive palette."
    elif n == 4:
        palette_score, palette_text = 0.7, "4 main colours: starting to get busy."
    else:
        palette_score, palette_text = 0.4, f"{n} main colours: too many competing colours."

    return {
        "harmony_type": kind,
        "harmony_label": label,
        "harmony_score": round(min(score, 1.0), 3),
        "harmony_explanation": text,
        "contrast_score": round(contrast_score, 3),
        "contrast_explanation": contrast_text,
        "palette_score": palette_score,
        "palette_explanation": palette_text,
        "main_colour_count": n,
        "neutral_share": neutral_share,
        "accent_hues": [round(h, 1) for h in hues],
        "has_neutral": bool(neutrals),
        "has_chromatic": bool(chromatic),
        "mean_saturation": round(mean_sat, 3),
        "mean_value": round(sum(values) / len(values), 3),
    }


def completeness(categories: list[str]) -> tuple[float, str]:
    """Only meaningful when a clothing detector reports categories."""
    have = set(categories)
    has_top = "Tops" in have or "Dresses" in have
    has_bottom = "Bottoms" in have or "Dresses" in have
    score = 0.0
    if has_top and has_bottom:
        score += 0.7
    elif has_top or has_bottom:
        score += 0.35
    if "Footwear" in have:
        score += 0.2
    if "Accessories" in have or "Outerwear" in have:
        score += 0.1
    missing = []
    if not has_top:
        missing.append("a top")
    if not has_bottom:
        missing.append("a bottom")
    if "Footwear" not in have:
        missing.append("footwear (it may simply be out of frame)")
    text = "A complete outfit was detected." if not missing else "Not detected in the photo: " + ", ".join(missing) + "."
    return min(score, 1.0), text


def score_outfit(coord: dict, categories: list[str] | None) -> dict:
    """Combine component scores into a 0-100 score. `categories=None` means the
    detector could not assess categories, so completeness is excluded."""
    comps = {
        "harmony": (coord["harmony_score"], coord["harmony_label"] + ". " + coord["harmony_explanation"]),
        "palette": (coord["palette_score"], coord["palette_explanation"]),
        "contrast": (coord["contrast_score"], coord["contrast_explanation"]),
    }
    if categories is not None:
        comps["completeness"] = completeness(categories)

    available = sum(WEIGHTS[k] for k in comps)
    breakdown = []
    total = 0.0
    names = {"harmony": "Colour harmony", "palette": "Palette control", "contrast": "Tonal contrast", "completeness": "Outfit completeness"}
    for key, (value, text) in comps.items():
        max_points = WEIGHTS[key] * 100.0 / available
        points = value * max_points
        total += points
        breakdown.append({"key": key, "label": names[key], "points": round(points, 1), "max_points": round(max_points, 1), "explanation": text})
    if categories is None:
        breakdown.append(
            {
                "key": "completeness",
                "label": "Outfit completeness",
                "points": None,
                "max_points": None,
                "explanation": "Not assessed: no clothing detection model is active, so the score uses the other three rules only.",
            }
        )
    score = int(round(total))
    label = "Excellent" if score >= 85 else "Good" if score >= 70 else "Decent" if score >= 55 else "Needs work"
    return {"score": score, "score_label": label, "breakdown": breakdown}
