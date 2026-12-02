"""Shared helpers: serialisation, file storage, slugs."""
import re
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from .config import settings
from .models import Product, Store

LOW_STOCK_THRESHOLD = 5


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "store"


def unique_slug(db: Session, name: str) -> str:
    base, slug, n = slugify(name), slugify(name), 1
    while db.query(Store.id).filter(Store.slug == slug).first():
        n += 1
        slug = f"{base}-{n}"
    return slug


def image_url(file_name: str) -> str:
    return f"/uploads/products/{file_name}"


def total_stock(p: Product) -> int:
    return sum((s.inventory.quantity if s.inventory else 0) for s in p.sizes)


def is_in_stock(p: Product) -> bool:
    return bool(p.is_available) and total_stock(p) > 0


def owner_product(p: Product) -> dict:
    return {
        "id": p.id, "name": p.name, "description": p.description, "price_inr": float(p.price_inr),
        "category": p.category, "color_hex": p.color_hex, "color_name": p.color_name,
        "is_available": p.is_available, "is_sample": p.is_sample,
        "sizes": [{"label": s.label, "quantity": s.inventory.quantity if s.inventory else 0} for s in p.sizes],
        "total_stock": total_stock(p), "in_stock": is_in_stock(p),
        "images": [{"id": i.id, "url": image_url(i.file_name)} for i in p.images],
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def public_product(p: Product) -> dict:
    """Customer-facing view: no exact stock counts."""
    total = total_stock(p)
    return {
        "id": p.id, "name": p.name, "description": p.description, "price_inr": float(p.price_inr),
        "category": p.category, "color_hex": p.color_hex, "color_name": p.color_name, "is_sample": p.is_sample,
        "sizes_available": [s.label for s in p.sizes if s.inventory and s.inventory.quantity > 0],
        "stock_status": "low_stock" if 0 < total <= LOW_STOCK_THRESHOLD else "in_stock",
        "images": [image_url(i.file_name) for i in p.images],
    }


def save_jpeg(directory: Path, data: bytes) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    (directory / name).write_bytes(data)
    return name


def delete_file(directory: Path, name: str | None):
    if name and re.fullmatch(r"[0-9a-f]{32}\.jpg", name):
        try:
            (directory / name).unlink(missing_ok=True)
        except OSError:
            pass


def read_upload(upload, limit: int) -> bytes:
    from .errors import ApiError

    data = upload.file.read(limit + 1)
    if len(data) > limit:
        raise ApiError(413, "file_too_large", f"The image is larger than {limit // (1024 * 1024)} MB. Please upload a smaller photo.")
    return data
