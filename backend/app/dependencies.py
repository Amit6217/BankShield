"""
BankShield FastAPI Dependencies.

Provides dependency injection for database sessions and model instances.
"""

from typing import Generator

from sqlalchemy.orm import Session

from backend.app.database import SessionLocal
from backend.app.models.ml_models import FraudDetectionModel, get_model
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)


def get_db() -> Generator[Session, None, None]:
    """
    Provide a database session for request handlers.

    Yields:
        SQLAlchemy session instance.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_fraud_model() -> FraudDetectionModel:
    """
    Provide the fraud detection model instance.

    Returns:
        Loaded FraudDetectionModel, or unloaded instance if artifacts missing.
    """
    model = get_model()
    if not model.is_loaded:
        try:
            model.load()
        except Exception as e:
            logger.warning("Model not available: %s", str(e))
    return model
