"""End-to-End PaySim ETL Module: Ingest -> Validate -> Transform -> Load.

Supports loading into PostgreSQL (when DATABASE_URL is configured, e.g. via
Docker Compose) or local SQLite fallback for zero-config execution.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:
    from backend.db import ARTIFACTS_DIR, get_database_url, get_engine, load_transactions_dataframe
except ImportError:
    from db import ARTIFACTS_DIR, get_database_url, get_engine, load_transactions_dataframe

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
REQUIRED_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
    "BankID",
]
VALID_TYPES = {"PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT"}


def ingest_paysim_shards() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ingest raw PaySim train and test Parquet shards from `data/`."""
    train_files = sorted(DATA_DIR.glob("train-*.parquet"))
    test_files = sorted(DATA_DIR.glob("test-*.parquet"))
    if not train_files or not test_files:
        raise FileNotFoundError(f"Expected PaySim parquet shards inside {DATA_DIR}")
    df_train = pd.concat([pd.read_parquet(p) for p in train_files], ignore_index=True)
    df_test = pd.concat([pd.read_parquet(p) for p in test_files], ignore_index=True)
    return df_train, df_test


def validate_paysim_data(df_all: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Validate schema, missing values, domain enums, and numeric constraints."""
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df_all.columns]
    if missing_cols:
        raise ValueError(f"Missing required PaySim columns: {missing_cols}")

    total_ingested = int(len(df_all))
    null_counts = {col: int(df_all[col].isna().sum()) for col in REQUIRED_COLUMNS}
    total_nulls = sum(null_counts.values())

    invalid_type_count = int((~df_all["type"].isin(VALID_TYPES)).sum())
    negative_amount_count = int((df_all["amount"] < 0).sum())
    invalid_step_count = int(((df_all["step"] < 1) | (df_all["step"] > 744)).sum())
    negative_balance_count = int(
        (
            (df_all["oldbalanceOrg"] < 0)
            | (df_all["newbalanceOrig"] < 0)
            | (df_all["oldbalanceDest"] < 0)
            | (df_all["newbalanceDest"] < 0)
        ).sum()
    )

    valid_mask = (
        df_all["type"].isin(VALID_TYPES)
        & (df_all["amount"] >= 0)
        & (df_all["step"] >= 1)
        & (df_all["step"] <= 744)
        & (df_all["oldbalanceOrg"] >= 0)
        & (df_all["newbalanceOrig"] >= 0)
        & (df_all["oldbalanceDest"] >= 0)
        & (df_all["newbalanceDest"] >= 0)
        & df_all[REQUIRED_COLUMNS].notna().all(axis=1)
    )
    cleaned = df_all.loc[valid_mask].copy() if not valid_mask.all() else df_all

    report = {
        "totalIngestedRows": total_ingested,
        "validRows": int(len(cleaned)),
        "quarantinedRows": total_ingested - int(len(cleaned)),
        "schemaValid": True,
        "nullValuesFound": total_nulls,
        "invalidTypeCount": invalid_type_count,
        "negativeAmountCount": negative_amount_count,
        "invalidStepCount": invalid_step_count,
        "negativeBalanceCount": negative_balance_count,
        "targetDatabase": "PostgreSQL" if "postgresql" in get_database_url() else "SQLite (Local Fallback)",
    }
    return cleaned, report


def transform_for_storage(
    df_test: pd.DataFrame,
    y_prob: np.ndarray,
    classify_fn: Any,
    tier_fn: Any,
    limit: int = 50_000,
) -> pd.DataFrame:
    """Transform scored test transactions into normalized storage records."""
    df = df_test.copy()
    df["riskProb"] = y_prob
    df["riskScore"] = np.round(y_prob * 100.0, 2)

    priority_mask = (df["isFraud"] == 1) | (df["isFlaggedFraud"] == 1) | (df["riskProb"] >= 0.15)
    df_priority = df.loc[priority_mask]
    remaining_slots = max(0, limit - len(df_priority))
    df_rest = df.loc[~priority_mask]
    if len(df_rest) > remaining_slots:
        df_rest = df_rest.sample(n=remaining_slots, random_state=42)

    df_store = pd.concat([df_priority, df_rest], ignore_index=True)
    df_store = df_store.sort_values(["step", "riskScore"], ascending=[True, False]).reset_index(drop=True)

    df_store["tx_id"] = [f"PS-{100000 + i}" for i in range(len(df_store))]
    df_store["day"] = ((df_store["step"] - 1) // 24 + 1).astype(int)
    df_store["hour"] = (df_store["step"] % 24).astype(int)
    df_store["origBalanceError"] = np.round(df_store["oldbalanceOrg"] - df_store["amount"] - df_store["newbalanceOrig"], 2)
    df_store["destBalanceError"] = np.round(df_store["oldbalanceDest"] + df_store["amount"] - df_store["newbalanceDest"], 2)
    df_store["riskTier"] = [tier_fn(s) for s in df_store["riskScore"]]
    df_store["patternTag"] = [
        classify_fn(t, a, oo, no, od, nd, rp)
        for t, a, oo, no, od, nd, rp in zip(
            df_store["type"],
            df_store["amount"],
            df_store["oldbalanceOrg"],
            df_store["newbalanceOrig"],
            df_store["oldbalanceDest"],
            df_store["newbalanceDest"],
            df_store["riskProb"],
        )
    ]
    df_store["triageStatus"] = "UNREVIEWED"
    df_store["bankId"] = df_store["BankID"].astype(int)

    cols = [
        "tx_id",
        "step",
        "day",
        "hour",
        "type",
        "amount",
        "nameOrig",
        "oldbalanceOrg",
        "newbalanceOrig",
        "nameDest",
        "oldbalanceDest",
        "newbalanceDest",
        "isFraud",
        "isFlaggedFraud",
        "bankId",
        "riskScore",
        "riskProb",
        "riskTier",
        "patternTag",
        "origBalanceError",
        "destBalanceError",
        "triageStatus",
    ]
    return df_store[cols]


def load_to_database(df_store: pd.DataFrame, validation_report: dict[str, Any]) -> None:
    """Persist ETL validation report and load records into PostgreSQL or SQLite."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    engine = get_engine()
    loaded = load_transactions_dataframe(engine, df_store, replace=True)
    validation_report["loadedTransactions"] = loaded
    with open(ARTIFACTS_DIR / "etl_validation_report.json", "w", encoding="utf-8") as f:
        json.dump(validation_report, f, indent=2)
    print(f"ETL loaded {loaded:,} validated transactions into {validation_report['targetDatabase']}.")
