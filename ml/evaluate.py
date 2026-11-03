"""
BankShield Model Evaluation Module.

Computes precision, recall, F1, PR-AUC, ROC-AUC, confusion matrix,
and generates performance comparison reports and visualizations.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    average_precision_score,
    roc_auc_score,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)

from backend.app.utils.logging import get_logger

logger = get_logger(__name__)


def evaluate_model(
    model: Any,
    X: np.ndarray | pd.DataFrame,
    y: np.ndarray | pd.Series,
    model_name: str = "model",
) -> Dict[str, Any]:
    """
    Evaluate a classification model across key fraud detection metrics.

    Args:
        model: Trained classifier supporting predict and predict_proba.
        X: Feature matrix.
        y: Ground truth binary labels.
        model_name: Identifier name for the model.

    Returns:
        Dictionary of evaluation metrics.
    """
    y_true = np.asarray(y)
    y_pred = model.predict(X)

    if hasattr(model, "predict_proba"):
        y_prob = model.predict_proba(X)[:, 1]
    elif hasattr(model, "decision_function"):
        scores = model.decision_function(X)
        y_prob = 1 / (1 + np.exp(-scores))
    else:
        y_prob = y_pred.astype(float)

    cm = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = cm.ravel() if cm.size == 4 else (0, 0, 0, 0)

    # Compute metrics safely with zero_division handling
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    try:
        pr_auc = float(average_precision_score(y_true, y_prob))
    except Exception:
        pr_auc = 0.0

    try:
        roc_auc = float(roc_auc_score(y_true, y_prob))
    except Exception:
        roc_auc = 0.5

    metrics = {
        "model_name": model_name,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "pr_auc": round(pr_auc, 4),
        "roc_auc": round(roc_auc, 4),
        "true_positives": int(tp),
        "false_positives": int(fp),
        "true_negatives": int(tn),
        "false_negatives": int(fn),
        "confusion_matrix": cm.tolist(),
        "support": int(len(y_true)),
        "fraud_count": int(np.sum(y_true == 1)),
    }

    return metrics


def compare_models(results_dict: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """
    Create a comparative DataFrame from multiple model evaluation results.

    Args:
        results_dict: Dict mapping model_name to evaluation metrics dict.

    Returns:
        Formatted pandas DataFrame sorted by PR-AUC descending.
    """
    rows = []
    for name, data in results_dict.items():
        val_metrics = data.get("val_metrics", data)
        rows.append({
            "Model": name,
            "PR-AUC": val_metrics.get("pr_auc", 0.0),
            "ROC-AUC": val_metrics.get("roc_auc", 0.0),
            "F1-Score": val_metrics.get("f1_score", 0.0),
            "Recall": val_metrics.get("recall", 0.0),
            "Precision": val_metrics.get("precision", 0.0),
        })

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(by="PR-AUC", ascending=False).reset_index(drop=True)
    return df


def save_evaluation_report(
    results: Dict[str, Any],
    output_dir: str | Path,
) -> None:
    """
    Save evaluation metrics to disk as JSON and CSV summary.

    Args:
        results: Results dictionary containing metrics for evaluated models.
        output_dir: Directory where reports should be written.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    report_file = out_path / "evaluation_report.json"
    with open(report_file, "w") as f:
        json.dump(results, f, indent=2, default=str)

    logger.info("Saved evaluation report to %s", report_file)


def plot_confusion_matrix(
    cm: List[List[int]] | np.ndarray,
    model_name: str,
    output_dir: str | Path,
) -> str:
    """
    Generate and save a confusion matrix plot.

    Args:
        cm: 2x2 confusion matrix.
        model_name: Name of model for title.
        output_dir: Destination folder.

    Returns:
        Path to saved PNG plot.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    file_path = out_path / f"confusion_matrix_{model_name.lower().replace(' ', '_')}.png"

    cm_arr = np.array(cm)
    fig, ax = plt.subplots(figsize=(6, 5))
    cax = ax.matshow(cm_arr, cmap="Blues", alpha=0.8)

    for i in range(cm_arr.shape[0]):
        for j in range(cm_arr.shape[1]):
            ax.text(
                x=j,
                y=i,
                s=f"{cm_arr[i, j]:,}",
                va="center",
                ha="center",
                fontsize=14,
                color="black" if cm_arr[i, j] < cm_arr.max() / 2 else "white",
            )

    fig.colorbar(cax)
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Legitimate (0)", "Fraud (1)"])
    ax.set_yticklabels(["Legitimate (0)", "Fraud (1)"])
    ax.set_xlabel("Predicted Label", fontsize=12)
    ax.set_ylabel("True Label", fontsize=12)
    ax.set_title(f"Confusion Matrix - {model_name}", fontsize=14, pad=15)
    plt.tight_layout()

    plt.savefig(file_path, dpi=200)
    plt.close(fig)
    return str(file_path)


def plot_roc_curves(
    results: Dict[str, Dict[str, Any]],
    output_dir: str | Path,
) -> str:
    """
    Plot and save combined ROC curves for evaluated models.

    Args:
        results: Dict mapping model_name to {y_true, y_prob, roc_auc}.
        output_dir: Destination folder.

    Returns:
        Path to saved PNG plot.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    file_path = out_path / "roc_curves_comparison.png"

    fig, ax = plt.subplots(figsize=(8, 6))

    for name, data in results.items():
        if "y_true" in data and "y_prob" in data:
            fpr, tpr, _ = roc_curve(data["y_true"], data["y_prob"])
            auc_val = data.get("metrics", {}).get("roc_auc", 0.0)
            ax.plot(fpr, tpr, lw=2, label=f"{name} (AUC = {auc_val:.3f})")

    ax.plot([0, 1], [0, 1], "k--", lw=1.5, label="Random Chance (0.50)")
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("False Positive Rate", fontsize=12)
    ax.set_ylabel("True Positive Rate (Recall)", fontsize=12)
    ax.set_title("ROC Curves Comparison", fontsize=14)
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(file_path, dpi=200)
    plt.close(fig)
    return str(file_path)


def plot_pr_curves(
    results: Dict[str, Dict[str, Any]],
    output_dir: str | Path,
) -> str:
    """
    Plot and save combined Precision-Recall curves for evaluated models.

    Args:
        results: Dict mapping model_name to {y_true, y_prob, pr_auc}.
        output_dir: Destination folder.

    Returns:
        Path to saved PNG plot.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    file_path = out_path / "pr_curves_comparison.png"

    fig, ax = plt.subplots(figsize=(8, 6))

    for name, data in results.items():
        if "y_true" in data and "y_prob" in data:
            precision, recall, _ = precision_recall_curve(data["y_true"], data["y_prob"])
            pr_auc = data.get("metrics", {}).get("pr_auc", 0.0)
            ax.plot(recall, precision, lw=2, label=f"{name} (PR-AUC = {pr_auc:.3f})")

    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("Recall (Fraud Detection Rate)", fontsize=12)
    ax.set_ylabel("Precision (Positive Predictive Value)", fontsize=12)
    ax.set_title("Precision-Recall Curves Comparison", fontsize=14)
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(file_path, dpi=200)
    plt.close(fig)
    return str(file_path)
