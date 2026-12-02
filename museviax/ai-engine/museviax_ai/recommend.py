"""Match store products to an analysed outfit.

Pure function: it receives the analysis and a list of candidate products (already
filtered to in-stock items of ONE store by the backend) and returns a ranked list
with a plain-language reason for each match. It never invents products.
"""
from __future__ import annotations

from .colors import hex_to_rgb, hue_distance, is_neutral, rgb_to_hsv

MIN_MATCH = 40
MAX_PER_CATEGORY = 3


def _colour_compat(product_hex: str | None, coord: dict, outfit_colours: list[dict]):
    """Return (score 0-1, reason fragment)."""
    if not product_hex:
        return 0.5, None
    h, s, v = rgb_to_hsv(hex_to_rgb(product_hex))
    hues = coord["accent_hues"]
    has_chromatic = coord["has_chromatic"]
    accent_names = [c["name"] for c in outfit_colours if not c["is_neutral"] and c["share"] >= 0.08]
    accent_txt = " and ".join(accent_names[:2]) or "your outfit"

    if is_neutral(h, s, v):
        if has_chromatic:
            return 0.78, f"a neutral that keeps {accent_txt} as the focus"
        return 0.62, "another neutral that blends with your all-neutral outfit"

    # Chromatic product
    if not has_chromatic:
        score = 0.82 if s < 0.7 else 0.62
        return score, "a colour accent that would lift your all-neutral outfit"
    d = min(hue_distance(h, oh) for oh in hues)
    if d <= 30:
        score, why = 0.9, f"a tone in the same colour family as {accent_txt}"
    elif abs(d - 180) <= 25 or any(abs(hue_distance(h, oh) - 180) <= 25 for oh in hues):
        score, why = 0.85, f"a complementary colour to {accent_txt}"
    elif any(100 <= hue_distance(h, oh) <= 155 for oh in hues):
        score, why = 0.6, f"a contrasting colour to {accent_txt}"
    else:
        score, why = 0.25, f"a colour that is likely to compete with {accent_txt}"
    if len(hues) >= 2 and score > 0.3:
        score *= 0.7
        why += " (your outfit already has several colours)"
    return score, why


def _category_score(category: str, detected: list[str] | None):
    if detected is None:
        return 0.7, None
    have = set(detected)
    covered_top = "Tops" in have or "Dresses" in have
    covered_bottom = "Bottoms" in have or "Dresses" in have
    if category == "Footwear":
        return (0.4, None) if "Footwear" in have else (1.0, "your photo shows no footwear")
    if category in ("Accessories", "Outerwear"):
        return (0.9, "it adds a finishing layer") if category not in have else (0.5, None)
    if category == "Tops":
        return (0.45, None) if covered_top else (1.0, "your photo shows no top")
    if category == "Bottoms":
        return (0.45, None) if covered_bottom else (1.0, "your photo shows no bottom")
    if category == "Dresses":
        return (0.3, None) if covered_top and covered_bottom else (0.5, None)
    return 0.6, None


def recommend_products(analysis: dict, candidates: list[dict], limit: int = 6) -> list[dict]:
    internal = analysis["_internal"]
    coord, palette = internal["coord"], internal["palette"]
    detected = [c["category"] for c in analysis["categories"]] if analysis["categories_supported"] else None

    scored = []
    for p in candidates:
        colour_score, colour_why = _colour_compat(p.get("color_hex"), coord, palette)
        cat_score, cat_why = _category_score(p["category"], detected)
        total = round(100 * (0.65 * colour_score + 0.35 * cat_score))
        if total < MIN_MATCH:
            continue
        if colour_why is None:
            reason = f"{p['name']} is in stock, but its colour is not set, so the colour match could not be checked"
            reason += f" ({cat_why})." if cat_why else "."
        else:
            reason = f"{p['name']} is {colour_why}"
            reason += f", and {cat_why}." if cat_why else "."
        scored.append({"product_id": p["id"], "match_score": total, "reason": reason})

    scored.sort(key=lambda r: (-r["match_score"], r["product_id"]))
    by_cat: dict[str, int] = {}
    cat_of = {p["id"]: p["category"] for p in candidates}
    out = []
    for r in scored:
        c = cat_of[r["product_id"]]
        if by_cat.get(c, 0) >= MAX_PER_CATEGORY:
            continue
        by_cat[c] = by_cat.get(c, 0) + 1
        out.append(r)
        if len(out) >= limit:
            break
    return out
