"""
BankShield Data Validation Module.

Runs comprehensive quality checks on ingested PaySim data and produces
a structured validation report.  Invalid rows are flagged but also
removed from the returned *clean* DataFrame so downstream stages receive
only valid records.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import DataValidationError

logger = get_logger(__name__)

# Transaction types considered valid in the PaySim schema.
VALID_TRANSACTION_TYPES: set[str] = {
    "PAYMENT",
    "TRANSFER",
    "CASH_OUT",
    "DEBIT",
    "CASH_IN",
}

# Expected data-type families for key columns.
_EXPECTED_DTYPES: dict[str, str] = {
    "step": "int",
    "amount": "float",
    "oldbalanceOrg": "float",
    "newbalanceOrig": "float",
    "oldbalanceDest": "float",
    "newbalanceDest": "float",
    "isFraud": "int",
    "isFlaggedFraud": "int",
    "type": "object",
    "nameOrig": "object",
    "nameDest": "object",
}


def _check_missing_values(df: pd.DataFrame) -> dict[str, int]:
    """Return a per-column count of missing (NaN / None) values."""
    counts = df.isnull().sum()
    return {col: int(cnt) for col, cnt in counts.items() if cnt > 0}


def _check_duplicates(df: pd.DataFrame) -> int:
    """Return the number of fully duplicated rows."""
    return int(df.duplicated().sum())


def _check_negative_amounts(df: pd.DataFrame) -> pd.Series:
    """Return a boolean mask where ``amount < 0``."""
    return df["amount"] < 0


def _check_invalid_transaction_types(df: pd.DataFrame) -> pd.Series:
    """Return a boolean mask for rows with an unrecognised transaction type."""
    return ~df["type"].isin(VALID_TRANSACTION_TYPES)


def _check_negative_balances(df: pd.DataFrame) -> pd.Series:
    """Return a boolean mask for rows with any negative balance value."""
    balance_cols = [
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
    ]
    return (df[balance_cols] < 0).any(axis=1)


def _check_unexpected_dtypes(df: pd.DataFrame) -> list[dict[str, str]]:
    """
    Check that columns conform to expected dtype families.

    Returns a list of dicts describing each mismatch.
    """
    issues: list[dict[str, str]] = []
    for col, expected_family in _EXPECTED_DTYPES.items():
        if col not in df.columns:
            continue
        actual_kind = df[col].dtype.kind  # e.g. 'i', 'f', 'O'
        family_map = {"int": {"i", "u"}, "float": {"f"}, "object": {"O", "U"}}
        if actual_kind not in family_map.get(expected_family, set()):
            issues.append(
                {
                    "column": col,
                    "expected": expected_family,
                    "actual": str(df[col].dtype),
                }
            )
    return issues


def _check_missing_target(df: pd.DataFrame) -> int:
    """Return the count of missing values in the target column ``isFraud``."""
    return int(df["isFraud"].isnull().sum())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def validate_dataframe(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Run all validation checks on a raw PaySim DataFrame.

    Invalid rows are collected into a report **and** removed from the
    returned clean DataFrame.  The validation report provides full
    transparency about every issue found.

    Args:
        df: Raw DataFrame as produced by :func:`ingestion.ingest_csv`.

    Returns:
        A tuple of ``(clean_df, validation_report)`` where:
        - ``clean_df`` has invalid rows removed.
        - ``validation_report`` is a dict with totals and failure details.

    Raises:
        DataValidationError: If the DataFrame is empty or entirely invalid.
    """
    logger.info("Starting validation on %s records", f"{len(df):,}")

    if df.empty:
        raise DataValidationError("Cannot validate an empty DataFrame")

    total_records = len(df)
    failures: list[dict[str, Any]] = []
    invalid_mask = pd.Series(False, index=df.index)

    # 1. Missing values --------------------------------------------------
    missing_counts = _check_missing_values(df)
    if missing_counts:
        total_missing = sum(missing_counts.values())
        logger.warning("Missing values detected: %s", missing_counts)
        failures.append(
            {
                "check": "missing_values",
                "count": total_missing,
                "details": missing_counts,
            }
        )
        # Flag rows that have *any* missing value
        invalid_mask |= df.isnull().any(axis=1)

    # 2. Duplicate rows ---------------------------------------------------
    dup_count = _check_duplicates(df)
    if dup_count:
        logger.warning("Duplicate rows found: %s", f"{dup_count:,}")
        failures.append(
            {
                "check": "duplicate_rows",
                "count": dup_count,
                "details": "Exact duplicate rows detected",
            }
        )
        # Mark only the *subsequent* duplicates (keep the first occurrence)
        invalid_mask |= df.duplicated(keep="first")

    # 3. Negative amounts -------------------------------------------------
    neg_amount_mask = _check_negative_amounts(df)
    neg_amount_count = int(neg_amount_mask.sum())
    if neg_amount_count:
        logger.warning("Negative amounts found: %d", neg_amount_count)
        failures.append(
            {
                "check": "negative_amounts",
                "count": neg_amount_count,
                "details": "Transaction amount < 0",
            }
        )
        invalid_mask |= neg_amount_mask

    # 4. Invalid transaction types ----------------------------------------
    bad_type_mask = _check_invalid_transaction_types(df)
    bad_type_count = int(bad_type_mask.sum())
    if bad_type_count:
        bad_types = df.loc[bad_type_mask, "type"].unique().tolist()
        logger.warning(
            "Invalid transaction types (%d rows): %s",
            bad_type_count,
            bad_types,
        )
        failures.append(
            {
                "check": "invalid_transaction_types",
                "count": bad_type_count,
                "details": f"Unrecognised types: {bad_types}",
            }
        )
        invalid_mask |= bad_type_mask

    # 5. Negative balance values ------------------------------------------
    neg_bal_mask = _check_negative_balances(df)
    neg_bal_count = int(neg_bal_mask.sum())
    if neg_bal_count:
        logger.warning("Negative balance values found: %d rows", neg_bal_count)
        failures.append(
            {
                "check": "negative_balance_values",
                "count": neg_bal_count,
                "details": "One or more balance columns are negative",
            }
        )
        invalid_mask |= neg_bal_mask

    # 6. Unexpected data types -------------------------------------------
    dtype_issues = _check_unexpected_dtypes(df)
    if dtype_issues:
        logger.warning("Unexpected data types: %s", dtype_issues)
        failures.append(
            {
                "check": "unexpected_data_types",
                "count": len(dtype_issues),
                "details": dtype_issues,
            }
        )
        # dtype mismatches don't invalidate individual rows

    # 7. Missing target column values -------------------------------------
    missing_target = _check_missing_target(df)
    if missing_target:
        logger.warning(
            "Missing target (isFraud) values: %d", missing_target
        )
        failures.append(
            {
                "check": "missing_target_values",
                "count": missing_target,
                "details": "isFraud column has null values",
            }
        )
        invalid_mask |= df["isFraud"].isnull()

    # Build clean DataFrame -----------------------------------------------
    clean_df = df[~invalid_mask].reset_index(drop=True)
    invalid_count = int(invalid_mask.sum())
    valid_count = len(clean_df)

    logger.info(
        "Validation complete — valid: %s, invalid: %s, duplicates: %s",
        f"{valid_count:,}",
        f"{invalid_count:,}",
        f"{dup_count:,}",
    )

    report: dict[str, Any] = {
        "total_records": total_records,
        "valid_records": valid_count,
        "invalid_records": invalid_count,
        "duplicate_records": dup_count,
        "missing_value_counts": missing_counts,
        "validation_failures": failures,
    }

    if valid_count == 0:
        raise DataValidationError(
            "All records failed validation — no valid data remains",
            errors=failures,
        )

    return clean_df, report


def save_validation_report(
    report: dict[str, Any],
    output_path: str | Path,
) -> Path:
    """
    Persist the validation report as a JSON file.

    Args:
        report: Validation report dict produced by :func:`validate_dataframe`.
        output_path: Destination file path.

    Returns:
        The resolved ``Path`` where the report was written.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)

    logger.info("Validation report saved to %s", output_path)
    return output_path
