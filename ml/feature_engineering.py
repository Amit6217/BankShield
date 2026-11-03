"""
BankShield Feature Engineering Module.

Transforms transaction data into feature representations for model training
and real-time inference. Prevents data leakage by avoiding post-transaction
fields and target variables.
"""

from typing import List
import numpy as np
import pandas as pd


# Explicit list of final model features in deterministic order
FEATURE_COLUMNS: List[str] = [
    "step",
    "transaction_type",
    "amount",
    "oldbalance_org",
    "oldbalance_dest",
    "amount_ratio_org",
    "amount_ratio_dest",
    "balance_org_deficit",
    "is_balance_org_zero",
    "is_balance_dest_zero",
    "step_hour",
    "step_day",
    "is_large_transaction",
    "amount_log",
]


def get_feature_columns() -> List[str]:
    """
    Return the fixed list of feature column names used for training and inference.

    Returns:
        List of feature column names.
    """
    return list(FEATURE_COLUMNS)


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Engineer domain-specific features from financial transaction data.

    Important safeguards:
    - Target variables (is_fraud, is_flagged_fraud) and post-transaction balances
      (newbalance_org, newbalance_dest) are strictly excluded from features.
    - Raw identifiers (name_orig, name_dest) are excluded.
    - Zero division is safely handled.
    - If `is_fraud` is present in the input DataFrame, it is preserved in the output
      for model training/evaluation purposes.

    Args:
        df: Input DataFrame containing normalized transaction records.

    Returns:
        DataFrame containing engineered feature columns (and is_fraud if present).
    """
    result = pd.DataFrame(index=df.index)

    # Standardize column naming if necessary
    step_col = df["step"] if "step" in df.columns else pd.Series(0, index=df.index)
    type_col = (
        df["transaction_type"]
        if "transaction_type" in df.columns
        else (df["type"] if "type" in df.columns else pd.Series("PAYMENT", index=df.index))
    )
    amount_col = df["amount"] if "amount" in df.columns else pd.Series(0.0, index=df.index)
    old_org_col = (
        df["oldbalance_org"]
        if "oldbalance_org" in df.columns
        else (df["oldbalanceOrg"] if "oldbalanceOrg" in df.columns else pd.Series(0.0, index=df.index))
    )
    old_dest_col = (
        df["oldbalance_dest"]
        if "oldbalance_dest" in df.columns
        else (df["oldbalanceDest"] if "oldbalanceDest" in df.columns else pd.Series(0.0, index=df.index))
    )

    # 1. Base transaction features
    result["step"] = step_col.astype(int)
    result["transaction_type"] = type_col.astype(str)
    result["amount"] = amount_col.astype(float)
    result["oldbalance_org"] = old_org_col.astype(float)
    result["oldbalance_dest"] = old_dest_col.astype(float)

    # 2. Financial ratio features (safe division with +1 offset)
    result["amount_ratio_org"] = (result["amount"] / (result["oldbalance_org"] + 1.0)).astype(float)
    result["amount_ratio_dest"] = (result["amount"] / (result["oldbalance_dest"] + 1.0)).astype(float)

    # 3. Account balance insufficiency / deficit
    # High deficit frequently correlates with fraud (attempting to extract more than exists)
    result["balance_org_deficit"] = np.maximum(0.0, result["amount"] - result["oldbalance_org"]).astype(float)

    # 4. Zero balance indicator flags
    result["is_balance_org_zero"] = (result["oldbalance_org"] == 0.0).astype(int)
    result["is_balance_dest_zero"] = (result["oldbalance_dest"] == 0.0).astype(int)

    # 5. Temporal / step features
    result["step_hour"] = (result["step"] % 24).astype(int)
    result["step_day"] = (result["step"] // 24).astype(int)

    # 6. Non-linear & threshold transformations
    result["is_large_transaction"] = (result["amount"] > 200000.0).astype(int)
    result["amount_log"] = np.log1p(np.maximum(0.0, result["amount"])).astype(float)

    # Fill any potential NaNs or infinite values with safe numeric defaults
    for col in FEATURE_COLUMNS:
        if col in result.columns and col != "transaction_type":
            result[col] = result[col].replace([np.inf, -np.inf], 0.0).fillna(0.0)

    # Preserve target label if provided in original dataframe
    if "is_fraud" in df.columns:
        result["is_fraud"] = df["is_fraud"].astype(int)
    elif "isFraud" in df.columns:
        result["is_fraud"] = df["isFraud"].astype(int)

    return result
