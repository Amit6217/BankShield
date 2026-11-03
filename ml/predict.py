"""
BankShield Model Inference Module.

Provides single-transaction and batch inference functions using saved
model artifacts and preprocessing pipelines.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import joblib
import numpy as np
import pandas as pd

from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import ModelNotFoundError, ModelPredictionError
from ml.feature_engineering import engineer_features, get_feature_columns

logger = get_logger(__name__)


def calculate_risk_level(fraud_probability: float) -> str:
    """
    Classify fraud probability into risk buckets.

    - HIGH: >= 0.70
    - MEDIUM: 0.30 to 0.70
    - LOW: < 0.30
    """
    if fraud_probability >= 0.70:
        return "HIGH"
    elif fraud_probability >= 0.30:
        return "MEDIUM"
    return "LOW"


def load_model_artifacts(
    model_path: str | Path,
    pipeline_path: str | Path,
) -> Tuple[Any, Any, Dict[str, Any]]:
    """
    Load serialized model, preprocessing pipeline, and metadata from disk.

    Args:
        model_path: Path to model joblib file.
        pipeline_path: Path to pipeline joblib file.

    Returns:
        Tuple of (model, pipeline, metadata_dict).
    """
    m_path = Path(model_path)
    p_path = Path(pipeline_path)

    if not m_path.exists():
        raise ModelNotFoundError(f"Model artifact not found at: {m_path}")
    if not p_path.exists():
        raise ModelNotFoundError(f"Pipeline artifact not found at: {p_path}")

    model = joblib.load(m_path)
    pipeline = joblib.load(p_path)

    metadata: Dict[str, Any] = {}
    meta_path = m_path.parent / "model_metadata.json"
    if meta_path.exists():
        try:
            with open(meta_path, "r") as f:
                metadata = json.load(f)
        except Exception as e:
            logger.warning("Could not read metadata: %s", str(e))

    return model, pipeline, metadata


def predict_single(
    model: Any,
    pipeline: Any,
    features_dict: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Predict fraud probability and risk level for a single transaction.

    Args:
        model: Loaded model artifact.
        pipeline: Loaded preprocessing pipeline.
        features_dict: Raw transaction dictionary (e.g. from API request).

    Returns:
        Dictionary containing prediction (0/1), fraud_probability, and risk_level.
    """
    try:
        # Convert single record to DataFrame
        df_raw = pd.DataFrame([features_dict])

        # Apply feature engineering
        df_feat = engineer_features(df_raw)
        feature_cols = get_feature_columns()
        X = df_feat[feature_cols]

        # Preprocess features
        X_trans = pipeline.transform(X)

        # Generate probabilities and class prediction
        if hasattr(model, "predict_proba"):
            prob = float(model.predict_proba(X_trans)[0, 1])
        elif hasattr(model, "decision_function"):
            score = float(model.decision_function(X_trans)[0])
            prob = 1.0 / (1.0 + np.exp(-score))
        else:
            prob = float(model.predict(X_trans)[0])

        pred_class = int(model.predict(X_trans)[0])
        risk = calculate_risk_level(prob)

        return {
            "prediction": pred_class,
            "fraud_probability": round(prob, 4),
            "risk_level": risk,
        }

    except Exception as e:
        logger.error("Single prediction failed: %s", str(e))
        raise ModelPredictionError(f"Prediction failed: {str(e)}")


def predict_batch(
    model: Any,
    pipeline: Any,
    features_df: pd.DataFrame | List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Predict fraud probabilities for multiple transactions.

    Args:
        model: Loaded model artifact.
        pipeline: Loaded preprocessing pipeline.
        features_df: DataFrame or list of dicts.

    Returns:
        List of prediction result dictionaries.
    """
    if isinstance(features_df, list):
        df_raw = pd.DataFrame(features_df)
    else:
        df_raw = features_df.copy()

    df_feat = engineer_features(df_raw)
    feature_cols = get_feature_columns()
    X = df_feat[feature_cols]

    X_trans = pipeline.transform(X)

    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(X_trans)[:, 1]
    elif hasattr(model, "decision_function"):
        scores = model.decision_function(X_trans)
        probs = 1.0 / (1.0 + np.exp(-scores))
    else:
        probs = model.predict(X_trans).astype(float)

    preds = model.predict(X_trans).astype(int)

    results = []
    for p, prob in zip(preds, probs):
        prob_float = float(prob)
        results.append({
            "prediction": int(p),
            "fraud_probability": round(prob_float, 4),
            "risk_level": calculate_risk_level(prob_float),
        })

    return results
