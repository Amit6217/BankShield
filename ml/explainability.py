"""
BankShield Model Explainability Module.

Extracts feature importances, generates diagnostic charts, and explains
individual transaction risk scores. Includes safety disclaimers for fintech contexts.
"""

from pathlib import Path
from typing import Any, Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from backend.app.utils.logging import get_logger

logger = get_logger(__name__)

DISCLAIMER: str = (
    "Feature importance shows statistical patterns observed in synthetic data. "
    "It does not constitute conclusive proof of fraud."
)


def get_feature_importance(
    model: Any,
    feature_names: List[str],
) -> List[Tuple[str, float]]:
    """
    Extract global feature importance values from a trained model.

    Supports:
    - Random Forest (MDI feature importances)
    - XGBoost (Gain / Weight importances)
    - Logistic Regression (Absolute coefficient magnitudes)

    Args:
        model: Trained model artifact.
        feature_names: Names corresponding to transformed input columns.

    Returns:
        List of (feature_name, importance_score) sorted descending by importance.
    """
    importances: np.ndarray | None = None

    if hasattr(model, "feature_importances_"):
        importances = np.array(model.feature_importances_)
    elif hasattr(model, "coef_"):
        importances = np.abs(np.array(model.coef_)).ravel()

    if importances is None:
        logger.warning("Model does not expose feature importances or coefficients.")
        return []

    # Match names with array length safely
    n_features = min(len(feature_names), len(importances))
    importance_pairs = [
        (feature_names[i], float(importances[i])) for i in range(n_features)
    ]

    # Sort descending
    importance_pairs.sort(key=lambda x: x[1], reverse=True)
    return importance_pairs


def plot_feature_importance(
    importances: List[Tuple[str, float]],
    model_name: str,
    output_dir: str | Path,
    top_n: int = 15,
) -> str:
    """
    Generate and save a horizontal bar chart of top feature importances.

    Args:
        importances: List of (feature_name, score) tuples.
        model_name: Name of model for plot title.
        output_dir: Destination folder.
        top_n: Number of top features to include.

    Returns:
        Path to saved PNG image.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    file_path = out_path / f"feature_importance_{model_name.lower().replace(' ', '_')}.png"

    subset = importances[:top_n]
    if not subset:
        return ""

    names = [x[0] for x in reversed(subset)]
    scores = [x[1] for x in reversed(subset)]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(names, scores, color="#2563EB", alpha=0.85)

    ax.set_xlabel("Relative Importance / Weight", fontsize=11)
    ax.set_title(f"Top {len(subset)} Predictive Features - {model_name}", fontsize=13)
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()

    plt.savefig(file_path, dpi=200)
    plt.close(fig)
    return str(file_path)


def explain_prediction(
    model: Any,
    pipeline: Any,
    features_dict: Dict[str, Any],
    feature_names: List[str] | None = None,
) -> Dict[str, Any]:
    """
    Generate an explanatory breakdown of a transaction's risk assessment.

    Args:
        model: Trained model artifact.
        pipeline: Preprocessing pipeline.
        features_dict: Raw transaction dictionary.
        feature_names: Optional feature name list.

    Returns:
        Dictionary with top risk drivers, overall risk, and disclaimer.
    """
    from ml.predict import predict_single

    pred_res = predict_single(model, pipeline, features_dict)

    # Simple heuristic risk drivers based on domain rules and input values
    amount = float(features_dict.get("amount", 0.0))
    old_org = float(features_dict.get("oldbalance_org", features_dict.get("oldbalanceOrg", 0.0)))
    old_dest = float(features_dict.get("oldbalance_dest", features_dict.get("oldbalanceDest", 0.0)))
    txn_type = str(features_dict.get("transaction_type", features_dict.get("type", "")))

    drivers = []
    if txn_type in ["TRANSFER", "CASH_OUT"]:
        drivers.append(f"High-risk transaction type: {txn_type}")

    if old_org > 0 and amount >= old_org:
        drivers.append(f"Origin balance extraction: Amount ({amount:,.2f}) depletes origin balance ({old_org:,.2f})")

    if old_org == 0.0:
        drivers.append("Origin account has zero prior balance")

    if amount > 200000.0:
        drivers.append(f"High transaction volume: {amount:,.2f}")

    if old_dest == 0.0 and txn_type == "TRANSFER":
        drivers.append("Destination account has zero balance prior to transfer")

    return {
        "prediction": pred_res["prediction"],
        "fraud_probability": pred_res["fraud_probability"],
        "risk_level": pred_res["risk_level"],
        "key_risk_drivers": drivers,
        "disclaimer": DISCLAIMER,
    }
