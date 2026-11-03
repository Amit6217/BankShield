"""
BankShield Dashboard – Transaction Explorer Page.

Browse, filter, and inspect individual transactions with pagination.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from dashboard.components.api_client import BankShieldAPI


# ── Constants ────────────────────────────────────────────────────────────
_TRANSACTION_TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
_PAGE_SIZE_DEFAULT = 50


def render_transactions(api: BankShieldAPI) -> None:
    """Render the Transaction Explorer page.

    Args:
        api: Initialised :class:`BankShieldAPI` client.
    """
    st.header("🔍 Transaction Explorer")
    st.caption("Browse and filter transactions from the BankShield dataset.")

    # ── Sidebar / expander filters ──────────────────────────────────────
    with st.expander("🔎 Filters", expanded=True):
        filter_cols = st.columns([2, 2, 2, 1])

        with filter_cols[0]:
            selected_types = st.multiselect(
                "Transaction Type",
                options=_TRANSACTION_TYPES,
                default=[],
                help="Leave empty for all types.",
            )

        with filter_cols[1]:
            amount_range = st.slider(
                "Amount Range",
                min_value=0.0,
                max_value=10_000_000.0,
                value=(0.0, 10_000_000.0),
                step=1000.0,
                format="$%,.0f",
            )

        with filter_cols[2]:
            step_range = st.slider(
                "Step Range",
                min_value=0,
                max_value=743,
                value=(0, 743),
                step=1,
            )

        with filter_cols[3]:
            fraud_only = st.checkbox("Fraud only", value=False)

    # ── Build filter params ─────────────────────────────────────────────
    filters: dict[str, Any] = {}
    if selected_types:
        filters["type"] = ",".join(selected_types)
    if amount_range != (0.0, 10_000_000.0):
        filters["amount_min"] = amount_range[0]
        filters["amount_max"] = amount_range[1]
    if step_range != (0, 743):
        filters["step_min"] = step_range[0]
        filters["step_max"] = step_range[1]
    if fraud_only:
        filters["is_fraud"] = 1

    # ── Pagination state ────────────────────────────────────────────────
    if "txn_page" not in st.session_state:
        st.session_state.txn_page = 1

    page = st.session_state.txn_page

    # ── Fetch data ──────────────────────────────────────────────────────
    result = api.get_transactions(page=page, page_size=_PAGE_SIZE_DEFAULT, filters=filters)

    if result is None:
        st.warning(
            "⚠️ Could not reach the API. "
            "Make sure the backend server is running and try again."
        )
        return

    items: list[dict] = result.get("items", [])
    total: int = result.get("total", 0)
    current_page: int = result.get("page", page)
    page_size: int = result.get("page_size", _PAGE_SIZE_DEFAULT)
    total_pages = max(1, (total + page_size - 1) // page_size)

    st.markdown(f"**{total:,}** matching transactions")

    if not items:
        st.info("📭 No transactions match the current filters.")
        return

    # ── Data table ──────────────────────────────────────────────────────
    df = pd.DataFrame(items)
    display_columns = [
        c
        for c in [
            "id",
            "step",
            "type",
            "transaction_type",
            "amount",
            "nameOrig",
            "name_orig",
            "nameDest",
            "name_dest",
            "oldbalanceOrg",
            "old_balance_org",
            "newbalanceOrig",
            "new_balance_orig",
            "oldbalanceDest",
            "old_balance_dest",
            "newbalanceDest",
            "new_balance_dest",
            "isFraud",
            "is_fraud",
        ]
        if c in df.columns
    ]
    if display_columns:
        st.dataframe(df[display_columns], use_container_width=True, hide_index=True)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

    # ── Pagination controls ─────────────────────────────────────────────
    pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
    with pcol1:
        if st.button("⬅️ Previous", disabled=(current_page <= 1)):
            st.session_state.txn_page = max(1, current_page - 1)
            st.rerun()
    with pcol2:
        st.markdown(
            f"<div style='text-align:center'>Page **{current_page}** of **{total_pages}**</div>",
            unsafe_allow_html=True,
        )
    with pcol3:
        if st.button("Next ➡️", disabled=(current_page >= total_pages)):
            st.session_state.txn_page = current_page + 1
            st.rerun()

    # ── Detail expander ─────────────────────────────────────────────────
    st.subheader("Transaction Details")
    if items:
        id_col = "id" if "id" in df.columns else df.columns[0]
        selected_id = st.selectbox(
            "Select a transaction to inspect",
            options=df[id_col].tolist(),
            format_func=lambda x: f"Transaction #{x}",
        )
        if selected_id is not None:
            detail = api.get_transaction(selected_id)
            if detail is None:
                # Fallback to local row
                detail = df[df[id_col] == selected_id].to_dict(orient="records")
                detail = detail[0] if detail else None
            if detail:
                with st.expander(f"📝 Details for Transaction #{selected_id}", expanded=True):
                    dcol1, dcol2 = st.columns(2)
                    keys = list(detail.keys())
                    mid = len(keys) // 2
                    with dcol1:
                        for k in keys[:mid]:
                            st.markdown(f"**{k}:** `{detail[k]}`")
                    with dcol2:
                        for k in keys[mid:]:
                            st.markdown(f"**{k}:** `{detail[k]}`")
