"""
BankShield FastAPI Application Entry Point.

Creates and configures the FastAPI application, registers routes,
middleware, startup events, and exception handlers.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.config import get_settings
from backend.app.database import init_db
from backend.app.models.ml_models import get_model
from backend.app.utils.exceptions import (
    BankShieldError,
    ModelNotFoundError,
    ModelPredictionError,
    TransactionNotFoundError,
    DataValidationError,
)
from backend.app.utils.logging import get_logger

from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.transactions import router as transactions_router
from backend.app.api.routes.predictions import router as predictions_router
from backend.app.api.routes.analytics import router as analytics_router

logger = get_logger(__name__)
settings = get_settings()


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.

    On startup:
        - Create database tables if they don't exist.
        - Attempt to load the ML model (non-fatal on failure).
    """
    # --- Startup ---
    logger.info("BankShield API starting up …")

    # Initialise database
    try:
        init_db()
        logger.info("Database tables initialised successfully.")
    except Exception as exc:
        logger.error("Database initialisation failed: %s", str(exc))

    # Load model (best effort)
    try:
        model = get_model()
        model.load()
        logger.info("Fraud detection model loaded successfully.")
    except Exception as exc:
        logger.warning("Model not available at startup: %s", str(exc))

    yield

    # --- Shutdown ---
    logger.info("BankShield API shutting down.")


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

app = FastAPI(
    title="BankShield API",
    description=(
        "Financial fraud detection platform powered by machine learning. "
        "Provides real-time and batch transaction scoring, analytics, "
        "and model management endpoints."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# CORS Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.api_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(health_router)
app.include_router(transactions_router)
app.include_router(predictions_router)
app.include_router(analytics_router)


# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------

@app.exception_handler(TransactionNotFoundError)
async def transaction_not_found_handler(
    request: Request, exc: TransactionNotFoundError,
) -> JSONResponse:
    """Return 404 for missing transactions."""
    return JSONResponse(
        status_code=404,
        content={"detail": exc.message},
    )


@app.exception_handler(ModelNotFoundError)
async def model_not_found_handler(
    request: Request, exc: ModelNotFoundError,
) -> JSONResponse:
    """Return 503 when model artifacts are unavailable."""
    return JSONResponse(
        status_code=503,
        content={"detail": exc.message},
    )


@app.exception_handler(ModelPredictionError)
async def model_prediction_error_handler(
    request: Request, exc: ModelPredictionError,
) -> JSONResponse:
    """Return 500 when a prediction fails."""
    return JSONResponse(
        status_code=500,
        content={"detail": exc.message},
    )


@app.exception_handler(DataValidationError)
async def data_validation_error_handler(
    request: Request, exc: DataValidationError,
) -> JSONResponse:
    """Return 422 for validation errors."""
    return JSONResponse(
        status_code=422,
        content={"detail": exc.message, "errors": exc.errors},
    )


@app.exception_handler(BankShieldError)
async def bankshield_error_handler(
    request: Request, exc: BankShieldError,
) -> JSONResponse:
    """Catch-all for application-specific exceptions."""
    return JSONResponse(
        status_code=500,
        content={"detail": exc.message},
    )


@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request, exc: Exception,
) -> JSONResponse:
    """
    Catch-all for unexpected exceptions.

    Logs the full traceback but returns a safe message to the client.
    """
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )
