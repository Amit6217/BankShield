"""
BankShield Tests - Shared fixtures and configuration.
"""

import os
import sys
from pathlib import Path

import pytest
import pandas as pd
import numpy as np

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def sample_raw_dataframe():
    """Create a small sample DataFrame mimicking raw PaySim data."""
    np.random.seed(42)
    n = 100

    types = np.random.choice(
        ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"],
        size=n,
        p=[0.35, 0.15, 0.35, 0.05, 0.10],
    )
    amounts = np.random.lognormal(mean=10, sigma=2, size=n).round(2)
    old_bal_org = np.random.lognormal(mean=11, sigma=2, size=n).round(2)

    df = pd.DataFrame({
        "step": np.random.randint(1, 744, size=n),
        "type": types,
        "amount": amounts,
        "nameOrig": [f"C{i:010d}" for i in range(n)],
        "oldbalanceOrg": old_bal_org,
        "newbalanceOrig": np.maximum(0, old_bal_org - amounts).round(2),
        "nameDest": [f"M{i:010d}" for i in range(n)],
        "oldbalanceDest": np.random.lognormal(mean=10, sigma=2, size=n).round(2),
        "newbalanceDest": np.random.lognormal(mean=10, sigma=2, size=n).round(2),
        "isFraud": np.zeros(n, dtype=int),
        "isFlaggedFraud": np.zeros(n, dtype=int),
    })

    # Set ~5 records as fraud (TRANSFER or CASH_OUT only)
    fraud_eligible = df[df["type"].isin(["TRANSFER", "CASH_OUT"])].index[:5]
    df.loc[fraud_eligible, "isFraud"] = 1

    return df


@pytest.fixture
def sample_transformed_dataframe(sample_raw_dataframe):
    """Create a transformed DataFrame with snake_case columns."""
    df = sample_raw_dataframe.copy()
    df = df.rename(columns={
        "type": "transaction_type",
        "nameOrig": "name_orig",
        "oldbalanceOrg": "oldbalance_org",
        "newbalanceOrig": "newbalance_org",
        "nameDest": "name_dest",
        "oldbalanceDest": "oldbalance_dest",
        "newbalanceDest": "newbalance_dest",
        "isFraud": "is_fraud",
        "isFlaggedFraud": "is_flagged_fraud",
    })
    df["transaction_id"] = [f"txn_{i:06d}" for i in range(len(df))]
    return df


@pytest.fixture
def sample_csv_file(tmp_path, sample_raw_dataframe):
    """Save sample data to a temporary CSV file."""
    csv_path = tmp_path / "test_paysim.csv"
    sample_raw_dataframe.to_csv(csv_path, index=False)
    return str(csv_path)


@pytest.fixture
def sqlite_db_url(tmp_path):
    """Provide a temporary SQLite database URL."""
    db_path = tmp_path / "test_bankshield.db"
    return f"sqlite:///{db_path}"
