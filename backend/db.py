"""Database layer for BankShield supporting PostgreSQL (primary) and SQLite (local fallback)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import (
    Column,
    Float,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    text,
)
from sqlalchemy.engine import Engine

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT_DIR / "backend" / "artifacts"
DEFAULT_SQLITE_PATH = ARTIFACTS_DIR / "transactions.db"

metadata = MetaData()

transactions_table = Table(
    "transactions",
    metadata,
    Column("tx_id", String(32), primary_key=True),
    Column("step", Integer, nullable=False),
    Column("day", Integer, nullable=False),
    Column("hour", Integer, nullable=False),
    Column("type", String(16), nullable=False),
    Column("amount", Float, nullable=False),
    Column("nameOrig", String(32), nullable=False),
    Column("oldbalanceOrg", Float, nullable=False),
    Column("newbalanceOrig", Float, nullable=False),
    Column("nameDest", String(32), nullable=False),
    Column("oldbalanceDest", Float, nullable=False),
    Column("newbalanceDest", Float, nullable=False),
    Column("isFraud", Integer, nullable=False),
    Column("isFlaggedFraud", Integer, nullable=False),
    Column("bankId", Integer, nullable=False),
    Column("riskScore", Float, nullable=False),
    Column("riskProb", Float, nullable=False),
    Column("riskTier", String(16), nullable=False),
    Column("patternTag", String(64), nullable=False),
    Column("origBalanceError", Float, nullable=False),
    Column("destBalanceError", Float, nullable=False),
    Column("triageStatus", String(16), nullable=False, default="UNREVIEWED"),
    Index("idx_risk_score", "riskScore"),
    Index("idx_type", "type"),
    Index("idx_tier", "riskTier"),
    Index("idx_fraud", "isFraud"),
    Index("idx_bank", "bankId"),
    Index("idx_step", "step"),
)


def get_database_url() -> str:
    env_url = os.environ.get("DATABASE_URL", "").strip()
    if env_url:
        if env_url.startswith("postgresql://"):
            return env_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return env_url
    return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"


def get_engine() -> Engine:
    url = get_database_url()
    connect_args: dict[str, Any] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args)


def ensure_schema(engine: Engine) -> None:
    metadata.create_all(engine)


def load_transactions_dataframe(engine: Engine, df: pd.DataFrame, replace: bool = True) -> int:
    """Load scored transaction dataframe into PostgreSQL or SQLite via SQLAlchemy."""
    ensure_schema(engine)
    with engine.begin() as conn:
        if replace:
            conn.execute(text("DELETE FROM transactions"))
        records = df.to_dict(orient="records")
        chunk_size = 2000
        for start in range(0, len(records), chunk_size):
            conn.execute(transactions_table.insert(), records[start : start + chunk_size])
    return len(df)
