"""
BankShield Reusable Chart Components.

All chart helpers return Plotly ``Figure`` objects (or call ``st.metric`` directly
for KPI cards) using a consistent BankShield colour palette.
"""

from typing import Any

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── Colour palette ──────────────────────────────────────────────────────
FRAUD_COLOR = "#EF4444"
LEGIT_COLOR = "#22C55E"
HIGH_RISK_COLOR = "#EF4444"
MEDIUM_RISK_COLOR = "#F59E0B"
LOW_RISK_COLOR = "#22C55E"

BRAND_BLUE = "#3B82F6"
BRAND_INDIGO = "#6366F1"
BRAND_GRAY = "#6B7280"

_PLOTLY_LAYOUT_DEFAULTS: dict[str, Any] = {
    "plot_bgcolor": "rgba(0,0,0,0)",
    "paper_bgcolor": "rgba(0,0,0,0)",
    "margin": dict(l=40, r=20, t=40, b=40),
    "font": dict(family="Inter, sans-serif", size=12),
}


def _apply_defaults(fig: go.Figure) -> go.Figure:
    """Apply BankShield layout defaults to a Plotly figure."""
    fig.update_layout(**_PLOTLY_LAYOUT_DEFAULTS)
    return fig


# ── KPI card ────────────────────────────────────────────────────────────

def kpi_card(
    title: str,
    value: str | int | float,
    delta: str | int | float | None = None,
    color: str = "blue",
) -> None:
    """Render a styled KPI metric using ``st.metric``.

    Args:
        title: Label shown above the value.
        value: Primary metric value.
        delta: Optional delta / change indicator.
        color: Unused currently – reserved for future CSS theming.
    """
    st.metric(label=title, value=value, delta=delta)


# ── Pie charts ──────────────────────────────────────────────────────────

def fraud_distribution_pie(fraud_count: int, legit_count: int) -> go.Figure:
    """Create a pie chart showing fraud vs. legitimate transaction counts.

    Args:
        fraud_count: Number of fraudulent transactions.
        legit_count: Number of legitimate transactions.

    Returns:
        Plotly ``Figure``.
    """
    fig = go.Figure(
        data=[
            go.Pie(
                labels=["Fraud", "Legitimate"],
                values=[fraud_count, legit_count],
                marker=dict(colors=[FRAUD_COLOR, LEGIT_COLOR]),
                hole=0.45,
                textinfo="label+percent",
                hoverinfo="label+value+percent",
            )
        ]
    )
    fig.update_layout(title="Fraud vs Legitimate Transactions", showlegend=True)
    return _apply_defaults(fig)


def risk_distribution_pie(risk_data: dict[str, int]) -> go.Figure:
    """Create a pie chart of prediction risk levels.

    Args:
        risk_data: Mapping of risk level (``HIGH`` / ``MEDIUM`` / ``LOW``) to count.

    Returns:
        Plotly ``Figure``.
    """
    color_map = {"HIGH": HIGH_RISK_COLOR, "MEDIUM": MEDIUM_RISK_COLOR, "LOW": LOW_RISK_COLOR}
    labels = list(risk_data.keys())
    values = list(risk_data.values())
    colors = [color_map.get(lbl.upper(), BRAND_GRAY) for lbl in labels]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                marker=dict(colors=colors),
                hole=0.45,
                textinfo="label+percent",
                hoverinfo="label+value+percent",
            )
        ]
    )
    fig.update_layout(title="Risk Level Distribution", showlegend=True)
    return _apply_defaults(fig)


# ── Bar charts ──────────────────────────────────────────────────────────

def transaction_type_bar(type_data: dict[str, int] | list[dict[str, Any]]) -> go.Figure:
    """Create a bar chart showing counts per transaction type.

    Args:
        type_data: Either ``{type_name: count}`` dict or list of
                   ``{"type": ..., "count": ...}`` dicts.

    Returns:
        Plotly ``Figure``.
    """
    if isinstance(type_data, list):
        labels = [d.get("type", d.get("transaction_type", "")) for d in type_data]
        values = [d.get("count", d.get("total", 0)) for d in type_data]
    else:
        labels = list(type_data.keys())
        values = list(type_data.values())

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=BRAND_BLUE,
                text=values,
                textposition="auto",
            )
        ]
    )
    fig.update_layout(
        title="Transactions by Type",
        xaxis_title="Type",
        yaxis_title="Count",
    )
    return _apply_defaults(fig)


def feature_importance_bar(importance_data: dict[str, float] | list[dict[str, Any]]) -> go.Figure:
    """Create a horizontal bar chart for feature importances.

    Args:
        importance_data: Either ``{feature_name: importance}`` dict or list of
                         ``{"feature": ..., "importance": ...}`` dicts.

    Returns:
        Plotly ``Figure``.
    """
    if isinstance(importance_data, list):
        features = [d.get("feature", "") for d in importance_data]
        importances = [d.get("importance", 0.0) for d in importance_data]
    else:
        features = list(importance_data.keys())
        importances = list(importance_data.values())

    # Sort ascending so most important is at the top in horizontal layout
    sorted_pairs = sorted(zip(importances, features))
    importances, features = zip(*sorted_pairs) if sorted_pairs else ([], [])

    fig = go.Figure(
        data=[
            go.Bar(
                x=list(importances),
                y=list(features),
                orientation="h",
                marker_color=BRAND_INDIGO,
            )
        ]
    )
    fig.update_layout(
        title="Feature Importance",
        xaxis_title="Importance",
        yaxis_title="Feature",
        height=max(350, len(features) * 28),
    )
    return _apply_defaults(fig)


def metrics_comparison_bar(metrics_data: dict[str, float]) -> go.Figure:
    """Create a grouped bar chart comparing model evaluation metrics.

    Args:
        metrics_data: ``{metric_name: value}`` mapping.

    Returns:
        Plotly ``Figure``.
    """
    labels = list(metrics_data.keys())
    values = list(metrics_data.values())

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=[BRAND_BLUE, BRAND_INDIGO, LEGIT_COLOR, MEDIUM_RISK_COLOR, FRAUD_COLOR][
                    : len(labels)
                ],
                text=[f"{v:.3f}" for v in values],
                textposition="auto",
            )
        ]
    )
    fig.update_layout(
        title="Model Evaluation Metrics",
        xaxis_title="Metric",
        yaxis_title="Score",
        yaxis=dict(range=[0, 1.05]),
    )
    return _apply_defaults(fig)


# ── Line / timeline charts ─────────────────────────────────────────────

def volume_timeline(step_data: list[dict[str, Any]]) -> go.Figure:
    """Create a line chart of transaction volume over simulation steps.

    Args:
        step_data: List of ``{"step": int, "count": int}`` dicts.

    Returns:
        Plotly ``Figure``.
    """
    steps = [d.get("step", 0) for d in step_data]
    counts = [d.get("count", d.get("total", 0)) for d in step_data]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=steps,
                y=counts,
                mode="lines",
                line=dict(color=BRAND_BLUE, width=2),
                fill="tozeroy",
                fillcolor="rgba(59,130,246,0.1)",
            )
        ]
    )
    fig.update_layout(
        title="Transaction Volume Over Time",
        xaxis_title="Step",
        yaxis_title="Transaction Count",
    )
    return _apply_defaults(fig)


# ── Heatmap ─────────────────────────────────────────────────────────────

def confusion_matrix_heatmap(cm_data: list[list[int]] | dict[str, Any]) -> go.Figure:
    """Create a heatmap for a binary confusion matrix.

    Args:
        cm_data: Either a 2×2 nested list ``[[TN, FP], [FN, TP]]`` or a dict
                 with keys ``tn``, ``fp``, ``fn``, ``tp``.

    Returns:
        Plotly ``Figure``.
    """
    if isinstance(cm_data, dict):
        z = [
            [cm_data.get("tn", 0), cm_data.get("fp", 0)],
            [cm_data.get("fn", 0), cm_data.get("tp", 0)],
        ]
    else:
        z = cm_data

    labels = ["Legitimate", "Fraud"]

    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=labels,
            y=labels,
            colorscale="Blues",
            text=z,
            texttemplate="%{text:,}",
            hovertemplate="Actual: %{y}<br>Predicted: %{x}<br>Count: %{z:,}<extra></extra>",
        )
    )
    fig.update_layout(
        title="Confusion Matrix",
        xaxis_title="Predicted",
        yaxis_title="Actual",
        height=400,
    )
    return _apply_defaults(fig)


# ── Histogram ───────────────────────────────────────────────────────────

def amount_distribution_histogram(
    amounts: list[float],
    label: str = "All Transactions",
    color: str = BRAND_BLUE,
    nbins: int = 50,
) -> go.Figure:
    """Create a histogram of transaction amounts.

    Args:
        amounts: List of transaction amounts.
        label: Trace name for the legend.
        color: Bar colour.
        nbins: Number of bins.

    Returns:
        Plotly ``Figure``.
    """
    fig = go.Figure(
        data=[
            go.Histogram(
                x=amounts,
                nbinsx=nbins,
                marker_color=color,
                name=label,
                opacity=0.75,
            )
        ]
    )
    fig.update_layout(
        title="Transaction Amount Distribution",
        xaxis_title="Amount",
        yaxis_title="Count",
        bargap=0.05,
    )
    return _apply_defaults(fig)


def amount_distribution_overlay(
    fraud_amounts: list[float],
    legit_amounts: list[float],
    nbins: int = 50,
) -> go.Figure:
    """Create an overlaid histogram comparing fraud vs. legitimate amounts.

    Args:
        fraud_amounts: Amounts for fraudulent transactions.
        legit_amounts: Amounts for legitimate transactions.
        nbins: Number of bins.

    Returns:
        Plotly ``Figure``.
    """
    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=legit_amounts,
            nbinsx=nbins,
            marker_color=LEGIT_COLOR,
            name="Legitimate",
            opacity=0.6,
        )
    )
    fig.add_trace(
        go.Histogram(
            x=fraud_amounts,
            nbinsx=nbins,
            marker_color=FRAUD_COLOR,
            name="Fraud",
            opacity=0.6,
        )
    )
    fig.update_layout(
        title="Amount Distribution: Fraud vs Legitimate",
        xaxis_title="Amount",
        yaxis_title="Count",
        barmode="overlay",
        bargap=0.05,
    )
    return _apply_defaults(fig)
