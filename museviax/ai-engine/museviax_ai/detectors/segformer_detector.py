"""Clothing segmentation with a SegFormer model from Hugging Face.

Default model: `mattmdjaga/segformer_b2_clothes` (labels such as Upper-clothes,
Pants, Skirt, Dress, shoes, Bag, Hat...). Requires the optional packages in
ai-engine/requirements-optional.txt (torch + transformers) and an internet
connection the first time, to download the model (~100 MB).

Segmentation distinguishes garment types well but cannot tell a jacket from a
shirt (both are "Upper-clothes"), so "Outerwear" is never reported by this model.
"""
from __future__ import annotations

import os

import cv2
import numpy as np

from .base import ClothingDetector, DetectedItem, DetectionResult

LABEL_TO_CATEGORY = {
    "upper-clothes": "Tops",
    "skirt": "Bottoms",
    "pants": "Bottoms",
    "dress": "Dresses",
    "left-shoe": "Footwear",
    "right-shoe": "Footwear",
    "belt": "Accessories",
    "bag": "Accessories",
    "hat": "Accessories",
    "scarf": "Accessories",
    "sunglasses": "Accessories",
}
MIN_AREA_FRACTION = 0.004  # ignore specks smaller than 0.4% of the image


class SegformerDetector(ClothingDetector):
    name = "segformer-clothes"
    supports_categories = True

    def __init__(self, model_id: str | None = None):
        import torch  # noqa: F401  (raises ImportError if the optional packages are missing)
        from transformers import AutoImageProcessor, SegformerForSemanticSegmentation

        self.model_id = model_id or os.getenv("MUSEVIAX_SEGFORMER_MODEL", "mattmdjaga/segformer_b2_clothes")
        self._processor = AutoImageProcessor.from_pretrained(self.model_id)
        self._model = SegformerForSemanticSegmentation.from_pretrained(self.model_id).eval()
        self._id2label = {int(i): str(l).lower() for i, l in self._model.config.id2label.items()}

    def detect(self, image_bgr: np.ndarray) -> DetectionResult:
        import torch
        from PIL import Image

        h, w = image_bgr.shape[:2]
        pil = Image.fromarray(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB))
        inputs = self._processor(images=pil, return_tensors="pt")
        with torch.no_grad():
            logits = self._model(**inputs).logits
        up = torch.nn.functional.interpolate(logits, size=(h, w), mode="bilinear", align_corners=False)
        probs = up.softmax(dim=1)[0]
        pred = probs.argmax(dim=0).numpy()

        items = []
        for idx, label in self._id2label.items():
            category = LABEL_TO_CATEGORY.get(label)
            if not category:
                continue
            mask = pred == idx
            if mask.sum() < MIN_AREA_FRACTION * h * w:
                continue
            confidence = float(probs[idx][torch.from_numpy(mask)].mean())
            items.append(DetectedItem(category=category, label=label, mask=mask, confidence=round(confidence, 3)))
        return DetectionResult(items=items)
