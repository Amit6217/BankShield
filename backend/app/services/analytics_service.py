"""
BankShield Analytics Service.

Aggregation queries for dashboard summaries and drill-downs.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.database_models import Transaction, Prediction
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)


def get_summary(db: Session) -> dict:
    """
    Build a high-level analytics summary dictionary.

    Returns:
        Dict containing total_transactions, total_volume, fraud_count,
        fraud_rate, total_predictions, high_risk_count,
        risk_distribution, and transaction_type_distribution.
    """
    # --- Transaction aggregations ---
    total_transactions: int = db.query(func.count(Transaction.id)).scalar() or 0
    total_volume: float = db.query(func.sum(Transaction.amount)).scalar() or 0.0
    fraud_count: int = (
        db.query(func.count(Transaction.id))
        .filter(Transaction.is_fraud == 1)
        .scalar() or 0
    )
    fraud_rate: float = (fraud_count / total_transactions) if total_transactions > 0 else 0.0

    # --- Prediction aggregations ---
    total_predictions: int = db.query(func.count(Prediction.id)).scalar() or 0
    high_risk_count: int = (
        db.query(func.count(Prediction.id))
        .filter(Prediction.risk_level == "HIGH")
        .scalar() or 0
    )

    # Risk distribution
    risk_rows = (
        db.query(Prediction.risk_level, func.count(Prediction.id))
        .group_by(Prediction.risk_level)
        .all()
    )
    risk_distribution: dict[str, int] = {
        level: count for level, count in risk_rows
    }
    # Ensure all levels are present
    for level in ("HIGH", "MEDIUM", "LOW"):
        risk_distribution.setdefault(level, 0)

    # Transaction-type distribution
    type_rows = (
        db.query(Transaction.transaction_type, func.count(Transaction.id))
        .group_by(Transaction.transaction_type)
        .all()
    )
    transaction_type_distribution: dict[str, int] = {
        txn_type: count for txn_type, count in type_rows
    }

    return {
        "total_transactions": total_transactions,
        "total_volume": round(total_volume, 2),
        "fraud_count": fraud_count,
        "fraud_rate": round(fraud_rate, 6),
        "total_predictions": total_predictions,
        "high_risk_count": high_risk_count,
        "risk_distribution": risk_distribution,
        "transaction_type_distribution": transaction_type_distribution,
    }


def get_fraud_by_type(db: Session) -> list[dict]:
    """
    Return fraud counts and rates grouped by transaction type.

    Returns:
        List of dicts with keys: transaction_type, total, fraud_count, fraud_rate.
    """
    rows = (
        db.query(
            Transaction.transaction_type,
            func.count(Transaction.id).label("total"),
            func.sum(Transaction.is_fraud).label("fraud_count"),
        )
        .group_by(Transaction.transaction_type)
        .all()
    )

    results: list[dict] = []
    for row in rows:
        total = row.total or 0
        fraud = int(row.fraud_count or 0)
        rate = (fraud / total) if total > 0 else 0.0
        results.append({
            "transaction_type": row.transaction_type,
            "total": total,
            "fraud_count": fraud,
            "fraud_rate": round(rate, 6),
        })

    return results


def get_volume_by_step(db: Session) -> list[dict]:
    """
    Return transaction volume grouped by simulation step.

    Returns:
        List of dicts with keys: step, transaction_count, total_volume.
    """
    rows = (
        db.query(
            Transaction.step,
            func.count(Transaction.id).label("transaction_count"),
            func.sum(Transaction.amount).label("total_volume"),
        )
        .group_by(Transaction.step)
        .order_by(Transaction.step)
        .all()
    )

    return [
        {
            "step": row.step,
            "transaction_count": row.transaction_count,
            "total_volume": round(float(row.total_volume or 0), 2),
        }
        for row in rows
    ]
