"""FastAPI application entry point with lifespan client loading, CORS, and error handlers."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import close_mongo, connect_to_mongo
from app.pipeline.model import model_registry
from app.routes import admin, auth, bookings, metrics, predict, voice
from app.utils.errors import register_exception_handlers
from app.utils.logger import get_logger

logger = get_logger("app.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup/shutdown lifecycle: connect MongoDB and load API clients once."""
    await connect_to_mongo()
    model_registry.load()
    logger.info("FastAPI startup complete")
    try:
        yield
    finally:
        await model_registry.close()
        await close_mongo()
        logger.info("FastAPI shutdown complete")


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

# Restrict CORS strictly to configured frontend origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(predict.router)
app.include_router(metrics.router)
app.include_router(bookings.router)
app.include_router(voice.router)
app.include_router(admin.router)


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """Service health & integration configuration summary (no secrets exposed)."""
    cfg = get_settings()
    return {
        "status": "ok",
        "model_version": model_registry.model_version,
        "gemini_configured": cfg.has_gemini,
        "elevenlabs_configured": cfg.has_elevenlabs,
    }
