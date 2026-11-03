"""
BankShield Dashboard – Fraud Analysis Page.

Provides in-depth visualisations of fraud patterns, amounts, and feature importances.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from dashboard.components.api_client import BankShieldAPI
from dashboard.components.charts import (
    fraud_distribution_pie,
    transaction_type_bar,
    amount_distribution_overlay,
    amount_distribution_histogram,
    feature_importance_bar,
    volume_timeline,
    FRAUD_COLOR,
    LEGIT_COLOR,
)


def render_fraud_analysis(api: BankShieldAPI) -> None:
    """Render the Fraud Analysis page.

    Args:
        api: Initialised :class:`BankShieldAPI` client.
    """
    st.header("🚨 Fraud Analysis")
    st.caption("Deep dive into fraud patterns across the dataset.")

    # ── Fetch summary data ──────────────────────────────────────────────
    summary = api.get_summary()
    if summary is None:
        st.warning(
            "⚠️ Could not reach the API. "
            "Make sure the backend server is running and try again."
        )
        return

    total = summary.get("total_transactions", 0)
    if total == 0:
        st.info("📭 No data available. Run the ETL pipeline first.")
        return

    fraud_count = summary.get("fraud_count", 0)
    legit_count = total - fraud_count

    # ── Fraud vs Legitimate pie ─────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            fraud_distribution_pie(fraud_count, legit_count),
            use_container_width=True,
        )

    # ── Fraud by transaction type ───────────────────────────────────────
    with col2:
        fraud_by_type = api.get_fraud_by_type()
        if fraud_by_type:
            st.plotly_chart(
                transaction_type_bar(fraud_by_type),
                use_container_width=True,
            )
        else:
            st.info("Fraud-by-type breakdown is not available.")

    st.divider()

    # ── Amount distribution ─────────────────────────────────────────────
    st.subheader("💰 Amount Distribution")

    # Try to get transaction data for histogram
    fraud_txns = api.get_transactions(page=1, page_size=500, filters={"is_fraud": 1})
    legit_txns = api.get_transactions(page=1, page_size=500, filters={"is_fraud": 0})

    fraud_amounts: list[float] = []
    legit_amounts: list[float] = []

    if fraud_txns and fraud_txns.get("items"):
        fraud_amounts = [t.get("amount", 0) for t in fraud_txns["items"]]
    if legit_txns and legit_txns.get("items"):
        legit_amounts = [t.get("amount", 0) for t in legit_txns["items"]]

    if fraud_amounts or legit_amounts:
        st.plotly_chart(
            amount_distribution_overlay(fraud_amounts, legit_amounts),
            use_container_width=True,
        )
    else:
        st.info("Transaction amount data is not available for histogram.")

    st.divider()

    # ── Feature importance ──────────────────────────────────────────────
    st.subheader("🧠 Feature Importance")

    model_info = api.get_model_info()
    if model_info:
        importances = model_info.get("feature_importances", model_info.get("feature_importance"))
        if importances:
            st.plotly_chart(
                feature_importance_bar(importances),
                use_container_width=True,
            )
        else:
            st.info("Feature importance data is not available from the model.")
    else:
        st.info("Model info endpoint is not available.")

    st.divider()

    # ── Fraud trend by step ─────────────────────────────────────────────
    st.subheader("📈 Fraud Trend by Step")

    step_data = api.get_volume_by_step()
    if step_data:
        st.plotly_chart(volume_timeline(step_data), use_container_width=True)
    else:
        st.info("Volume-by-step data is not available.")

    st.divider()

    # ── Summary statistics ──────────────────────────────────────────────
    st.subheader("📋 Summary Statistics")

    fraud_rate = summary.get("fraud_rate", 0.0)
    avg_fraud_amount = summary.get("avg_fraud_amount", 0.0)
    avg_legit_amount = summary.get("avg_legit_amount", 0.0)
    max_fraud_amount = summary.get("max_fraud_amount", 0.0)

    stats_df = pd.DataFrame(
        {
            "Metric": [
                "Total Transactions",
                "Fraudulent Transactions",
                "Legitimate Transactions",
                "Fraud Rate (%)",
                "Avg Fraud Amount",
                "Avg Legitimate Amount",
                "Max Fraud Amount",
            ],
            "Value": [
                f"{total:,}",
                f"{fraud_count:,}",
                f"{legit_count:,}",
                f"{fraud_rate:.4f}%",
                f"${avg_fraud_amount:,.2f}",
                f"${avg_legit_amount:,.2f}",
                f"${max_fraud_amount:,.2f}",
            ],
        }
    )
    st.dataframe(stats_df, use_container_width=True, hide_index=True)
