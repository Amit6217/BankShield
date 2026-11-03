"""
BankShield Model Training Pipeline.

Trains, tunes, and compares three classification models:
1. Logistic Regression
2. Random Forest
3. XGBoost

Handles class imbalance with SMOTE and class-weighting.
Serializes the best-performing model based on validation PR-AUC.
"""

import json
from pathlib import Path
from typing import Any, Dict, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
import xgboost as xgb

from backend.app.utils.logging import get_logger
from ml.evaluate import evaluate_model

logger = get_logger(__name__)


def apply_smote(
    X_train: np.ndarray,
    y_train: np.ndarray,
    random_state: int = 42,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Apply SMOTE oversampling strictly to training data.

    Safely handles edge cases where the positive class has very few samples
    (e.g., small test fixtures).

    Args:
        X_train: Preprocessed training features.
        y_train: Training labels.
        random_state: Reproducibility seed.

    Returns:
        Tuple of (X_resampled, y_resampled).
    """
    from collections import Counter
    counts = Counter(y_train)
    pos_count = counts.get(1, 0)
    neg_count = counts.get(0, 0)

    # Need at least 2 classes and enough positive samples for k_neighbors
    if pos_count < 6 or neg_count < 6:
        logger.warning(
            "Insufficient minority class samples for SMOTE (pos=%d, neg=%d). Using original data.",
            pos_count,
            neg_count,
        )
        return X_train, y_train

    try:
        from imblearn.over_sampling import SMOTE
        k_neighbors = min(5, pos_count - 1)
        smote = SMOTE(k_neighbors=k_neighbors, random_state=random_state)
        X_resampled, y_resampled = smote.fit_resample(X_train, y_train)
        logger.info(
            "Applied SMOTE: Train shape changed from %s to %s",
            X_train.shape,
            X_resampled.shape,
        )
        return X_resampled, y_resampled
    except Exception as e:
        logger.warning("SMOTE oversampling failed: %s. Using original data.", str(e))
        return X_train, y_train


def train_models(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    use_smote: bool = True,
    random_state: int = 42,
) -> Dict[str, Dict[str, Any]]:
    """
    Train and evaluate Logistic Regression, Random Forest, and XGBoost.

    Args:
        X_train: Preprocessed training features.
        y_train: Training labels.
        X_val: Preprocessed validation features.
        y_val: Validation labels.
        use_smote: Whether to apply SMOTE to training data.
        random_state: Reproducibility seed.

    Returns:
        Dictionary mapping model names to trained model objects and metrics.
    """
    # 1. Resample training data if requested
    if use_smote:
        X_tr_fit, y_tr_fit = apply_smote(X_train, y_train, random_state=random_state)
    else:
        X_tr_fit, y_tr_fit = X_train, y_train

    # Calculate scale_pos_weight for XGBoost
    n_neg = np.sum(y_train == 0)
    n_pos = np.sum(y_train == 1)
    scale_pos_weight = float(n_neg / max(1, n_pos))

    models: Dict[str, Any] = {
        "Logistic Regression": LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=random_state,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=100,
            max_depth=12,
            min_samples_split=5,
            class_weight="balanced",
            n_jobs=-1,
            random_state=random_state,
        ),
        "XGBoost": xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.08,
            scale_pos_weight=scale_pos_weight,
            eval_metric="aucpr",
            random_state=random_state,
            n_jobs=-1,
        ),
    }

    results: Dict[str, Dict[str, Any]] = {}

    for name, model in models.items():
        logger.info("Training %s...", name)
        model.fit(X_tr_fit, y_tr_fit)

        # Evaluate on training and validation sets
        train_metrics = evaluate_model(model, X_train, y_train, model_name=f"{name} (Train)")
        val_metrics = evaluate_model(model, X_val, y_val, model_name=name)

        # Store predictions for curve plotting
        y_val_prob = (
            model.predict_proba(X_val)[:, 1]
            if hasattr(model, "predict_proba")
            else model.predict(X_val).astype(float)
        )

        results[name] = {
            "model": model,
            "train_metrics": train_metrics,
            "val_metrics": val_metrics,
            "y_true": y_val,
            "y_prob": y_val_prob,
        }

        logger.info(
            "%s - Val PR-AUC: %.4f | ROC-AUC: %.4f | Recall: %.4f | Precision: %.4f",
            name,
            val_metrics["pr_auc"],
            val_metrics["roc_auc"],
            val_metrics["recall"],
            val_metrics["precision"],
        )

    return results


def select_best_model(results: Dict[str, Dict[str, Any]]) -> Tuple[str, Any]:
    """
    Select the highest-performing model based on validation PR-AUC.

    Args:
        results: Dictionary of model results.

    Returns:
        Tuple of (best_model_name, best_model_object).
    """
    best_name = None
    best_pr_auc = -1.0

    for name, data in results.items():
        val_pr_auc = data["val_metrics"].get("pr_auc", 0.0)
        if val_pr_auc > best_pr_auc:
            best_pr_auc = val_pr_auc
            best_name = name

    logger.info("Selected best model: %s with PR-AUC = %.4f", best_name, best_pr_auc)
    return best_name, results[best_name]["model"]


def save_model(
    model: Any,
    pipeline: Any,
    metadata: Dict[str, Any],
    output_dir: str | Path,
) -> Tuple[Path, Path]:
    """
    Save trained model, preprocessing pipeline, and metadata to disk.

    Args:
        model: Trained model artifact.
        pipeline: Fitted preprocessing pipeline.
        metadata: Model metadata dictionary.
        output_dir: Output directory path.

    Returns:
        Tuple of (model_file_path, pipeline_file_path).
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    model_path = out_dir / "best_model.joblib"
    pipeline_path = out_dir / "preprocessing_pipeline.joblib"
    metadata_path = out_dir / "model_metadata.json"

    joblib.dump(model, model_path)
    joblib.dump(pipeline, pipeline_path)

    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2, default=str)

    logger.info("Saved model artifact to %s", model_path)
    logger.info("Saved pipeline artifact to %s", pipeline_path)
    logger.info("Saved metadata to %s", metadata_path)

    return model_path, pipeline_path
