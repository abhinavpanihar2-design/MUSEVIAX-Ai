"""Interface every clothing detector must implement.

To plug in a better model (a cloud API, a YOLO model, a fashion-specific
segmenter...) create a subclass, return `DetectedItem`s with boolean pixel
masks, and register it in `detectors/__init__.py`. Nothing else changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np

# Canonical categories used across the whole platform (also used for products).
CATEGORIES = ["Tops", "Bottoms", "Dresses", "Outerwear", "Footwear", "Accessories"]


@dataclass
class DetectedItem:
    category: str  # one of CATEGORIES
    label: str  # the model's own label, e.g. "Upper-clothes"
    mask: np.ndarray  # bool array, same height/width as the analysed image
    confidence: float | None = None


@dataclass
class DetectionResult:
    items: list[DetectedItem] = field(default_factory=list)


class ClothingDetector(ABC):
    name = "base"
    supports_categories = False
    status = "ready"  # "ready" | "unavailable"
    reason: str | None = None  # why it is unavailable, if it is

    @abstractmethod
    def detect(self, image_bgr: np.ndarray) -> DetectionResult:
        """Return the clothing items found in the image."""

    def describe(self) -> dict:
        return {
            "name": self.name,
            "supports_categories": self.supports_categories,
            "status": self.status,
            "reason": self.reason,
        }
