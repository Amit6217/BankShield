"""
BankShield API Client.

Provides a helper class for communicating with the BankShield FastAPI backend.
All methods handle connection and HTTP errors gracefully.
"""

from typing import Any

import httpx
import streamlit as st


class BankShieldAPI:
    """HTTP client for the BankShield REST API.

    Args:
        base_url: Base URL of the FastAPI backend (e.g. ``http://localhost:8000``).
    """

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = 30.0

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict | list | None:
        """Perform a GET request and return parsed JSON, or *None* on error."""
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(f"{self.base_url}{path}", params=params)
                resp.raise_for_status()
                return resp.json()
        except httpx.ConnectError:
            st.error(
                f"🔌 Cannot connect to the API at **{self.base_url}**. "
                "Make sure the backend server is running."
            )
            return None
        except httpx.HTTPStatusError as exc:
            st.error(f"⚠️ API error {exc.response.status_code}: {exc.response.text}")
            return None
        except httpx.TimeoutException:
            st.error("⏱️ The API request timed out. Please try again later.")
            return None

    def _post(self, path: str, json_data: Any) -> dict | list | None:
        """Perform a POST request and return parsed JSON, or *None* on error."""
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}{path}", json=json_data)
                resp.raise_for_status()
                return resp.json()
        except httpx.ConnectError:
            st.error(
                f"🔌 Cannot connect to the API at **{self.base_url}**. "
                "Make sure the backend server is running."
            )
            return None
        except httpx.HTTPStatusError as exc:
            st.error(f"⚠️ API error {exc.response.status_code}: {exc.response.text}")
            return None
        except httpx.TimeoutException:
            st.error("⏱️ The API request timed out. Please try again later.")
            return None

    # ------------------------------------------------------------------
    # Health & summary
    # ------------------------------------------------------------------

    def get_health(self) -> dict | None:
        """Check API health (``GET /health``)."""
        return self._get("/health")

    def get_summary(self) -> dict | None:
        """Retrieve high-level dataset summary (``GET /summary``)."""
        return self._get("/summary")

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------

    def get_transactions(
        self,
        page: int = 1,
        page_size: int = 50,
        filters: dict[str, Any] | None = None,
    ) -> dict | None:
        """Retrieve a paginated list of transactions (``GET /transactions``).

        Args:
            page: 1-based page number.
            page_size: Number of records per page.
            filters: Optional query-parameter filters (e.g. ``type``, ``is_fraud``).

        Returns:
            JSON response dict with ``items``, ``total``, ``page``, ``page_size`` keys,
            or *None* on error.
        """
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if filters:
            params.update(filters)
        return self._get("/transactions", params=params)

    def get_transaction(self, transaction_id: int) -> dict | None:
        """Retrieve a single transaction by ID (``GET /transactions/{id}``)."""
        return self._get(f"/transactions/{transaction_id}")

    # ------------------------------------------------------------------
    # Predictions
    # ------------------------------------------------------------------

    def predict(self, data: dict[str, Any]) -> dict | None:
        """Submit a single transaction for prediction (``POST /predict``)."""
        return self._post("/predict", json_data=data)

    def predict_batch(self, data: list[dict[str, Any]]) -> dict | None:
        """Submit a batch of transactions for prediction (``POST /predict/batch``)."""
        return self._post("/predict/batch", json_data=data)

    # ------------------------------------------------------------------
    # Model info
    # ------------------------------------------------------------------

    def get_model_info(self) -> dict | None:
        """Get model metadata and evaluation metrics (``GET /model/info``)."""
        return self._get("/model/info")

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------

    def get_fraud_by_type(self) -> dict | list | None:
        """Get fraud counts broken down by transaction type (``GET /analytics/fraud-by-type``)."""
        return self._get("/analytics/fraud-by-type")

    def get_volume_by_step(self) -> dict | list | None:
        """Get transaction volume over simulation steps (``GET /analytics/volume-by-step``)."""
        return self._get("/analytics/volume-by-step")
