"""
BankShield Analytics Routes.

Aggregation and summary endpoints for transaction and prediction data.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.analytics_service import (
    get_summary,
    get_fraud_by_type,
    get_volume_by_step,
)
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/summary")
def analytics_summary(db: Session = Depends(get_db)) -> dict:
    """
    Return a high-level analytics summary.

    Includes total transactions, volume, fraud counts/rates,
    prediction statistics, risk distribution, and type distribution.
    """
    return get_summary(db)


@router.get("/fraud-by-type")
def fraud_by_type(db: Session = Depends(get_db)) -> list[dict]:
    """
    Return fraud counts and rates grouped by transaction type.
    """
    return get_fraud_by_type(db)


@router.get("/volume-by-step")
def volume_by_step(db: Session = Depends(get_db)) -> list[dict]:
    """
    Return transaction volume grouped by simulation step (time-series view).
    """
    return get_volume_by_step(db)
