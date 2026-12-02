"""Customer-facing endpoints. No account required."""
import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session, selectinload

from museviax_ai import AnalysisError, ImageValidationError, analyze_outfit, encode_jpeg, get_detector, recommend_products, validate_image

from ..config import settings
from ..db import get_db
from ..errors import ApiError
from ..models import (OutfitAnalysisResult, Product, ProductRecommendation, ProductSize, RecommendationInteraction, Store, StylingSession)
from ..schemas import InteractionIn
from ..security import RateLimiter
from ..services import is_in_stock, public_product, read_upload, save_jpeg

router = APIRouter(prefix="/api", tags=["customer"])
analyze_limiter = RateLimiter(30, 60, "analyze")


@router.get("/public/stores")
def public_stores(db: Session = Depends(get_db)):
    out = []
    for s in db.query(Store).order_by(Store.is_sample, Store.name).all():
        n = sum(1 for p in _store_products(db, s.id) if is_in_stock(p))
        out.append({"name": s.name, "slug": s.slug, "is_sample": s.is_sample, "available_products": n})
    return {"stores": out}


@router.get("/ai/status")
def ai_status():
    return get_detector(settings.ai_detector).describe()


def _store_products(db: Session, store_id: int):
    return (db.query(Product).options(selectinload(Product.sizes).selectinload(ProductSize.inventory), selectinload(Product.images))
            .filter(Product.store_id == store_id).all())


def _payload(db: Session, s: StylingSession) -> dict:
    r = s.result.payload
    recs = []
    for rc in s.recommendations:
        p = rc.product
        if p is None or not is_in_stock(p):  # deleted or sold out since the analysis
            continue
        recs.append({"recommendation_id": rc.id, "match_score": rc.match_score, "reason": rc.reason, "product": public_product(p)})
    store = db.get(Store, s.store_id)
    return {**r, "session_id": s.id, "store": {"name": store.name, "slug": store.slug, "is_sample": store.is_sample},
            "recommendations": recs, "image_saved": s.image_saved}


@router.post("/stylist/analyze", dependencies=[Depends(analyze_limiter)])
def analyze(image: UploadFile = File(...), store_slug: str = Form(..., max_length=120), consent_store_image: bool = Form(False), db: Session = Depends(get_db)):
    store = db.query(Store).filter(Store.slug == store_slug).first()
    if not store:
        raise ApiError(404, "store_not_found", "This store could not be found. Check the link or QR code and try again.")
    data = read_upload(image, settings.max_upload_bytes)
    try:
        bgr = validate_image(data)
        analysis = analyze_outfit(bgr, get_detector(settings.ai_detector))
    except ImageValidationError as e:
        raise ApiError(400, e.code, e.message) from None
    except AnalysisError as e:
        raise ApiError(422, e.code, e.message) from None

    internal_analysis = analysis
    public = {k: v for k, v in analysis.items() if k != "_internal"}

    candidates = [p for p in _store_products(db, store.id) if is_in_stock(p)]
    cand_dicts = [{"id": p.id, "name": p.name, "category": p.category, "color_hex": p.color_hex, "color_name": p.color_name} for p in candidates]
    matches = recommend_products(internal_analysis, cand_dicts)

    session = StylingSession(id=str(uuid.uuid4()), store_id=store.id)
    if consent_store_image:  # photo is stored ONLY with explicit consent
        session.image_file = save_jpeg(settings.customer_dir, encode_jpeg(bgr))
        session.image_saved = True
    session.result = OutfitAnalysisResult(score=public["score"], style_label=public["style"]["label"], detector=public["detector"]["name"], payload=public)
    for rank, m in enumerate(matches):
        session.recommendations.append(ProductRecommendation(product_id=m["product_id"], match_score=m["match_score"], reason=m["reason"], rank=rank))
    db.add(session)
    db.commit()
    db.refresh(session)
    return _payload(db, session)


@router.get("/stylist/sessions/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db)):
    s = (db.query(StylingSession).options(selectinload(StylingSession.result), selectinload(StylingSession.recommendations).selectinload(ProductRecommendation.product).selectinload(Product.sizes).selectinload(ProductSize.inventory),
         selectinload(StylingSession.recommendations).selectinload(ProductRecommendation.product).selectinload(Product.images)).filter(StylingSession.id == session_id).first())
    if not s or not s.result:
        raise ApiError(404, "session_not_found", "This result could not be found. Results are kept for the store's records only; please analyse your outfit again.")
    return _payload(db, s)


@router.post("/stylist/interactions", status_code=201)
def log_interaction(body: InteractionIn, db: Session = Depends(get_db)):
    rc = db.query(ProductRecommendation).filter(ProductRecommendation.id == body.recommendation_id, ProductRecommendation.session_id == body.session_id).first()
    if not rc:
        raise ApiError(404, "recommendation_not_found", "Recommendation not found.")
    already = db.query(RecommendationInteraction.id).filter(RecommendationInteraction.recommendation_id == rc.id).first()
    if not already:  # count one click per recommendation
        db.add(RecommendationInteraction(recommendation_id=rc.id, interaction_type=body.interaction_type))
        db.commit()
    return {"ok": True}
