"""
Tests for data validation module.
"""

import sys
from pathlib import Path

import pandas as pd
import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TestValidation:
    """Tests for the data validation module."""

    def test_validate_clean_data(self, sample_raw_dataframe):
        """Test validation of clean data passes."""
        from data_engineering.validation import validate_dataframe

        clean_df, report = validate_dataframe(sample_raw_dataframe)
        assert len(clean_df) > 0
        assert report["total_records"] == 100
        assert report["valid_records"] > 0

    def test_validate_detects_missing_values(self, sample_raw_dataframe):
        """Test that missing values are detected."""
        from data_engineering.validation import validate_dataframe

        df = sample_raw_dataframe.copy()
        df.loc[0, "amount"] = np.nan
        df.loc[1, "type"] = None

        clean_df, report = validate_dataframe(df)
        assert report["missing_value_counts"]["amount"] >= 1
        assert report["missing_value_counts"]["type"] >= 1

    def test_validate_detects_negative_amounts(self, sample_raw_dataframe):
        """Test that negative amounts are flagged."""
        from data_engineering.validation import validate_dataframe

        df = sample_raw_dataframe.copy()
        df.loc[0, "amount"] = -100.0
        df.loc[1, "amount"] = -50.0

        clean_df, report = validate_dataframe(df)
        failures = [f for f in report["validation_failures"] if f["check"] == "negative_amounts"]
        assert len(failures) > 0
        assert failures[0]["count"] >= 2

    def test_validate_detects_invalid_types(self, sample_raw_dataframe):
        """Test that invalid transaction types are flagged."""
        from data_engineering.validation import validate_dataframe

        df = sample_raw_dataframe.copy()
        df.loc[0, "type"] = "INVALID_TYPE"
        df.loc[1, "type"] = "UNKNOWN"

        clean_df, report = validate_dataframe(df)
        failures = [f for f in report["validation_failures"] if f["check"] == "invalid_transaction_types"]
        assert len(failures) > 0

    def test_validate_detects_duplicates(self, sample_raw_dataframe):
        """Test that duplicate rows are detected."""
        from data_engineering.validation import validate_dataframe

        df = pd.concat([sample_raw_dataframe, sample_raw_dataframe.iloc[:5]], ignore_index=True)

        clean_df, report = validate_dataframe(df)
        assert report["duplicate_records"] >= 5

    def test_validate_report_structure(self, sample_raw_dataframe):
        """Test that the validation report has required fields."""
        from data_engineering.validation import validate_dataframe

        clean_df, report = validate_dataframe(sample_raw_dataframe)

        required_keys = [
            "total_records",
            "valid_records",
            "invalid_records",
            "duplicate_records",
            "missing_value_counts",
            "validation_failures",
        ]
        for key in required_keys:
            assert key in report, f"Missing key: {key}"

    def test_validate_saves_report(self, sample_raw_dataframe, tmp_path):
        """Test that validation report can be saved."""
        from data_engineering.validation import validate_dataframe, save_validation_report

        _, report = validate_dataframe(sample_raw_dataframe)
        output_path = tmp_path / "validation_report.json"
        save_validation_report(report, str(output_path))
        assert output_path.exists()
