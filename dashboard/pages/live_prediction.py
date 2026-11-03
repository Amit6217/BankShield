"""
BankShield Dashboard – Live Prediction Page.

Interactive form that sends transactions to the prediction API and displays results.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import streamlit as st

from dashboard.components.api_client import BankShieldAPI


_TRANSACTION_TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]


def _risk_badge(risk_level: str) -> str:
    """Return a coloured HTML badge for the given risk level."""
    color_map = {
        "HIGH": "#EF4444",
        "MEDIUM": "#F59E0B",
        "LOW": "#22C55E",
    }
    bg = color_map.get(risk_level.upper(), "#6B7280")
    return (
        f'<span style="background-color:{bg};color:#fff;padding:4px 12px;'
        f'border-radius:6px;font-weight:600;font-size:0.9rem;">'
        f"{risk_level.upper()}</span>"
    )


def _prediction_badge(prediction: str) -> str:
    """Return a coloured HTML badge for the prediction label."""
    if prediction.upper() == "FRAUD":
        bg = "#EF4444"
    else:
        bg = "#22C55E"
    return (
        f'<span style="background-color:{bg};color:#fff;padding:6px 16px;'
        f'border-radius:8px;font-weight:700;font-size:1.1rem;">'
        f"{prediction.upper()}</span>"
    )


def render_live_prediction(api: BankShieldAPI) -> None:
    """Render the Live Prediction page.

    Args:
        api: Initialised :class:`BankShieldAPI` client.
    """
    st.header("🔮 Live Prediction")
    st.caption("Submit a transaction and get a real-time fraud prediction from the model.")

    # ── Initialise session state for history ────────────────────────────
    if "prediction_history" not in st.session_state:
        st.session_state.prediction_history: list[dict[str, Any]] = []

    # ── Prediction form ─────────────────────────────────────────────────
    with st.form("prediction_form"):
        st.subheader("Transaction Details")

        form_cols = st.columns(2)

        with form_cols[0]:
            txn_type = st.selectbox(
                "Transaction Type",
                options=_TRANSACTION_TYPES,
                index=0,
                help="Select the type of financial transaction.",
            )
            amount = st.number_input(
                "Amount ($)",
                min_value=0.0,
                max_value=100_000_000.0,
                value=10_000.0,
                step=100.0,
                format="%.2f",
                help="Transaction amount in dollars.",
            )
            step = st.number_input(
                "Step (time period)",
                min_value=0,
                max_value=743,
                value=1,
                step=1,
                help="Simulation step representing ~1 hour.",
            )

        with form_cols[1]:
            origin_balance = st.number_input(
                "Origin Account Balance ($)",
                min_value=0.0,
                max_value=100_000_000.0,
                value=50_000.0,
                step=100.0,
                format="%.2f",
                help="Balance of the sending account before the transaction.",
            )
            dest_balance = st.number_input(
                "Destination Account Balance ($)",
                min_value=0.0,
                max_value=100_000_000.0,
                value=25_000.0,
                step=100.0,
                format="%.2f",
                help="Balance of the receiving account before the transaction.",
            )

        submitted = st.form_submit_button("🛡️ Predict", use_container_width=True)

    # ── Handle submission ───────────────────────────────────────────────
    if submitted:
        payload: dict[str, Any] = {
            "type": txn_type,
            "amount": amount,
            "step": step,
            "oldbalanceOrg": origin_balance,
            "newbalanceOrig": max(0.0, origin_balance - amount),
            "oldbalanceDest": dest_balance,
            "newbalanceDest": dest_balance + amount,
        }

        with st.spinner("Running prediction…"):
            result = api.predict(payload)

        if result is not None:
            st.divider()
            st.subheader("Prediction Result")

            res_cols = st.columns(3)

            with res_cols[0]:
                st.markdown("**Prediction**")
                st.markdown(
                    _prediction_badge(result.get("prediction", "N/A")),
                    unsafe_allow_html=True,
                )

            with res_cols[1]:
                fraud_prob = result.get("fraud_probability", 0.0)
                st.markdown("**Fraud Probability**")
                st.progress(min(fraud_prob, 1.0))
                st.markdown(f"`{fraud_prob:.2%}`")

            with res_cols[2]:
                st.markdown("**Risk Level**")
                st.markdown(
                    _risk_badge(result.get("risk_level", "N/A")),
                    unsafe_allow_html=True,
                )

            # Add to history
            history_entry = {
                "time": datetime.now().strftime("%H:%M:%S"),
                "type": txn_type,
                "amount": f"${amount:,.2f}",
                "prediction": result.get("prediction", "N/A"),
                "probability": f"{result.get('fraud_probability', 0):.4f}",
                "risk": result.get("risk_level", "N/A"),
            }
            st.session_state.prediction_history.insert(0, history_entry)
            # Keep only last 10
            st.session_state.prediction_history = st.session_state.prediction_history[:10]
        else:
            st.error("Prediction failed. Check that the API is running and the model is loaded.")

    # ── Disclaimer ──────────────────────────────────────────────────────
    st.divider()
    st.warning(
        "⚠️ **Disclaimer:** This prediction is based on a model trained on synthetic data "
        "and should not be used for real financial decisions."
    )

    # ── Prediction history ──────────────────────────────────────────────
    if st.session_state.prediction_history:
        st.divider()
        st.subheader("📜 Recent Predictions")
        import pandas as pd

        history_df = pd.DataFrame(st.session_state.prediction_history)
        history_df.columns = ["Time", "Type", "Amount", "Prediction", "Probability", "Risk"]
        st.dataframe(history_df, use_container_width=True, hide_index=True)
