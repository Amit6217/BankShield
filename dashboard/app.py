"""
BankShield Streamlit Dashboard Application.

Interactive financial analytics and fraud detection dashboard.
"""

import os
import sys
from pathlib import Path
import streamlit as st

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.components.api_client import BankShieldAPI
from dashboard.pages.overview import render_overview
from dashboard.pages.transactions import render_transactions
from dashboard.pages.fraud_analysis import render_fraud_analysis
from dashboard.pages.model_performance import render_model_performance
from dashboard.pages.live_prediction import render_live_prediction


def setup_page():
    """Configure Streamlit page layout and appearance."""
    st.set_page_config(
        page_title="BankShield - Fraud Detection & Analytics",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def main():
    setup_page()

    # Determine backend API URL
    api_url = os.getenv("API_BASE_URL", "http://localhost:8000")
    api = BankShieldAPI(base_url=api_url)

    # Sidebar branding and navigation
    st.sidebar.title("🛡️ BankShield")
    st.sidebar.caption("Financial Intelligence & Fraud Risk Platform")

    # API Status check in sidebar
    health_data = api.get_health()
    if health_data and health_data.get("status") == "healthy":
        st.sidebar.success("● API Connected", icon="🟢")
    else:
        st.sidebar.error("● API Disconnected (Start FastAPI server)", icon="🔴")

    nav_selection = st.sidebar.radio(
        "Navigation",
        [
            "Overview",
            "Transaction Explorer",
            "Fraud Analysis",
            "Model Performance",
            "Live Prediction",
        ],
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        """
        **System Disclaimer**:  
        *This platform is an educational and research prototype trained on synthetic PaySim transaction data. Not intended for direct production financial decisions.*
        """
    )
    st.sidebar.caption("BankShield v1.0.0 | © 2026")

    # Route navigation
    if nav_selection == "Overview":
        render_overview(api)
    elif nav_selection == "Transaction Explorer":
        render_transactions(api)
    elif nav_selection == "Fraud Analysis":
        render_fraud_analysis(api)
    elif nav_selection == "Model Performance":
        render_model_performance(api)
    elif nav_selection == "Live Prediction":
        render_live_prediction(api)


if __name__ == "__main__":
    main()
