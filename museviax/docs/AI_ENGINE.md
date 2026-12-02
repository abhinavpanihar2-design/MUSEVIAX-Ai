# AI engine

Folder: `ai-engine/museviax_ai/`

```
imaging.py        validate + decode uploads (Pillow), size/format/blank checks, EXIF fix
colors.py         k-means palette (Lab space), colour naming, neutral classification
detectors/        pluggable clothing detectors (base.py = the interface)
analysis.py       pipeline: detect -> palette -> coordination -> score -> style -> advice
coordination.py   harmony / palette / contrast / completeness rules + score
style.py          style label
recommend.py      product matching (pure function, no database access)
product_colour.py auto colour for product photos
```

## Two modes
1. **Colour-only (default).** Always available. Face detection (OpenCV Haar) -> estimated body area -> GrabCut background removal -> remove pixels matching the wearer's own face tone -> k-means palette. **Garment categories are not reported**, and the UI says so.
2. **Clothing detection (optional).** A segmentation model finds garments; the palette is then read from the *garment pixels only* and categories are reported.

## Enable clothing detection (optional)
```powershell
backend\.venv\Scripts\Activate.ps1
pip install -r ai-engine\requirements-optional.txt
```
Restart the backend. On the first analysis it downloads `mattmdjaga/segformer_b2_clothes` (needs internet, about 100 MB). Check `http://localhost:8000/api/ai/status`: `supports_categories` must be `true`. If the model cannot load, the status shows the reason and the app stays in colour-only mode.

Limits of this model: it reports Tops, Bottoms, Dresses, Footwear, Accessories (hat, belt, bag, scarf, sunglasses). It cannot separate a jacket from a shirt, so **Outerwear is never detected**. This path was written to the model's published labels but **could not be executed by the author** (no access to the model host from the build sandbox). Treat it as untested until you run it.

## Plug in a better model
1. Create `detectors/my_detector.py` with a class extending `ClothingDetector` that sets `name`, `supports_categories = True` and implements `detect(image_bgr) -> DetectionResult` (a list of `DetectedItem(category, label, boolean mask, confidence)`; categories from `CATEGORIES`).
2. Add it to `detectors/__init__.py` (`get_detector`).
3. Nothing else changes. Palette, scoring, recommendations and UI use the generic result.

Cloud APIs work the same way: call the API inside `detect()`, read keys from environment variables, and raise on failure; the API reports `detector_failed` rather than faking a result.
