from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.deps import require_admin
from app.api.routes import auth, conversations, documents, lab, settings_usage
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import SecurityHeadersMiddleware
from app.models.schema import User


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings().validate_production()
    Base.metadata.create_all(bind=engine)
    yield


settings = get_settings()
app = FastAPI(title="N.O.V.A. API", version="1.69.0", lifespan=lifespan)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)

app.include_router(auth.router)
app.include_router(conversations.router)
app.include_router(documents.router)
app.include_router(settings_usage.router)
app.include_router(lab.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    finally:
        db.close()
    return {"status": "ready", "inference_configured": bool(settings.inference_service_url)}


@app.get("/api/v1/lab/status")
def lab_status(admin: User = Depends(require_admin)):
    return {"status": "authorized", "environment": "LAB"}
