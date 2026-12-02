"""Detector registry. Add new detectors here."""
from __future__ import annotations

import logging
import os

from .base import CATEGORIES, ClothingDetector, DetectedItem, DetectionResult
from .none_detector import NullDetector

log = logging.getLogger("museviax.ai")
_cache: dict[str, ClothingDetector] = {}


def _load_segformer() -> ClothingDetector:
    from .segformer_detector import SegformerDetector

    return SegformerDetector()


def get_detector(preference: str | None = None) -> ClothingDetector:
    """preference: 'auto' (use a model if installed), 'segformer', or 'none'."""
    preference = (preference or os.getenv("MUSEVIAX_DETECTOR", "auto")).lower()
    if preference in _cache:
        return _cache[preference]

    if preference == "none":
        det: ClothingDetector = NullDetector("Clothing detection is switched off (AI_DETECTOR=none).")
    elif preference in ("auto", "segformer"):
        try:
            det = _load_segformer()
        except ImportError:
            det = NullDetector(
                "Optional packages 'torch' and 'transformers' are not installed. "
                "See docs/AI_ENGINE.md to enable clothing detection."
            )
        except Exception as exc:  # model download / load failure
            log.warning("Could not load segformer detector: %s", exc)
            det = NullDetector(f"The clothing detection model could not be loaded ({type(exc).__name__}).")
    else:
        det = NullDetector(f"Unknown detector '{preference}'.")
    _cache[preference] = det
    return det


__all__ = ["get_detector", "ClothingDetector", "DetectedItem", "DetectionResult", "NullDetector", "CATEGORIES"]
