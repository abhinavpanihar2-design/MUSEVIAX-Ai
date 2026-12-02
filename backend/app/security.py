import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .errors import ApiError
from .models import Store, User

ALGORITHM = "HS256"
_bearer = HTTPBearer(auto_error=False)
_DUMMY_HASH = bcrypt.hashpw(b"museviax-dummy", bcrypt.gensalt(rounds=10))


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, hashed: str | None) -> bool:
    """Always performs one bcrypt comparison so timing does not reveal whether an email exists."""
    target = hashed.encode() if hashed else _DUMMY_HASH
    try:
        ok = bcrypt.checkpw(password.encode("utf-8"), target)
    except ValueError:
        return False
    return ok and hashed is not None


def create_access_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode({"sub": str(user_id), "exp": exp}, settings.require_secret(), algorithm=ALGORITHM)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> User:
    if not creds:
        raise ApiError(401, "not_authenticated", "Please sign in to continue.")
    try:
        payload = jwt.decode(creds.credentials, settings.require_secret(), algorithms=[ALGORITHM])
        user = db.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise ApiError(401, "invalid_token", "Your session has expired. Please sign in again.") from None
    if not user:
        raise ApiError(401, "invalid_token", "Your session has expired. Please sign in again.")
    return user


def get_owner_store(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Store:
    """Every owner endpoint depends on this: the store always comes from the signed-in user,
    never from a client-supplied id, which is what isolates one store's data from another's."""
    store = db.query(Store).filter(Store.owner_id == user.id).first()
    if not store:
        raise ApiError(403, "no_store", "This account has no store.")
    return store


class RateLimiter:
    """Small in-memory sliding-window limiter (per client IP). Fine for a single-process MVP."""

    def __init__(self, limit: int, window_seconds: int, name: str):
        self.limit, self.window, self.name = limit, window_seconds, name
        self.hits: dict[str, deque] = defaultdict(deque)

    def __call__(self, request: Request):
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        q = self.hits[ip]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise ApiError(429, "rate_limited", "Too many requests. Please wait a moment and try again.")
        q.append(now)
