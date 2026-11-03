"""
BankShield Dashboard – Overview Page.

Displays high-level KPIs, transaction volume trends, and distribution charts.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from dashboard.components.api_client import BankShieldAPI
from dashboard.components.charts import (
    kpi_card,
    volume_timeline,
    transaction_type_bar,
    risk_distribution_pie,
)


def _format_currency(value: float | int) -> str:
    """Format a number as a compact currency string."""
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:,.2f}B"
    if value >= 1_000_000:
        return f"${value / 1_000_000:,.2f}M"
    if value >= 1_000:
        return f"${value / 1_000:,.1f}K"
    return f"${value:,.2f}"


def render_overview(api: BankShieldAPI) -> None:
    """Render the Overview page.

    Args:
        api: Initialised :class:`BankShieldAPI` client.
    """
    st.header("📊 Overview")
    st.caption("High-level summary of the BankShield dataset and predictions.")

    # ── Fetch data ──────────────────────────────────────────────────────
    summary = api.get_summary()

    if summary is None:
        st.warning(
            "⚠️ Could not reach the API. "
            "Make sure the backend server is running and try again."
        )
        return

    # Guard against empty datasets
    total_transactions = summary.get("total_transactions", 0)
    if total_transactions == 0:
        st.info("📭 No data available. Run the ETL pipeline first.")
        return

    total_volume = summary.get("total_volume", 0)
    fraud_count = summary.get("fraud_count", 0)
    fraud_rate = summary.get("fraud_rate", 0.0)
    high_risk = summary.get("high_risk_count", summary.get("high_risk_predictions", 0))
    risk_distribution: dict[str, int] = summary.get("risk_distribution", {})
    type_distribution = summary.get("type_distribution", summary.get("transaction_types", []))

    # ── KPI row ─────────────────────────────────────────────────────────
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        kpi_card("Total Transactions", f"{total_transactions:,}")
    with k2:
        kpi_card("Total Volume", _format_currency(total_volume))
    with k3:
        kpi_card("Fraud Count", f"{fraud_count:,}")
    with k4:
        kpi_card("Fraud Rate", f"{fraud_rate:.2f}%")
    with k5:
        kpi_card("High Risk Predictions", f"{high_risk:,}")

    st.divider()

    # ── Volume timeline ─────────────────────────────────────────────────
    step_data = api.get_volume_by_step()
    if step_data:
        st.plotly_chart(volume_timeline(step_data), use_container_width=True)
    else:
        st.info("Volume timeline data is not available.")

    # ── Distribution columns ────────────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        if type_distribution:
            st.plotly_chart(transaction_type_bar(type_distribution), use_container_width=True)
        else:
            st.info("Transaction type data is not available.")

    with col_right:
        if risk_distribution:
            st.plotly_chart(risk_distribution_pie(risk_distribution), use_container_width=True)
        else:
            st.info("Risk distribution data is not available.")
