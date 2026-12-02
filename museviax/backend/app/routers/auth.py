from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..errors import ApiError
from ..models import Store, User
from ..schemas import LoginIn, RegisterIn
from ..security import RateLimiter, create_access_token, get_current_user, hash_password, verify_password
from ..services import unique_slug

router = APIRouter(prefix="/api/auth", tags=["auth"])
limiter = RateLimiter(30, 60, "auth")


def _auth_payload(user: User, store: Store) -> dict:
    return {
        "access_token": create_access_token(user.id), "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name},
        "store": {"id": store.id, "name": store.name, "slug": store.slug, "is_sample": store.is_sample},
    }


@router.post("/register", status_code=201, dependencies=[Depends(limiter)])
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.query(User.id).filter(User.email == email).first():
        raise ApiError(409, "email_taken", "An account with this email already exists. Try signing in instead.")
    user = User(email=email, password_hash=hash_password(body.password), full_name=body.full_name)
    db.add(user)
    db.flush()
    store = Store(owner_id=user.id, name=body.store_name, slug=unique_slug(db, body.store_name))
    db.add(store)
    db.commit()
    return _auth_payload(user, store)


@router.post("/login", dependencies=[Depends(limiter)])
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not verify_password(body.password, user.password_hash if user else None):
        raise ApiError(401, "invalid_credentials", "Incorrect email or password.")
    return _auth_payload(user, user.store)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    s = user.store
    return {
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name},
        "store": {"id": s.id, "name": s.name, "slug": s.slug, "is_sample": s.is_sample},
    }
