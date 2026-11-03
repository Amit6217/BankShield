"""
BankShield Dashboard – Model Performance Page.

Shows model metadata, evaluation metrics, confusion matrix, and saved plots.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import streamlit as st

from dashboard.components.api_client import BankShieldAPI
from dashboard.components.charts import (
    confusion_matrix_heatmap,
    metrics_comparison_bar,
    kpi_card,
)


# Artifacts directory (relative to project root)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ARTIFACTS_DIR = _PROJECT_ROOT / "ml" / "artifacts"
_PLOTS_DIR = _ARTIFACTS_DIR / "plots"


def _load_local_metadata() -> dict[str, Any] | None:
    """Attempt to load ``model_metadata.json`` from the local artifacts dir."""
    metadata_path = _ARTIFACTS_DIR / "model_metadata.json"
    if metadata_path.exists():
        with open(metadata_path, "r") as f:
            return json.load(f)
    return None


def render_model_performance(api: BankShieldAPI) -> None:
    """Render the Model Performance page.

    Args:
        api: Initialised :class:`BankShieldAPI` client.
    """
    st.header("🏆 Model Performance")
    st.caption("Evaluation metrics and diagnostics for the trained fraud detection model.")

    # ── Fetch model info ────────────────────────────────────────────────
    model_info = api.get_model_info()
    if model_info is None:
        # Fallback to local metadata file
        model_info = _load_local_metadata()

    if model_info is None:
        st.warning(
            "⚠️ Model information is not available. "
            "Train a model or start the API server first."
        )
        return

    # ── Model info card ─────────────────────────────────────────────────
    st.subheader("🔧 Model Information")

    info_col1, info_col2, info_col3 = st.columns(3)
    with info_col1:
        st.markdown(f"**Model Name:** `{model_info.get('model_name', 'N/A')}`")
    with info_col2:
        st.markdown(f"**Version:** `{model_info.get('version', model_info.get('model_version', 'N/A'))}`")
    with info_col3:
        st.markdown(
            f"**Training Date:** `{model_info.get('training_date', model_info.get('trained_at', 'N/A'))}`"
        )

    st.divider()

    # ── Evaluation metrics ──────────────────────────────────────────────
    st.subheader("📏 Evaluation Metrics")

    metrics: dict[str, Any] = model_info.get("metrics", model_info.get("evaluation_metrics", {}))
    if not metrics:
        # Try top-level keys
        for key in ("precision", "recall", "f1", "f1_score", "pr_auc", "roc_auc"):
            if key in model_info:
                metrics[key] = model_info[key]

    precision = metrics.get("precision", 0.0)
    recall = metrics.get("recall", 0.0)
    f1 = metrics.get("f1", metrics.get("f1_score", 0.0))
    pr_auc = metrics.get("pr_auc", metrics.get("average_precision", 0.0))
    roc_auc = metrics.get("roc_auc", metrics.get("auc_roc", 0.0))

    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        kpi_card("Precision", f"{precision:.4f}")
    with m2:
        kpi_card("Recall", f"{recall:.4f}")
    with m3:
        kpi_card("F1 Score", f"{f1:.4f}")
    with m4:
        kpi_card("PR-AUC", f"{pr_auc:.4f}")
    with m5:
        kpi_card("ROC-AUC", f"{roc_auc:.4f}")

    # Bar chart comparison
    displayable_metrics = {
        k: v
        for k, v in {
            "Precision": precision,
            "Recall": recall,
            "F1": f1,
            "PR-AUC": pr_auc,
            "ROC-AUC": roc_auc,
        }.items()
        if v > 0
    }
    if displayable_metrics:
        st.plotly_chart(
            metrics_comparison_bar(displayable_metrics),
            use_container_width=True,
        )

    st.divider()

    # ── Confusion matrix ────────────────────────────────────────────────
    st.subheader("🔲 Confusion Matrix")

    cm = metrics.get("confusion_matrix", model_info.get("confusion_matrix"))
    if cm:
        st.plotly_chart(confusion_matrix_heatmap(cm), use_container_width=True)
    else:
        st.info("Confusion matrix data is not available.")

    st.divider()

    # ── Saved plot images ───────────────────────────────────────────────
    st.subheader("📊 Training Diagnostic Plots")

    if _PLOTS_DIR.exists():
        plot_files = sorted(_PLOTS_DIR.glob("*.png"))
        if plot_files:
            cols = st.columns(min(len(plot_files), 2))
            for idx, plot_file in enumerate(plot_files):
                with cols[idx % len(cols)]:
                    st.image(
                        str(plot_file),
                        caption=plot_file.stem.replace("_", " ").title(),
                        use_container_width=True,
                    )
        else:
            st.info(
                "No diagnostic plots found. Train a model to generate "
                "ROC and PR curve images."
            )
    else:
        st.info(f"Plots directory not found at `{_PLOTS_DIR}`.")

    st.divider()

    # ── Model comparison table ──────────────────────────────────────────
    st.subheader("📋 Model Comparison")

    comparison = model_info.get("model_comparison", model_info.get("comparison"))
    if comparison and isinstance(comparison, list):
        import pandas as pd

        st.dataframe(
            pd.DataFrame(comparison),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No model comparison data is available.")
