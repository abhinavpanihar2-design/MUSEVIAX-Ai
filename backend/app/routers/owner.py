"""Store-owner endpoints. All data is scoped to the signed-in owner's store."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from museviax_ai import ImageValidationError, encode_jpeg, name_for_hex, product_main_colour, validate_image

from ..config import settings
from ..db import get_db
from ..errors import ApiError
from ..models import (Inventory, OutfitAnalysisResult, Product, ProductImage, ProductRecommendation, ProductSize,
                      RecommendationInteraction, Store, StylingSession)
from ..schemas import CATEGORIES, ProductIn
from ..security import get_owner_store
from ..services import (delete_file, is_in_stock, owner_product, read_upload, save_jpeg, total_stock)

router = APIRouter(prefix="/api/owner", tags=["owner"])
MAX_IMAGES = 6


def _load(db: Session, store: Store, product_id: int) -> Product:
    p = (db.query(Product).options(selectinload(Product.sizes).selectinload(ProductSize.inventory), selectinload(Product.images))
         .filter(Product.id == product_id, Product.store_id == store.id).first())
    if not p:  # also returned for other stores' ids: we do not reveal that they exist
        raise ApiError(404, "product_not_found", "Product not found.")
    return p


def _apply_sizes(db: Session, p: Product, sizes):
    wanted = {s.label: s.quantity for s in sizes}
    for existing in list(p.sizes):
        if existing.label not in wanted:
            p.sizes.remove(existing)
        else:
            if existing.inventory:
                existing.inventory.quantity = wanted.pop(existing.label)
            else:
                existing.inventory = Inventory(quantity=wanted.pop(existing.label))
    for label, qty in wanted.items():
        p.sizes.append(ProductSize(label=label, inventory=Inventory(quantity=qty)))


@router.get("/categories")
def categories():
    return {"categories": CATEGORIES}


@router.get("/products")
def list_products(q: str = Query("", max_length=100), category: str = "", status: str = "",
                  store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    query = db.query(Product).options(selectinload(Product.sizes).selectinload(ProductSize.inventory), selectinload(Product.images)).filter(Product.store_id == store.id)
    if q.strip():
        query = query.filter(Product.name.ilike(f"%{q.strip()}%"))
    if category:
        query = query.filter(Product.category == category)
    items = [owner_product(p) for p in query.order_by(Product.id.desc()).all()]
    if status == "in_stock":
        items = [i for i in items if i["in_stock"]]
    elif status == "out_of_stock":
        items = [i for i in items if i["is_available"] and i["total_stock"] == 0]
    elif status == "hidden":
        items = [i for i in items if not i["is_available"]]
    return {"products": items, "total": len(items)}


@router.post("/products", status_code=201)
def create_product(body: ProductIn, store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    p = Product(store_id=store.id, name=body.name, description=body.description.strip(), price_inr=body.price_inr,
                category=body.category, is_available=body.is_available, is_sample=False)
    if body.color_hex:
        p.color_hex, p.color_name = body.color_hex.lower(), name_for_hex(body.color_hex)
    _apply_sizes(db, p, body.sizes)
    db.add(p)
    db.commit()
    return owner_product(_load(db, store, p.id))


@router.get("/products/{product_id}")
def get_product(product_id: int, store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    return owner_product(_load(db, store, product_id))


@router.put("/products/{product_id}")
def update_product(product_id: int, body: ProductIn, store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    p = _load(db, store, product_id)
    p.name, p.description, p.price_inr = body.name, body.description.strip(), body.price_inr
    p.category, p.is_available = body.category, body.is_available
    if body.color_hex:
        p.color_hex, p.color_name = body.color_hex.lower(), name_for_hex(body.color_hex)
    _apply_sizes(db, p, body.sizes)
    db.commit()
    return owner_product(_load(db, store, p.id))


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    p = _load(db, store, product_id)
    files = [i.file_name for i in p.images]
    db.delete(p)
    db.commit()
    for f in files:
        delete_file(settings.products_dir, f)


@router.post("/products/{product_id}/images", status_code=201)
def upload_image(product_id: int, image: UploadFile = File(...), store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    p = _load(db, store, product_id)
    if len(p.images) >= MAX_IMAGES:
        raise ApiError(400, "too_many_images", f"A product can have at most {MAX_IMAGES} photos.")
    data = read_upload(image, settings.max_upload_bytes)
    try:
        bgr = validate_image(data, max_side=1200, reject_blank=False)
    except ImageValidationError as e:
        raise ApiError(400, e.code, e.message) from None
    name = save_jpeg(settings.products_dir, encode_jpeg(bgr))  # re-encoded: metadata stripped
    p.images.append(ProductImage(file_name=name, position=len(p.images)))
    if not p.color_hex:  # auto-detect the product colour from its first photo
        colour = product_main_colour(bgr)
        if colour:
            p.color_hex, p.color_name = colour["hex"], colour["name"]
    db.commit()
    return owner_product(_load(db, store, p.id))


@router.delete("/products/{product_id}/images/{image_id}")
def delete_image(product_id: int, image_id: int, store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    p = _load(db, store, product_id)
    img = next((i for i in p.images if i.id == image_id), None)
    if not img:
        raise ApiError(404, "image_not_found", "Image not found.")
    name = img.file_name
    p.images.remove(img)
    db.commit()
    delete_file(settings.products_dir, name)
    return owner_product(_load(db, store, p.id))


@router.get("/stats")
def stats(store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    products = db.query(Product).options(selectinload(Product.sizes).selectinload(ProductSize.inventory)).filter(Product.store_id == store.id).all()
    now = datetime.now(timezone.utc)
    sess_q = db.query(StylingSession).filter(StylingSession.store_id == store.id)
    sessions_total = sess_q.count()
    since = now - timedelta(days=7)
    recent = [s.created_at for s in sess_q.filter(StylingSession.created_at >= since).all()]
    days = [(now - timedelta(days=i)).date() for i in range(6, -1, -1)]
    series = [{"date": d.isoformat(), "sessions": sum(1 for c in recent if c.date() == d)} for d in days]
    avg = (db.query(func.avg(OutfitAnalysisResult.score)).join(StylingSession, StylingSession.id == OutfitAnalysisResult.session_id)
           .filter(StylingSession.store_id == store.id).scalar())
    recs = (db.query(func.count(ProductRecommendation.id)).join(StylingSession, StylingSession.id == ProductRecommendation.session_id)
            .filter(StylingSession.store_id == store.id).scalar() or 0)
    clicks = (db.query(func.count(RecommendationInteraction.id)).join(ProductRecommendation, ProductRecommendation.id == RecommendationInteraction.recommendation_id)
              .join(StylingSession, StylingSession.id == ProductRecommendation.session_id).filter(StylingSession.store_id == store.id).scalar() or 0)
    top = (db.query(Product.id, Product.name, func.count(RecommendationInteraction.id).label("n"))
           .join(ProductRecommendation, ProductRecommendation.product_id == Product.id)
           .join(RecommendationInteraction, RecommendationInteraction.recommendation_id == ProductRecommendation.id)
           .filter(Product.store_id == store.id).group_by(Product.id, Product.name).order_by(func.count(RecommendationInteraction.id).desc()).limit(5).all())
    return {
        "products_total": len(products),
        "products_in_stock": sum(1 for p in products if is_in_stock(p)),
        "products_out_of_stock": sum(1 for p in products if p.is_available and total_stock(p) == 0),
        "products_hidden": sum(1 for p in products if not p.is_available),
        "sessions_total": sessions_total,
        "sessions_last_7_days": len(recent),
        "average_score": round(float(avg), 1) if avg is not None else None,
        "recommendations_shown": recs,
        "recommendation_clicks": clicks,
        "click_rate_percent": round(100 * clicks / recs, 1) if recs else None,
        "top_clicked_products": [{"id": r.id, "name": r.name, "clicks": r.n} for r in top],
        "sessions_by_day": series,
    }


@router.get("/activity")
def activity(limit: int = Query(50, ge=1, le=200), store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    sessions = (db.query(StylingSession).options(selectinload(StylingSession.result), selectinload(StylingSession.recommendations).selectinload(ProductRecommendation.interactions), selectinload(StylingSession.recommendations).selectinload(ProductRecommendation.product))
                .filter(StylingSession.store_id == store.id).order_by(StylingSession.created_at.desc()).limit(limit).all())
    out = []
    for s in sessions:
        r = s.result.payload if s.result else {}
        out.append({
            "id": s.id, "created_at": s.created_at.isoformat(), "score": s.result.score if s.result else None,
            "style": s.result.style_label if s.result else None,
            "colors": [c["name"] for c in r.get("colors", [])][:4],
            "recommended": len(s.recommendations),
            "clicked": [rc.product.name for rc in s.recommendations if rc.interactions and rc.product],
            "image_saved": s.image_saved,
        })
    return {"sessions": out}


@router.get("/sessions/{session_id}/image")
def session_image(session_id: str, store: Store = Depends(get_owner_store), db: Session = Depends(get_db)):
    from fastapi.responses import FileResponse
    s = db.query(StylingSession).filter(StylingSession.id == session_id, StylingSession.store_id == store.id).first()
    if not s or not s.image_saved or not s.image_file:
        raise ApiError(404, "image_not_found", "No photo was saved for this session.")
    return FileResponse(settings.customer_dir / s.image_file, media_type="image/jpeg")
