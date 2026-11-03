"""
Tests for ML feature engineering module.
"""

import sys
from pathlib import Path

import pandas as pd
import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TestFeatureEngineering:
    """Tests for feature engineering."""

    def test_engineer_features_output_columns(self, sample_transformed_dataframe):
        """Test that engineered features contain expected columns."""
        from ml.feature_engineering import engineer_features, get_feature_columns

        result = engineer_features(sample_transformed_dataframe)
        expected_cols = get_feature_columns()

        for col in expected_cols:
            assert col in result.columns, f"Missing feature: {col}"

    def test_no_target_leakage(self, sample_transformed_dataframe):
        """Test that target and post-transaction columns are excluded."""
        from ml.feature_engineering import engineer_features, get_feature_columns

        feature_cols = get_feature_columns()

        # These should NOT be in features
        forbidden = ["is_fraud", "is_flagged_fraud", "newbalance_org", "newbalance_dest",
                      "name_orig", "name_dest"]
        for col in forbidden:
            assert col not in feature_cols, f"Forbidden feature found: {col}"

    def test_amount_ratio_safe_division(self, sample_transformed_dataframe):
        """Test that amount ratios handle zero balances safely."""
        from ml.feature_engineering import engineer_features

        df = sample_transformed_dataframe.copy()
        df.loc[0, "oldbalance_org"] = 0
        df.loc[1, "oldbalance_dest"] = 0

        result = engineer_features(df)
        assert not result["amount_ratio_org"].isna().any()
        assert not result["amount_ratio_dest"].isna().any()
        assert np.isfinite(result["amount_ratio_org"].values).all()
        assert np.isfinite(result["amount_ratio_dest"].values).all()

    def test_binary_features(self, sample_transformed_dataframe):
        """Test that binary features are 0 or 1."""
        from ml.feature_engineering import engineer_features

        df = sample_transformed_dataframe.copy()
        df.loc[0, "oldbalance_org"] = 0

        result = engineer_features(df)
        assert set(result["is_balance_org_zero"].unique()).issubset({0, 1})
        assert set(result["is_balance_dest_zero"].unique()).issubset({0, 1})
        assert set(result["is_large_transaction"].unique()).issubset({0, 1})

    def test_target_preserved_when_present(self, sample_transformed_dataframe):
        """Test that the target column is preserved when present."""
        from ml.feature_engineering import engineer_features

        result = engineer_features(sample_transformed_dataframe)
        assert "is_fraud" in result.columns

    def test_no_nan_values(self, sample_transformed_dataframe):
        """Test that no NaN values are in engineered features."""
        from ml.feature_engineering import engineer_features, get_feature_columns

        result = engineer_features(sample_transformed_dataframe)
        for col in get_feature_columns():
            assert not result[col].isna().any(), f"NaN found in {col}"
