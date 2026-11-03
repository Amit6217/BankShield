"""
BankShield Health-Check Route.

Provides a lightweight endpoint to verify API, database, and model status.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db, get_fraud_model
from backend.app.models.ml_models import FraudDetectionModel
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(
    db: Session = Depends(get_db),
    model: FraudDetectionModel = Depends(get_fraud_model),
) -> dict:
    """
    Return the current health status of the BankShield API.

    Checks:
        - Database connectivity via a simple query.
        - Whether the ML model is loaded.
    """
    # Database check
    db_status = "disconnected"
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        logger.warning("Database health check failed: %s", str(exc))

    return {
        "status": "healthy",
        "model_loaded": model.is_loaded,
        "database": db_status,
        "version": "1.0.0",
    }
