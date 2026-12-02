"""Image validation and decoding.

Uploaded bytes are never trusted: we decode them with Pillow, check the real
format (not the file extension), enforce size limits, fix EXIF rotation and
return a clean BGR array for OpenCV.
"""
from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .errors import ImageValidationError

Image.MAX_IMAGE_PIXELS = 40_000_000  # decompression-bomb guard
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MIN_SIDE = 200
DEFAULT_MAX_SIDE = 1280

_DECODE_ERRORS = (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError)


def validate_image(data: bytes, max_side: int = DEFAULT_MAX_SIDE, reject_blank: bool = True) -> np.ndarray:
    """Return a BGR uint8 array, or raise ImageValidationError."""
    if not data:
        raise ImageValidationError("The uploaded file is empty.", "empty_file")

    try:
        probe = Image.open(io.BytesIO(data))
        fmt = probe.format
        probe.verify()
    except _DECODE_ERRORS:
        raise ImageValidationError(
            "This file is not a readable image. Please upload a JPG, PNG or WebP photo.",
            "not_an_image",
        ) from None

    if fmt not in ALLOWED_FORMATS:
        raise ImageValidationError(
            f"{fmt or 'This'} images are not supported. Please upload a JPG, PNG or WebP photo.",
            "unsupported_format",
        )

    try:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            rgba = img.convert("RGBA")
            background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            img = Image.alpha_composite(background, rgba)
        img = img.convert("RGB")
    except _DECODE_ERRORS:
        raise ImageValidationError("The image file is damaged and could not be decoded.", "corrupt_image") from None

    width, height = img.size
    if min(width, height) < MIN_SIDE:
        raise ImageValidationError(
            f"The image is too small ({width}x{height}px). Use a photo at least {MIN_SIDE}px on its shortest side.",
            "image_too_small",
        )

    if max(width, height) > max_side:
        scale = max_side / max(width, height)
        img = img.resize((round(width * scale), round(height * scale)), Image.LANCZOS)

    rgb = np.asarray(img)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if reject_blank and float(gray.std()) < 6.0:
        raise ImageValidationError(
            "The image looks blank or almost a single colour, so there is nothing to analyse.",
            "image_blank",
        )
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def encode_jpeg(image_bgr: np.ndarray, quality: int = 88) -> bytes:
    """Re-encode as JPEG (also strips EXIF/metadata and any embedded payloads)."""
    ok, buf = cv2.imencode(".jpg", image_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise ImageValidationError("Could not process this image.", "encode_failed")
    return buf.tobytes()
