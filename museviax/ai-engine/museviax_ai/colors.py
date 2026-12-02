"""Colour utilities: palette extraction, naming and neutral classification."""
from __future__ import annotations

import colorsys

import cv2
import numpy as np

NAMED_COLOURS = [
    ("Black", "#111111"), ("Charcoal", "#36393f"), ("Grey", "#808080"), ("Light Grey", "#c8c8c8"),
    ("White", "#f5f5f5"), ("Cream", "#f1e9d2"), ("Beige", "#d6c3a3"), ("Tan", "#b99a6b"),
    ("Camel", "#b78a56"), ("Brown", "#6b4a2f"), ("Khaki", "#b4a46a"), ("Olive", "#5f6b3a"),
    ("Forest Green", "#2f5d3a"), ("Green", "#3f9a55"), ("Sage", "#a3b59a"), ("Teal", "#1f7a7a"),
    ("Light Blue", "#9cc4e4"), ("Sky Blue", "#5aa7e0"), ("Blue", "#2f5fb3"), ("Denim Blue", "#486b9a"),
    ("Navy", "#1c2b4f"), ("Lavender", "#b9a7d9"), ("Purple", "#6b3fa0"), ("Burgundy", "#6d1f2f"),
    ("Red", "#c62828"), ("Coral", "#f06a5a"), ("Pink", "#f2a1b8"), ("Hot Pink", "#e0398b"),
    ("Orange", "#ee7b22"), ("Mustard", "#c9a227"), ("Yellow", "#f2d43d"),
]


def hex_to_rgb(hex_code: str) -> tuple[int, int, int]:
    h = hex_code.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(rgb) -> str:
    r, g, b = (int(round(float(x))) for x in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def rgb_to_hsv(rgb) -> tuple[float, float, float]:
    """Return hue in degrees (0-360), saturation and value in 0-1."""
    r, g, b = (float(x) / 255.0 for x in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360.0, s, v


def _to_lab(rgb_rows: np.ndarray) -> np.ndarray:
    arr = (np.asarray(rgb_rows, dtype=np.float32) / 255.0).reshape(-1, 1, 3)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2LAB).reshape(-1, 3)


_NAMED_LAB = _to_lab(np.array([hex_to_rgb(h) for _, h in NAMED_COLOURS]))


def name_for_rgb(rgb) -> str:
    lab = _to_lab(np.array([rgb]))[0]
    idx = int(np.argmin(np.linalg.norm(_NAMED_LAB - lab, axis=1)))
    return NAMED_COLOURS[idx][0]


def name_for_hex(hex_code: str) -> str:
    return name_for_rgb(hex_to_rgb(hex_code))


def is_neutral(h: float, s: float, v: float) -> bool:
    """Neutrals coordinate with almost anything: black, white, greys, beige/cream/tan, navy."""
    if v < 0.18 or s < 0.14:
        return True
    if 18 <= h <= 55 and s < 0.38 and v >= 0.45:
        return True
    if 200 <= h <= 250 and v < 0.38:  # navy
        return True
    return False


def hue_distance(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def extract_palette(rgb_pixels: np.ndarray, k: int = 5, max_samples: int = 20000, min_share: float = 0.03) -> list[dict]:
    """K-means in Lab space. Returns colours sorted by share (largest first).

    `rgb_pixels` is an (N, 3) uint8 array. Returns [] if there are too few pixels.
    """
    n = len(rgb_pixels)
    if n < 200:
        return []
    idx = np.linspace(0, n - 1, min(n, max_samples)).astype(int)
    sample = rgb_pixels[idx]
    lab = _to_lab(sample)
    k = max(1, min(k, len(lab)))
    cv2.setRNGSeed(7)  # deterministic output for the same photo
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, labels, centers = cv2.kmeans(lab.astype(np.float32), k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.ravel(), minlength=k)

    merged: list[dict] = []
    order = sorted(range(k), key=lambda i: -counts[i])
    for i in order:
        if counts[i] == 0:
            continue
        for m in merged:
            if np.linalg.norm(m["lab"] - centers[i]) < 14.0:  # perceptually near-identical
                total = m["count"] + counts[i]
                m["lab"] = (m["lab"] * m["count"] + centers[i] * counts[i]) / total
                m["count"] = int(total)
                break
        else:
            merged.append({"lab": centers[i].astype(np.float32).copy(), "count": int(counts[i])})

    total = sum(m["count"] for m in merged)
    kept = [m for m in sorted(merged, key=lambda m: -m["count"]) if m["count"] / total >= min_share]
    kept_total = sum(m["count"] for m in kept) or 1
    palette = []
    for m in kept:
        rgb = cv2.cvtColor(m["lab"].reshape(1, 1, 3).astype(np.float32), cv2.COLOR_LAB2RGB).reshape(3)
        rgb = np.clip(rgb * 255.0, 0, 255).round().astype(int)
        h, s, v = rgb_to_hsv(rgb)
        palette.append(
            {
                "hex": rgb_to_hex(rgb),
                "name": name_for_rgb(rgb),
                "share": round(m["count"] / kept_total, 4),
                "h": round(h, 1),
                "s": round(s, 3),
                "v": round(v, 3),
                "is_neutral": is_neutral(h, s, v),
            }
        )
    return palette
