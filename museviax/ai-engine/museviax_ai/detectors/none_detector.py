from __future__ import annotations

from .base import ClothingDetector, DetectionResult


class NullDetector(ClothingDetector):
    """Used when no clothing-detection model is installed.

    It deliberately detects nothing and says so. The engine then falls back to
    colour-only analysis and tells the customer that categories were not detected.
    """

    name = "colour-only (no clothing model)"
    supports_categories = False

    def __init__(self, reason: str | None = None):
        self.status = "unavailable"
        self.reason = reason or "No clothing detection model is installed."

    def detect(self, image_bgr):  # pragma: no cover - never called when supports_categories is False
        return DetectionResult()
