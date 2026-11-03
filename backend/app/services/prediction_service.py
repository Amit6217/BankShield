"""
BankShield Prediction Service.

Orchestrates model inference and persistence of prediction results.
"""

import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from backend.app.models.ml_models import FraudDetectionModel
from backend.app.models.database_models import Prediction
from backend.app.config import get_settings
from backend.app.utils.exceptions import ModelPredictionError
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)


def make_prediction(
    model: FraudDetectionModel,
    features_dict: dict[str, Any],
    db_session: Session,
    save: bool = True,
) -> dict[str, Any]:
    """
    Run a single fraud prediction and optionally persist the result.

    Args:
        model: Loaded FraudDetectionModel instance.
        features_dict: Raw transaction features keyed by field name.
        db_session: Active SQLAlchemy session.
        save: Whether to persist the prediction record.

    Returns:
        Prediction result dict (prediction, fraud_probability,
        risk_level, model_version).

    Raises:
        ModelPredictionError: If the model is not loaded or prediction fails.
    """
    if not model.is_loaded:
        raise ModelPredictionError("Model is not loaded. Cannot make prediction.")

    result = model.predict(features_dict)

    if save:
        save_prediction_to_db(db_session, result, features_dict)

    return result


def make_batch_predictions(
    model: FraudDetectionModel,
    features_list: list[dict[str, Any]],
    db_session: Session,
    save: bool = True,
) -> list[dict[str, Any]]:
    """
    Run fraud predictions for a batch of transactions.

    Args:
        model: Loaded FraudDetectionModel instance.
        features_list: List of raw transaction feature dicts.
        db_session: Active SQLAlchemy session.
        save: Whether to persist each prediction record.

    Returns:
        List of prediction result dicts.

    Raises:
        ModelPredictionError: If the model is not loaded or prediction fails.
    """
    if not model.is_loaded:
        raise ModelPredictionError("Model is not loaded. Cannot make predictions.")

    results = model.predict_batch(features_list)

    if save:
        for result, features in zip(results, features_list):
            save_prediction_to_db(db_session, result, features)

    return results


def save_prediction_to_db(
    db: Session,
    prediction_result: dict[str, Any],
    transaction_data: dict[str, Any],
) -> Prediction:
    """
    Persist a prediction record to the database.

    Args:
        db: Active SQLAlchemy session.
        prediction_result: Dict from model.predict() containing prediction,
            fraud_probability, risk_level, model_version.
        transaction_data: Original request features for auditing.

    Returns:
        The created Prediction ORM instance.
    """
    settings = get_settings()

    prediction = Prediction(
        transaction_id=None,  # No linked transaction record for ad-hoc predictions
        predicted_class=prediction_result["prediction"],
        fraud_probability=prediction_result["fraud_probability"],
        risk_level=prediction_result["risk_level"],
        model_version=prediction_result.get("model_version", settings.model_version),
        model_name="FraudDetectionModel",
        features_used=json.dumps(transaction_data),
        created_at=datetime.utcnow(),
    )

    try:
        db.add(prediction)
        db.commit()
        db.refresh(prediction)
        logger.info(
            "Saved prediction id=%s (class=%s, prob=%.4f)",
            prediction.id,
            prediction.predicted_class,
            prediction.fraud_probability,
        )
    except Exception as exc:
        db.rollback()
        logger.error("Failed to save prediction: %s", str(exc))
        raise

    return prediction
