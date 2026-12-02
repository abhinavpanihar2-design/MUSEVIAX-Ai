"""Museviax AI engine: modular outfit analysis, scoring and product matching."""
from .analysis import analyze_outfit
from .colors import name_for_hex
from .detectors import get_detector
from .errors import AnalysisError, ImageValidationError, MuseviaxAIError
from .imaging import encode_jpeg, validate_image
from .product_colour import product_main_colour
from .recommend import recommend_products

__all__ = [
    "analyze_outfit", "get_detector", "validate_image", "encode_jpeg", "product_main_colour",
    "recommend_products", "name_for_hex", "AnalysisError", "ImageValidationError", "MuseviaxAIError",
]
