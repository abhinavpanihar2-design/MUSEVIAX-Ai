"""Auto-detect the main colour of a product photo (used when the store owner uploads an image)."""
from __future__ import annotations

import cv2
import numpy as np

from .colors import extract_palette


def product_main_colour(image_bgr: np.ndarray) -> dict | None:
    """Return {"hex", "name"} for the dominant non-background colour, or None."""
    h, w = image_bgr.shape[:2]
    crop = image_bgr[int(h * 0.15) : int(h * 0.85), int(w * 0.15) : int(w * 0.85)]
    rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB).reshape(-1, 3)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    background = (hsv[:, 2] > 238) & (hsv[:, 1] < 20)  # near-white studio background
    pixels = rgb[~background] if (~background).sum() >= 0.3 * len(rgb) else rgb
    palette = extract_palette(pixels, k=3)
    if not palette:
        return None
    return {"hex": palette[0]["hex"], "name": palette[0]["name"]}
