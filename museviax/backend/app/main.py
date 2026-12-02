import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from museviax_ai import get_detector

from .config import settings
from .db import SessionLocal
from .errors import ApiError
from .routers import auth, owner, stylist

log = logging.getLogger("museviax")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.require_secret()
    settings.products_dir.mkdir(parents=True, exist_ok=True)
    settings.customer_dir.mkdir(parents=True, exist_ok=True)
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:
        log.warning("Database is not reachable yet: %s. Run database/setup_db.py.", exc)
    yield


settings.products_dir.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Museviax API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
# Only product photos are public. Customer photos (saved with consent) are never served statically.
app.mount("/uploads/products", StaticFiles(directory=str(settings.products_dir)), name="product-images")
app.include_router(auth.router)
app.include_router(owner.router)
app.include_router(stylist.router)


def _err(status, code, message, **extra):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, **extra}})


@app.exception_handler(ApiError)
async def api_error(_: Request, exc: ApiError):
    return _err(exc.status_code, exc.code, exc.message)


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    return _err(exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    first = details[0] if details else {"field": "", "message": "invalid input"}
    return _err(422, "validation_error", f"Please check your input: {first['field']} {first['message']}".replace("  ", " "), details=details)


@app.exception_handler(Exception)
async def unexpected(_: Request, exc: Exception):
    log.exception("Unhandled error")
    return _err(500, "server_error", "Something went wrong on our side. Please try again.")


@app.get("/api/health", tags=["system"])
def health():
    db_ok = True
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": "connected" if db_ok else "unreachable", "ai": get_detector(settings.ai_detector).describe()}
