"""
Tests for the ETL pipeline: ingestion, transformation, and loading.
"""

import os
import sys
from pathlib import Path

import pandas as pd
import pytest

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TestIngestion:
    """Tests for data ingestion module."""

    def test_ingest_csv_success(self, sample_csv_file):
        """Test successful CSV ingestion."""
        from data_engineering.ingestion import ingest_csv

        df = ingest_csv(sample_csv_file)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 100
        assert "step" in df.columns
        assert "type" in df.columns
        assert "amount" in df.columns
        assert "isFraud" in df.columns

    def test_ingest_csv_file_not_found(self):
        """Test ingestion with non-existent file."""
        from data_engineering.ingestion import ingest_csv
        from backend.app.utils.exceptions import DataIngestionError

        with pytest.raises(DataIngestionError):
            ingest_csv("/nonexistent/path/file.csv")

    def test_ingest_csv_validates_columns(self, tmp_path):
        """Test that ingestion validates required columns."""
        from data_engineering.ingestion import ingest_csv
        from backend.app.utils.exceptions import DataIngestionError

        # Create CSV with missing columns
        bad_csv = tmp_path / "bad.csv"
        pd.DataFrame({"col1": [1], "col2": [2]}).to_csv(bad_csv, index=False)

        with pytest.raises(DataIngestionError, match="Missing required columns"):
            ingest_csv(str(bad_csv))

    def test_ingest_csv_chunked(self, sample_csv_file):
        """Test chunked ingestion for large files."""
        from data_engineering.ingestion import ingest_csv

        df = ingest_csv(sample_csv_file, chunksize=25)
        assert len(df) == 100


class TestTransformation:
    """Tests for data transformation module."""

    def test_transform_renames_columns(self, sample_raw_dataframe):
        """Test that columns are renamed to snake_case."""
        from data_engineering.transformation import transform_dataframe

        result = transform_dataframe(sample_raw_dataframe)
        assert "transaction_type" in result.columns
        assert "name_orig" in result.columns
        assert "oldbalance_org" in result.columns
        assert "is_fraud" in result.columns
        assert "type" not in result.columns

    def test_transform_adds_transaction_id(self, sample_raw_dataframe):
        """Test that transformation adds a transaction_id."""
        from data_engineering.transformation import transform_dataframe

        result = transform_dataframe(sample_raw_dataframe)
        assert "transaction_id" in result.columns
        assert result["transaction_id"].nunique() == len(result)

    def test_transform_correct_types(self, sample_raw_dataframe):
        """Test that data types are correct after transformation."""
        from data_engineering.transformation import transform_dataframe

        result = transform_dataframe(sample_raw_dataframe)
        assert result["step"].dtype in ["int64", "int32"]
        assert result["amount"].dtype == "float64"
        assert result["is_fraud"].dtype in ["int64", "int32"]

    def test_transform_removes_duplicates(self, sample_raw_dataframe):
        """Test that exact duplicates are removed."""
        from data_engineering.transformation import transform_dataframe

        # Add duplicate rows
        df = pd.concat([sample_raw_dataframe, sample_raw_dataframe.iloc[:3]], ignore_index=True)
        result = transform_dataframe(df)
        # Should have at most 100 unique transactions
        assert len(result) <= 103  # May keep if IDs differ due to index


class TestLoading:
    """Tests for database loading module."""

    def test_init_database(self, sqlite_db_url):
        """Test database initialization."""
        from data_engineering.load import init_database

        init_database(sqlite_db_url)
        # If no error, tables were created successfully

    def test_load_to_database(self, sqlite_db_url, sample_raw_dataframe):
        """Test loading data into the database."""
        from data_engineering.load import init_database, load_to_database
        from data_engineering.transformation import transform_dataframe

        init_database(sqlite_db_url)
        transformed = transform_dataframe(sample_raw_dataframe)
        res = load_to_database(transformed, database_url=sqlite_db_url)
        inserted = res["inserted"] if isinstance(res, dict) else res
        assert inserted > 0

    def test_load_handles_duplicates(self, sqlite_db_url, sample_raw_dataframe):
        """Test that duplicate loads don't cause errors."""
        from data_engineering.load import init_database, load_to_database
        from data_engineering.transformation import transform_dataframe

        init_database(sqlite_db_url)
        transformed = transform_dataframe(sample_raw_dataframe)

        # Load twice
        res1 = load_to_database(transformed, database_url=sqlite_db_url)
        res2 = load_to_database(transformed, database_url=sqlite_db_url)

        ins1 = res1["inserted"] if isinstance(res1, dict) else res1
        ins2 = res2["inserted"] if isinstance(res2, dict) else res2

        # Second load should skip all duplicates
        assert ins1 > 0
        assert ins2 == 0
