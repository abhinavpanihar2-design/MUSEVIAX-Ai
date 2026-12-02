"""The outfit analysis pipeline."""
from __future__ import annotations

import logging

import cv2
import numpy as np

from .colors import extract_palette
from .coordination import analyze_coordination, score_outfit
from .detectors import ClothingDetector, get_detector
from .errors import AnalysisError
from .style import identify_style

log = logging.getLogger("museviax.ai")
MIN_PIXELS = 500

_face_cascade = None


def _faces(image_bgr: np.ndarray) -> list[tuple[int, int, int, int]]:
    global _face_cascade
    try:
        if _face_cascade is None:
            _face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        found = _face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(max(40, image_bgr.shape[1] // 14),) * 2)
        return sorted([tuple(int(v) for v in f) for f in found], key=lambda f: -f[2] * f[3])
    except Exception as exc:  # face detection is a hint only; never fail the analysis because of it
        log.warning("Face detection unavailable: %s", exc)
        return []


def _estimate_roi(shape, face):
    """Estimated body region (NOT a clothing detection): below the chin if a face is
    found, otherwise the central part of the frame."""
    h, w = shape[:2]
    if face is not None:
        x, y, fw, fh = face
        x0, x1 = max(0, int(x - 1.5 * fw)), min(w, int(x + fw + 1.5 * fw))
        y0, y1 = min(h - 1, int(y + fh * 1.15)), h
        if (y1 - y0) >= 0.2 * h and (x1 - x0) >= 0.15 * w:
            return x0, y0, x1 - x0, y1 - y0
    return int(0.15 * w), int(0.05 * h), int(0.70 * w), int(0.90 * h)


def _foreground_mask(image_bgr: np.ndarray, roi) -> np.ndarray:
    """GrabCut inside the ROI to drop background; falls back to the whole ROI."""
    h, w = image_bgr.shape[:2]
    x, y, rw, rh = roi
    roi_mask = np.zeros((h, w), bool)
    roi_mask[y : y + rh, x : x + rw] = True
    scale = 320.0 / max(h, w) if max(h, w) > 320 else 1.0
    small = cv2.resize(image_bgr, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    sx, sy, sw, sh = (max(1, int(v * scale)) for v in (x, y, rw, rh))
    sw, sh = min(sw, small.shape[1] - sx - 1), min(sh, small.shape[0] - sy - 1)
    if sw < 10 or sh < 10:
        return roi_mask
    try:
        gc = np.zeros(small.shape[:2], np.uint8)
        bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(small, gc, (sx, sy, sw, sh), bgd, fgd, 3, cv2.GC_INIT_WITH_RECT)
        fg = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8)
        fg_full = cv2.resize(fg, (w, h), interpolation=cv2.INTER_NEAREST).astype(bool) & roi_mask
        if fg_full.sum() >= 0.15 * roi_mask.sum():
            return fg_full
    except cv2.error as exc:
        log.warning("GrabCut failed: %s", exc)
    return roi_mask


def _skin_mask(image_bgr: np.ndarray, face) -> np.ndarray | None:
    """Pixels whose chroma matches THIS person's face. Using the face as the reference (instead
    of a generic skin range) avoids deleting beige, tan and cream clothing. Returns None if no face."""
    if face is None:
        return None
    x, y, fw, fh = face
    patch = image_bgr[y + fh // 4 : y + 3 * fh // 4, x + fw // 4 : x + 3 * fw // 4]
    if patch.size == 0:
        return None
    ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
    ref = np.median(cv2.cvtColor(patch, cv2.COLOR_BGR2YCrCb).reshape(-1, 3), axis=0)
    cr, cb = ycrcb[:, :, 1].astype(int), ycrcb[:, :, 2].astype(int)
    return (np.abs(cr - ref[1]) <= 8) & (np.abs(cb - ref[2]) <= 8) & (ycrcb[:, :, 0] > 40)


def _colour_obj(palette_entry: dict) -> dict:
    return {"hex": palette_entry["hex"], "name": palette_entry["name"]}


def _public_palette(palette: list[dict]) -> list[dict]:
    return [
        {"hex": c["hex"], "name": c["name"], "percentage": round(c["share"] * 100, 1), "is_neutral": c["is_neutral"]}
        for c in palette
    ]


def analyze_outfit(image_bgr: np.ndarray, detector: ClothingDetector | None = None) -> dict:
    """Analyse a validated BGR image. Raises AnalysisError when an honest result is impossible."""
    detector = detector or get_detector()
    h, w = image_bgr.shape[:2]
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    warnings: list[str] = []
    detected: list[dict] = []
    categories_supported = bool(detector.supports_categories)

    faces = _faces(image_bgr)
    person_hint = bool(faces)

    if categories_supported:
        try:
            result = detector.detect(image_bgr)
        except Exception as exc:
            log.exception("Detector failed")
            raise AnalysisError(f"The clothing detection model failed to run ({type(exc).__name__}). Please try again.", "detector_failed") from None
        if not result.items:
            raise AnalysisError(
                "No clothing could be detected in this photo. Try a clear, well-lit photo of your outfit.",
                "no_clothing_detected",
            )
        union = np.zeros((h, w), bool)
        grouped: dict[str, dict] = {}
        for item in result.items:
            union |= item.mask
            g = grouped.setdefault(item.category, {"mask": np.zeros((h, w), bool), "labels": [], "conf": []})
            g["mask"] |= item.mask
            g["labels"].append(item.label)
            if item.confidence is not None:
                g["conf"].append(item.confidence)
        palette = extract_palette(rgb[union])
        for category, g in grouped.items():
            sub = extract_palette(rgb[g["mask"]], k=3)
            detected.append(
                {
                    "category": category,
                    "labels": g["labels"],
                    "color": _colour_obj(sub[0]) if sub else None,
                    "confidence": round(sum(g["conf"]) / len(g["conf"]), 3) if g["conf"] else None,
                    "area_percentage": round(100.0 * g["mask"].sum() / (h * w), 1),
                }
            )
    else:
        roi = _estimate_roi(image_bgr.shape, faces[0] if faces else None)
        mask = _foreground_mask(image_bgr, roi)
        skin = _skin_mask(image_bgr, faces[0] if faces else None)
        if skin is not None:
            no_skin = mask & ~skin
            if no_skin.sum() >= 0.35 * mask.sum():
                mask = no_skin
        palette = extract_palette(rgb[mask])
        warnings.append(
            "Clothing categories were not detected because no clothing-detection model is active. "
            "Colours were read from the estimated body area of the photo."
        )
        if not person_hint:
            warnings.append(
                "No face was found, so colours were read from the centre of the photo and may include background."
            )

    if not palette:
        raise AnalysisError(
            "There was not enough clothing area in the photo to read colours from. Stand further back or fill more of the frame with the outfit.",
            "no_outfit_region",
        )

    coord = analyze_coordination(palette)
    category_names = [d["category"] for d in detected] if categories_supported else None
    scored = score_outfit(coord, category_names)
    style = identify_style(palette, coord, category_names)
    strengths, suggestions = _advice(palette, coord, category_names)

    return {
        "score": scored["score"],
        "score_label": scored["score_label"],
        "score_breakdown": scored["breakdown"],
        "style": style,
        "colors": _public_palette(palette),
        "categories_supported": categories_supported,
        "categories": detected,
        "coordination": {
            "type": coord["harmony_type"],
            "label": coord["harmony_label"],
            "explanation": coord["harmony_explanation"],
            "neutral_percentage": round(coord["neutral_share"] * 100, 1),
            "main_colour_count": coord["main_colour_count"],
        },
        "strengths": strengths,
        "suggestions": suggestions,
        "warnings": warnings,
        "detector": detector.describe(),
        "person_detected": person_hint,
        "_internal": {"coord": coord, "palette": palette},  # consumed by the recommender; stripped before output
    }


def _advice(palette, coord, category_names):
    strengths: list[str] = []
    suggestions: list[str] = []
    kind = coord["harmony_type"]

    if coord["harmony_score"] >= 0.85:
        strengths.append(f"Colour harmony: {coord['harmony_explanation']}")
    if coord["main_colour_count"] <= 3:
        strengths.append(f"Controlled palette ({coord['main_colour_count']} main colour{'s' if coord['main_colour_count'] != 1 else ''}) keeps the outfit cohesive.")
    if coord["contrast_score"] >= 0.8:
        strengths.append("Strong light/dark contrast gives the outfit clear definition.")
    if coord["has_neutral"] and coord["has_chromatic"]:
        strengths.append("A neutral base makes the colour accent easy to wear and easy to build on.")
    if category_names:
        have = set(category_names)
        has_top = "Tops" in have or "Dresses" in have
        has_bottom = "Bottoms" in have or "Dresses" in have
        if has_top and has_bottom and "Footwear" in have:
            strengths.append("A complete top-to-toe outfit was detected.")

    if kind in ("clashing", "busy", "contrasting"):
        suggestions.append("Separate competing colours with a neutral piece (black, white, denim or beige) or swap one of them for a neutral.")
    if kind == "muted_multi":
        suggestions.append("Repeat one of your colours in an accessory to tie the palette together.")
    if coord["main_colour_count"] >= 4:
        suggestions.append("Reduce the outfit to about three main colours for a more cohesive look.")
    if coord["contrast_score"] < 0.6 and coord["main_colour_count"] >= 2:
        suggestions.append("Add a lighter or darker piece (e.g. a belt, jacket or shoes) to create contrast.")
    if not coord["has_chromatic"]:
        suggestions.append("The outfit is entirely neutral. A single accent colour (burgundy, olive, camel or sky blue) would add interest.")
    if category_names is not None:
        if "Footwear" not in category_names:
            suggestions.append("No footwear was detected. Footwear in a neutral tone usually completes the look (it may simply be out of frame).")
        if "Accessories" not in category_names and "Outerwear" not in category_names:
            suggestions.append("A belt, bag or layering piece could add finish.")
    if not suggestions:
        suggestions.append("No improvements were flagged by the styling rules for this outfit.")
    return strengths, suggestions
