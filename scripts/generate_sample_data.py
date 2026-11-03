#!/usr/bin/env python
"""
BankShield Sample Data Generator.

Generates a realistic synthetic PaySim-style dataset for development and
testing.  The output closely mirrors the column names, value
distributions, and fraud characteristics of the original PaySim dataset.

Usage::

    python scripts/generate_sample_data.py
    python scripts/generate_sample_data.py --rows 50000
    python scripts/generate_sample_data.py --output data/raw/paysim.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Ensure the project root is on ``sys.path``.
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TRANSACTION_TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]

# Approximate type distribution in the real PaySim dataset.
TYPE_WEIGHTS = [0.34, 0.08, 0.35, 0.01, 0.22]

# Only TRANSFER and CASH_OUT can be fraudulent in PaySim.
FRAUD_ELIGIBLE_TYPES = {"TRANSFER", "CASH_OUT"}

# Target fraud rate ≈ 1.3 %
TARGET_FRAUD_RATE = 0.013


def _generate_account_id(prefix: str, rng: np.random.Generator) -> str:
    """Generate a PaySim-style account identifier."""
    return f"{prefix}{rng.integers(1_000_000_000, 9_999_999_999)}"


def generate_sample_data(
    n_rows: int = 10_000,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Create a synthetic PaySim-style DataFrame.

    Args:
        n_rows: Number of rows to generate.
        seed: Random seed for reproducibility.

    Returns:
        DataFrame with the standard PaySim column schema.
    """
    rng = np.random.default_rng(seed)

    # --- Transaction types ------------------------------------------------
    types = rng.choice(TRANSACTION_TYPES, size=n_rows, p=TYPE_WEIGHTS)

    # --- Amounts (log-normal distribution) --------------------------------
    amounts = np.round(rng.lognormal(mean=10.0, sigma=2.0, size=n_rows), 2)
    # Cap extreme values
    amounts = np.clip(amounts, 0.01, 10_000_000)

    # --- Steps (1 – 743, simulating ~30 days of hourly steps) -------------
    steps = rng.integers(1, 744, size=n_rows)

    # --- Account names ----------------------------------------------------
    names_orig = [_generate_account_id("C", rng) for _ in range(n_rows)]
    names_dest = [
        _generate_account_id("M" if types[i] == "PAYMENT" else "C", rng)
        for i in range(n_rows)
    ]

    # --- Balances ---------------------------------------------------------
    oldbalance_org = np.round(rng.lognormal(mean=10.5, sigma=2.5, size=n_rows), 2)
    oldbalance_org = np.clip(oldbalance_org, 0, 50_000_000)

    # New balance = old – amount (clamped to 0)
    newbalance_org = np.maximum(oldbalance_org - amounts, 0).round(2)

    oldbalance_dest = np.round(rng.lognormal(mean=10.0, sigma=2.5, size=n_rows), 2)
    oldbalance_dest = np.clip(oldbalance_dest, 0, 50_000_000)
    newbalance_dest = (oldbalance_dest + amounts).round(2)

    # --- Fraud labels -----------------------------------------------------
    n_fraud = max(1, int(n_rows * TARGET_FRAUD_RATE))
    is_fraud = np.zeros(n_rows, dtype=int)

    # Fraud only on eligible types
    eligible_indices = np.where(
        np.isin(types, list(FRAUD_ELIGIBLE_TYPES))
    )[0]
    if len(eligible_indices) > 0:
        fraud_count = min(n_fraud, len(eligible_indices))
        fraud_indices = rng.choice(eligible_indices, size=fraud_count, replace=False)
        is_fraud[fraud_indices] = 1

        # Fraud transactions: origin balance often zeroed out afterwards
        for idx in fraud_indices:
            newbalance_org[idx] = 0.0
            # ~40 % of fraud txns start with 0 old balance (account takeover)
            if rng.random() < 0.4:
                oldbalance_org[idx] = 0.0

    # --- isFlaggedFraud (very rare — large transfers > 200 000) -----------
    is_flagged_fraud = np.zeros(n_rows, dtype=int)
    large_transfer_mask = (types == "TRANSFER") & (amounts > 200_000)
    flagged_candidates = np.where(large_transfer_mask & (is_fraud == 1))[0]
    if len(flagged_candidates) > 0:
        n_flagged = max(1, len(flagged_candidates) // 5)
        flagged_indices = rng.choice(
            flagged_candidates,
            size=min(n_flagged, len(flagged_candidates)),
            replace=False,
        )
        is_flagged_fraud[flagged_indices] = 1

    # --- Assemble DataFrame -----------------------------------------------
    df = pd.DataFrame(
        {
            "step": steps,
            "type": types,
            "amount": amounts,
            "nameOrig": names_orig,
            "oldbalanceOrg": oldbalance_org,
            "newbalanceOrig": newbalance_org,
            "nameDest": names_dest,
            "oldbalanceDest": oldbalance_dest,
            "newbalanceDest": newbalance_dest,
            "isFraud": is_fraud,
            "isFlaggedFraud": is_flagged_fraud,
        }
    )

    return df


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a sample PaySim dataset for BankShield.",
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=10_000,
        help="Number of rows to generate (default: 10 000).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(PROJECT_ROOT / "data" / "raw" / "paysim.csv"),
        help="Output CSV path (default: data/raw/paysim.csv).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)

    print(f"Generating {args.rows:,} sample transactions (seed={args.seed})...")
    df = generate_sample_data(n_rows=args.rows, seed=args.seed)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    fraud_count = int(df["isFraud"].sum())
    fraud_pct = fraud_count / len(df) * 100
    flagged = int(df["isFlaggedFraud"].sum())

    print(f"  Rows        : {len(df):,}")
    print(f"  Fraud       : {fraud_count:,} ({fraud_pct:.2f}%)")
    print(f"  Flagged     : {flagged:,}")
    print(f"  Types       : {dict(df['type'].value_counts())}")
    print(f"  Saved to    : {output_path}")
    print("[SUCCESS] Done.")


if __name__ == "__main__":
    main()
