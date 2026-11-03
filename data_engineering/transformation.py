"""
BankShield Data Transformation Module.

Transforms validated PaySim data into the schema expected by the database
(snake_case column names, unique transaction IDs, correct dtypes, etc.).
"""

from __future__ import annotations

import hashlib
from typing import Optional

import pandas as pd

from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import DataTransformationError

logger = get_logger(__name__)

# Mapping from raw PaySim column names to the snake_case schema used by the
# ``Transaction`` ORM model.
COLUMN_RENAME_MAP: dict[str, str] = {
    "type": "transaction_type",
    "nameOrig": "name_orig",
    "oldbalanceOrg": "oldbalance_org",
    "newbalanceOrig": "newbalance_org",
    "nameDest": "name_dest",
    "oldbalanceDest": "oldbalance_dest",
    "newbalanceDest": "newbalance_dest",
    "isFraud": "is_fraud",
    "isFlaggedFraud": "is_flagged_fraud",
}

# Desired dtypes after transformation.
_DTYPE_SPEC: dict[str, type] = {
    "step": int,
    "amount": float,
    "oldbalance_org": float,
    "newbalance_org": float,
    "oldbalance_dest": float,
    "newbalance_dest": float,
    "is_fraud": int,
    "is_flagged_fraud": int,
}


def _generate_transaction_id(row: pd.Series, idx: int) -> str:
    """
    Generate a deterministic 64-char hex transaction ID.

    The hash is computed from ``step``, ``type`` / ``transaction_type``,
    ``amount``, the origin/destination names, and the row index so that
    each row in a given file maps to exactly one ID.

    Args:
        row: A single DataFrame row.
        idx: Row index (position in the DataFrame).

    Returns:
        A 64-character lowercase hex string (SHA-256 digest).
    """
    # Support both raw and already-renamed column names.
    txn_type = row.get("type", row.get("transaction_type", ""))
    name_orig = row.get("nameOrig", row.get("name_orig", ""))
    name_dest = row.get("nameDest", row.get("name_dest", ""))

    payload = f"{row.get('step', '')}{txn_type}{row.get('amount', '')}{name_orig}{name_dest}{idx}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def transform_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply all transformations to a validated PaySim DataFrame.

    Transformation steps:
    1. Rename columns to snake_case.
    2. Generate unique ``transaction_id`` per row.
    3. Cast columns to correct data types.
    4. Fill remaining missing numeric values with ``0``.
    5. Remove exact duplicate rows.

    Args:
        df: Cleaned DataFrame from the validation stage.

    Returns:
        Transformed DataFrame ready for database loading.

    Raises:
        DataTransformationError: If transformation fails for any reason.
    """
    if df.empty:
        raise DataTransformationError("Cannot transform an empty DataFrame")

    logger.info(
        "Starting transformation on %s records", f"{len(df):,}"
    )

    try:
        # 1. Rename columns -----------------------------------------------
        df = df.rename(columns=COLUMN_RENAME_MAP)
        logger.debug("Columns renamed to snake_case")

        # 2. Generate transaction IDs -------------------------------------
        logger.info("Generating transaction IDs …")
        df = df.copy()
        df["transaction_id"] = [
            _generate_transaction_id(row, idx)
            for idx, row in df.iterrows()
        ]

        # 3. Fill missing numeric values before casting -------------------
        numeric_cols = [
            col for col, dtype in _DTYPE_SPEC.items() if col in df.columns
        ]
        df[numeric_cols] = df[numeric_cols].fillna(0)
        logger.debug("Missing numeric values filled with 0")

        # 4. Enforce correct data types -----------------------------------
        for col, target_type in _DTYPE_SPEC.items():
            if col in df.columns:
                df[col] = df[col].astype(target_type)
        logger.debug("Data types enforced")

        # 5. Remove exact duplicates --------------------------------------
        before = len(df)
        df = df.drop_duplicates().reset_index(drop=True)
        dropped = before - len(df)
        if dropped:
            logger.info("Removed %d exact duplicate rows", dropped)

        logger.info(
            "Transformation complete — %s records ready for loading",
            f"{len(df):,}",
        )
        return df

    except DataTransformationError:
        raise
    except Exception as exc:
        raise DataTransformationError(
            f"Transformation failed: {exc}"
        ) from exc
