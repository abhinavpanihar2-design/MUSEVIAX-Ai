"""Rule-based style identification.

This is an honest, *colour-based estimate*: without a fashion-specific model we
cannot recognise silhouettes or fabrics, so the label describes the palette's mood.
"""
from __future__ import annotations


def identify_style(palette: list[dict], coord: dict, category_names: list[str] | None = None) -> dict:
    sig = [c for c in palette if c["share"] >= 0.08] or palette[:1]
    mean_v = coord["mean_value"]
    mean_s = coord["mean_saturation"]
    neutral_share = coord["neutral_share"]
    chromatic = [c for c in sig if not c["is_neutral"]]

    if neutral_share >= 0.8:
        if mean_v < 0.3:
            label, desc = "Dark Minimal", "Mostly black and deep neutrals: sharp, understated and versatile."
        elif mean_v > 0.7:
            label, desc = "Clean Minimal", "Light neutrals dominate: fresh, airy and effortless."
        else:
            label, desc = "Classic Neutral", "Balanced neutrals: timeless and easy to build on."
    elif chromatic and mean_s > 0.6 and any(c["s"] > 0.6 and c["v"] > 0.55 for c in chromatic):
        label, desc = "Bold Statement", "Saturated colour takes the lead: confident and attention-grabbing."
    elif chromatic and all(c["s"] < 0.45 and c["v"] > 0.72 for c in chromatic):
        label, desc = "Soft Pastel", "Light, gentle colours: relaxed and approachable."
    elif chromatic and all(15 <= c["h"] <= 65 or 70 <= c["h"] <= 150 and c["s"] < 0.6 for c in chromatic) and mean_v < 0.75:
        label, desc = "Earthy Natural", "Warm browns, olives and greens: grounded and natural."
    else:
        label, desc = "Contemporary Casual", "A colour-led everyday look with a mix of neutrals and tones."

    if category_names:
        if "Dresses" in category_names:
            desc += " A dress was detected in the photo."
    return {"label": label, "description": desc, "basis": "Estimated from colour only; silhouettes and fabrics are not analysed."}
