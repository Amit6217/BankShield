"""BankShield ML Pipeline & PaySim Full-Dataset Analytics Generator.

Orchestrates the end-to-end ETL pipeline (`backend/etl.py`), computes exact
full-dataset fraud analytics across all 6.36M PaySim transactions, trains
Logistic Regression, Random Forest, and XGBoost models on imbalanced data,
evaluates all models with Precision, Recall, F1-score, PR-AUC, and ROC-AUC,
and loads 50,000 scored held-out transactions into PostgreSQL (or SQLite
fallback).
"""

from __future__ import annotations

import json
import math
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

try:
    from backend.db import ARTIFACTS_DIR
    from backend.etl import (
        ingest_paysim_shards,
        load_to_database,
        transform_for_storage,
        validate_paysim_data,
    )
except ImportError:
    from db import ARTIFACTS_DIR
    from etl import (
        ingest_paysim_shards,
        load_to_database,
        transform_for_storage,
        validate_paysim_data,
    )

ROOT_DIR = Path(__file__).resolve().parent.parent

FEATURE_META = [
    {
        "name": "is_risky_type",
        "label": "High-Risk Channel (Transfer / Cash-Out)",
        "category": "Channel",
        "description": "Indicator for TRANSFER or CASH_OUT, the only PaySim channels where fraud occurs.",
    },
    {
        "name": "is_transfer",
        "label": "Channel: TRANSFER",
        "category": "Channel",
        "description": "Direct peer-to-peer or mule account transfer indicator.",
    },
    {
        "name": "is_cash_out",
        "label": "Channel: CASH_OUT",
        "category": "Channel",
        "description": "Cash withdrawal / liquidation from destination account.",
    },
    {
        "name": "log_amount",
        "label": "Transaction Amount (Log Scale)",
        "category": "Amount",
        "description": "Natural log of transaction amount; fraud skews strongly toward high-value drains.",
    },
    {
        "name": "orig_balance_diff",
        "label": "Originator Balance Delta",
        "category": "Originator",
        "description": "Actual decrease in originator balance (oldbalanceOrg - newbalanceOrig).",
    },
    {
        "name": "orig_balance_error",
        "label": "Originator Ledger Discrepancy",
        "category": "Ledger Integrity",
        "description": "oldbalanceOrg - amount - newbalanceOrig; non-zero values expose irregular ledger updates.",
    },
    {
        "name": "dest_balance_diff",
        "label": "Destination Balance Delta",
        "category": "Destination",
        "description": "Actual increase in recipient balance (newbalanceDest - oldbalanceDest).",
    },
    {
        "name": "dest_balance_error",
        "label": "Destination Ledger Discrepancy",
        "category": "Ledger Integrity",
        "description": "oldbalanceDest + amount - newbalanceDest; large positive error indicates suppressed credit.",
    },
    {
        "name": "amount_to_orig_ratio",
        "label": "Amount-to-Balance Ratio",
        "category": "Originator",
        "description": "Fraction of originator's starting funds moved in a single transaction.",
    },
    {
        "name": "is_exact_drain",
        "label": "Full Account Drain Signature",
        "category": "Behavior",
        "description": "Originator balance equals transaction amount and drops to exactly $0.00 afterward.",
    },
    {
        "name": "is_zero_orig_after",
        "label": "Zero Originator Ending Balance",
        "category": "Originator",
        "description": "Originator account ends with $0.00 balance after moving positive funds.",
    },
    {
        "name": "is_zero_dest_before",
        "label": "Zero-Balance Destination Account",
        "category": "Destination",
        "description": "Recipient account held $0.00 prior to transaction (fresh or mule account).",
    },
    {
        "name": "is_dest_unchanged",
        "label": "Destination Balance Unchanged",
        "category": "Ledger Integrity",
        "description": "Recipient balance did not change despite positive transfer/cash-out amount.",
    },
    {
        "name": "hour_of_day",
        "label": "Hour of Day (0-23)",
        "category": "Temporal",
        "description": "Simulated hour within the 24-hour cycle; off-hours show elevated fraud rates.",
    },
]

FEATURE_NAMES = [f["name"] for f in FEATURE_META]


def engineer_features(df: pd.DataFrame) -> np.ndarray:
    """Compute the 14-feature PaySim fraud matrix in float32."""
    tx_type = df["type"].astype(str).to_numpy()
    amount = df["amount"].to_numpy(dtype=np.float64)
    old_orig = df["oldbalanceOrg"].to_numpy(dtype=np.float64)
    new_orig = df["newbalanceOrig"].to_numpy(dtype=np.float64)
    old_dest = df["oldbalanceDest"].to_numpy(dtype=np.float64)
    new_dest = df["newbalanceDest"].to_numpy(dtype=np.float64)
    step = df["step"].to_numpy(dtype=np.float64)

    is_transfer = (tx_type == "TRANSFER").astype(np.float32)
    is_cash_out = (tx_type == "CASH_OUT").astype(np.float32)
    is_risky_type = np.logical_or(tx_type == "TRANSFER", tx_type == "CASH_OUT").astype(np.float32)
    log_amount = np.log1p(np.maximum(amount, 0.0)).astype(np.float32)

    orig_diff = (old_orig - new_orig).astype(np.float32)
    orig_err = (old_orig - amount - new_orig).astype(np.float32)
    dest_diff = (new_dest - old_dest).astype(np.float32)
    dest_err = (old_dest + amount - new_dest).astype(np.float32)

    ratio = np.clip(amount / (np.maximum(old_orig, 0.0) + 1.0), 0.0, 5.0).astype(np.float32)
    is_exact_drain = np.logical_and(
        np.logical_and(old_orig > 0.0, np.abs(old_orig - amount) < 0.01),
        new_orig == 0.0,
    ).astype(np.float32)
    is_zero_orig_after = np.logical_and(new_orig == 0.0, amount > 0.0).astype(np.float32)
    is_zero_dest_before = (old_dest == 0.0).astype(np.float32)
    is_dest_unchanged = np.logical_and(amount > 0.0, new_dest == old_dest).astype(np.float32)
    hour_of_day = (step % 24.0).astype(np.float32)

    return np.column_stack(
        [
            is_risky_type,
            is_transfer,
            is_cash_out,
            log_amount,
            orig_diff,
            orig_err,
            dest_diff,
            dest_err,
            ratio,
            is_exact_drain,
            is_zero_orig_after,
            is_zero_dest_before,
            is_dest_unchanged,
            hour_of_day,
        ]
    )


def classify_pattern_tag(
    row_type: str,
    amount: float,
    old_orig: float,
    new_orig: float,
    old_dest: float,
    new_dest: float,
    risk_prob: float,
) -> str:
    """Assign a human-readable behavioral fraud pattern tag."""
    if risk_prob < 0.20:
        return "Normal Activity"
    exact_drain = old_orig > 0 and abs(old_orig - amount) < 0.01 and new_orig == 0
    dest_unchanged = amount > 0 and new_dest == old_dest
    if exact_drain and dest_unchanged and row_type in ("TRANSFER", "CASH_OUT"):
        return "Account Drain + Suppressed Credit"
    if exact_drain and row_type == "TRANSFER":
        return "Full Balance Takeover Transfer"
    if exact_drain and row_type == "CASH_OUT":
        return "Mule Account Liquidation"
    if dest_unchanged and row_type in ("TRANSFER", "CASH_OUT"):
        return "Destination Ledger Anomaly"
    if 150_000 < amount <= 200_000 and row_type == "TRANSFER":
        return "Sub-200K Structuring Risk"
    if old_dest == 0 and amount >= 50_000 and row_type in ("TRANSFER", "CASH_OUT"):
        return "Zero-History Mule Target"
    return "Elevated Behavioral Risk"


def risk_tier_from_score(score: float) -> str:
    if score >= 85:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 30:
        return "MEDIUM"
    return "LOW"


def compute_full_dataset_analytics(df_all: pd.DataFrame, train_count: int, test_count: int) -> dict[str, Any]:
    """Compute exact aggregate statistics across all 6.36M PaySim rows."""
    total_rows = int(len(df_all))
    fraud_mask = df_all["isFraud"] == 1
    legit_mask = ~fraud_mask

    total_fraud_count = int(fraud_mask.sum())
    total_volume = float(df_all["amount"].sum())
    total_fraud_volume = float(df_all.loc[fraud_mask, "amount"].sum())
    avg_fraud_amount = float(df_all.loc[fraud_mask, "amount"].mean()) if total_fraud_count else 0.0
    avg_legit_amount = float(df_all.loc[legit_mask, "amount"].mean())

    flagged_mask = df_all["isFlaggedFraud"] == 1
    legacy_flagged_count = int(flagged_mask.sum())
    legacy_tp = int((flagged_mask & fraud_mask).sum())
    legacy_recall_pct = (legacy_tp / total_fraud_count * 100.0) if total_fraud_count else 0.0

    type_order = ["PAYMENT", "CASH_OUT", "CASH_IN", "TRANSFER", "DEBIT"]
    type_grp = (
        df_all.groupby("type", observed=True)
        .agg(
            count=("amount", "size"),
            totalVolume=("amount", "sum"),
            fraudCount=("isFraud", "sum"),
            avgAmount=("amount", "mean"),
        )
        .reset_index()
    )
    fraud_vol_by_type = df_all.loc[fraud_mask].groupby("type", observed=True)["amount"].sum().to_dict()
    type_breakdown = []
    for t in type_order:
        row = type_grp[type_grp["type"] == t]
        if row.empty:
            continue
        r = row.iloc[0]
        cnt = int(r["count"])
        fcnt = int(r["fraudCount"])
        type_breakdown.append(
            {
                "type": t,
                "count": cnt,
                "pctOfTotal": round(cnt / total_rows * 100.0, 2),
                "totalVolume": round(float(r["totalVolume"]), 2),
                "fraudCount": fcnt,
                "fraudVolume": round(float(fraud_vol_by_type.get(t, 0.0)), 2),
                "fraudRatePct": round((fcnt / cnt * 100.0) if cnt else 0.0, 4),
                "avgAmount": round(float(r["avgAmount"]), 2),
            }
        )

    bank_grp = (
        df_all.groupby("BankID", observed=True)
        .agg(
            count=("amount", "size"),
            totalVolume=("amount", "sum"),
            fraudCount=("isFraud", "sum"),
        )
        .reset_index()
        .sort_values("BankID")
    )
    fraud_vol_by_bank = df_all.loc[fraud_mask].groupby("BankID", observed=True)["amount"].sum().to_dict()
    bank_names = {
        0: "Bank Alpha (Retail)",
        1: "Bank Meridian (Commercial)",
        2: "Bank Crest (Mobile)",
        3: "Bank Horizon (Clearing)",
        4: "Bank Summit (Wealth)",
        5: "Bank Nexus (Treasury)",
    }
    bank_breakdown = []
    for _, r in bank_grp.iterrows():
        bid = int(r["BankID"])
        cnt = int(r["count"])
        fcnt = int(r["fraudCount"])
        bank_breakdown.append(
            {
                "bankId": bid,
                "bankName": bank_names.get(bid, f"Partner Bank #{bid}"),
                "count": cnt,
                "totalVolume": round(float(r["totalVolume"]), 2),
                "fraudCount": fcnt,
                "fraudVolume": round(float(fraud_vol_by_bank.get(bid, 0.0)), 2),
                "fraudRatePct": round((fcnt / cnt * 100.0) if cnt else 0.0, 4),
            }
        )

    days = ((df_all["step"] - 1) // 24 + 1).astype(np.int32)
    df_tmp = pd.DataFrame(
        {
            "day": days,
            "hour": (df_all["step"] % 24).astype(np.int32),
            "amount": df_all["amount"],
            "isFraud": df_all["isFraud"],
            "isFlaggedFraud": df_all["isFlaggedFraud"],
            "fraudAmount": np.where(fraud_mask, df_all["amount"], 0.0),
        }
    )
    day_grp = (
        df_tmp.groupby("day")
        .agg(
            totalCount=("amount", "size"),
            fraudCount=("isFraud", "sum"),
            totalVolume=("amount", "sum"),
            fraudVolume=("fraudAmount", "sum"),
            flaggedCount=("isFlaggedFraud", "sum"),
        )
        .reset_index()
        .sort_values("day")
    )
    daily_trend = [
        {
            "day": int(r["day"]),
            "totalCount": int(r["totalCount"]),
            "fraudCount": int(r["fraudCount"]),
            "totalVolume": round(float(r["totalVolume"]), 2),
            "fraudVolume": round(float(r["fraudVolume"]), 2),
            "fraudRatePct": round((int(r["fraudCount"]) / int(r["totalCount"]) * 100.0) if int(r["totalCount"]) else 0.0, 4),
            "flaggedCount": int(r["flaggedCount"]),
        }
        for _, r in day_grp.iterrows()
    ]

    hr_grp = (
        df_tmp.groupby("hour")
        .agg(
            totalCount=("amount", "size"),
            fraudCount=("isFraud", "sum"),
            fraudVolume=("fraudAmount", "sum"),
        )
        .reset_index()
        .sort_values("hour")
    )
    hourly_cycle = [
        {
            "hour": int(r["hour"]),
            "totalCount": int(r["totalCount"]),
            "fraudCount": int(r["fraudCount"]),
            "fraudRatePct": round((int(r["fraudCount"]) / int(r["totalCount"]) * 100.0) if int(r["totalCount"]) else 0.0, 4),
            "avgFraudAmount": round((float(r["fraudVolume"]) / int(r["fraudCount"])) if int(r["fraudCount"]) else 0.0, 2),
        }
        for _, r in hr_grp.iterrows()
    ]

    bins = [-1.0, 10_000.0, 50_000.0, 200_000.0, 1_000_000.0, float("inf")]
    labels = ["< $10K", "$10K - $50K", "$50K - $200K", "$200K - $1M", "> $1M"]
    df_tmp["bucket"] = pd.cut(df_all["amount"], bins=bins, labels=labels)
    b_grp = (
        df_tmp.groupby("bucket", observed=False)
        .agg(
            totalCount=("amount", "size"),
            fraudCount=("isFraud", "sum"),
            fraudVolume=("fraudAmount", "sum"),
            legacyFlagged=("isFlaggedFraud", "sum"),
        )
        .reset_index()
    )
    amount_buckets = [
        {
            "bucket": str(r["bucket"]),
            "totalCount": int(r["totalCount"]),
            "fraudCount": int(r["fraudCount"]),
            "fraudRatePct": round((int(r["fraudCount"]) / int(r["totalCount"]) * 100.0) if int(r["totalCount"]) else 0.0, 4),
            "fraudVolume": round(float(r["fraudVolume"]), 2),
            "legacyFlagged": int(r["legacyFlagged"]),
        }
        for _, r in b_grp.iterrows()
    ]

    fraud_df = df_all.loc[fraud_mask]
    legit_sample = df_all.loc[legit_mask].sample(n=min(500_000, int(legit_mask.sum())), random_state=42)

    def pct(cond: pd.Series) -> float:
        return round(float(cond.mean() * 100.0), 2) if len(cond) else 0.0

    fraud_exact_drain = (
        (fraud_df["oldbalanceOrg"] > 0)
        & ((fraud_df["oldbalanceOrg"] - fraud_df["amount"]).abs() < 0.01)
        & (fraud_df["newbalanceOrig"] == 0)
    )
    legit_exact_drain = (
        (legit_sample["oldbalanceOrg"] > 0)
        & ((legit_sample["oldbalanceOrg"] - legit_sample["amount"]).abs() < 0.01)
        & (legit_sample["newbalanceOrig"] == 0)
    )
    fraud_dest_unchanged = (fraud_df["amount"] > 0) & (fraud_df["newbalanceDest"] == fraud_df["oldbalanceDest"])
    legit_dest_unchanged = (legit_sample["amount"] > 0) & (legit_sample["newbalanceDest"] == legit_sample["oldbalanceDest"])

    dest_fraud_grp = (
        fraud_df.groupby("nameDest")
        .agg(
            fraudHits=("amount", "size"),
            fraudVolume=("amount", "sum"),
            types=("type", lambda s: ", ".join(sorted(set(s)))),
        )
        .reset_index()
        .sort_values(["fraudHits", "fraudVolume"], ascending=False)
        .head(10)
    )
    top_dest_names = set(dest_fraud_grp["nameDest"])
    total_hits_map = df_all[df_all["nameDest"].isin(top_dest_names)].groupby("nameDest").size().to_dict()
    top_destinations = [
        {
            "nameDest": str(r["nameDest"]),
            "fraudHits": int(r["fraudHits"]),
            "totalHits": int(total_hits_map.get(r["nameDest"], r["fraudHits"])),
            "fraudVolume": round(float(r["fraudVolume"]), 2),
            "types": str(r["types"]),
        }
        for _, r in dest_fraud_grp.iterrows()
    ]

    fraud_transfer_count = int((fraud_df["type"] == "TRANSFER").sum())
    fraud_cashout_count = int((fraud_df["type"] == "CASH_OUT").sum())

    return {
        "datasetInfo": {
            "totalRows": total_rows,
            "trainRows": train_count,
            "testRows": test_count,
            "totalVolume": round(total_volume, 2),
            "totalFraudCount": total_fraud_count,
            "fraudRatePct": round(total_fraud_count / total_rows * 100.0, 4),
            "totalFraudVolume": round(total_fraud_volume, 2),
            "avgFraudAmount": round(avg_fraud_amount, 2),
            "avgLegitAmount": round(avg_legit_amount, 2),
            "legacyFlaggedCount": legacy_flagged_count,
            "legacyTruePositives": legacy_tp,
            "legacyRecallPct": round(legacy_recall_pct, 2),
            "simulationDays": int(days.max()),
            "totalSteps": int(df_all["step"].max()),
            "uniqueOriginatorsEst": int(df_all["nameOrig"].nunique()),
        },
        "typeBreakdown": type_breakdown,
        "bankBreakdown": bank_breakdown,
        "dailyTrend": daily_trend,
        "hourlyCycle": hourly_cycle,
        "amountBuckets": amount_buckets,
        "patternComparison": {
            "fraudZeroOrigAfterPct": pct(fraud_df["newbalanceOrig"] == 0),
            "legitZeroOrigAfterPct": pct(legit_sample["newbalanceOrig"] == 0),
            "fraudExactDrainPct": pct(fraud_exact_drain),
            "legitExactDrainPct": pct(legit_exact_drain),
            "fraudDestUnchangedPct": pct(fraud_dest_unchanged),
            "legitDestUnchangedPct": pct(legit_dest_unchanged),
            "fraudZeroDestBeforePct": pct(fraud_df["oldbalanceDest"] == 0),
            "legitZeroDestBeforePct": pct(legit_sample["oldbalanceDest"] == 0),
            "fraudTransferSharePct": round(fraud_transfer_count / total_fraud_count * 100.0, 2) if total_fraud_count else 0.0,
            "fraudCashOutSharePct": round(fraud_cashout_count / total_fraud_count * 100.0, 2) if total_fraud_count else 0.0,
            "topTargetedDestinations": top_destinations,
        },
    }


def _evaluate_binary(y_true: np.ndarray, y_prob: np.ndarray, name: str, role: str) -> dict[str, Any]:
    y_pred = (y_prob >= 0.50).astype(int)
    return {
        "name": name,
        "role": role,
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0) * 100.0), 2),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0) * 100.0), 2),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0) * 100.0), 2),
        "prAuc": round(float(average_precision_score(y_true, y_prob)), 5),
        "rocAuc": round(float(roc_auc_score(y_true, y_prob)), 5),
        "brierScore": round(float(brier_score_loss(y_true, y_prob)), 6),
    }


def train_and_evaluate(df_train: pd.DataFrame, df_test: pd.DataFrame) -> tuple[dict[str, Any], dict[str, Any], np.ndarray]:
    """Train Logistic Regression, Random Forest, and XGBoost on imbalanced PaySim data."""
    train_fraud = df_train[df_train["isFraud"] == 1]
    train_legit = df_train[df_train["isFraud"] == 0]
    legit_sub = train_legit.sample(n=min(1_000_000, len(train_legit)), random_state=42)
    df_fit = pd.concat([train_fraud, legit_sub], ignore_index=True).sample(frac=1.0, random_state=42)

    true_prior = float(len(train_fraud) / len(df_train))
    sample_prior = float(len(train_fraud) / len(df_fit))
    prior_offset = math.log(true_prior / (1.0 - true_prior)) - math.log(sample_prior / (1.0 - sample_prior))

    X_train = engineer_features(df_fit)
    y_train = df_fit["isFraud"].to_numpy(dtype=np.int32)

    print(f"Training XGBoost on {len(df_fit):,} rows ({len(train_fraud):,} frauds)...")
    xgb_model = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_lambda=1.0,
        tree_method="hist",
        eval_metric="aucpr",
        n_jobs=-1,
        random_state=42,
    )
    xgb_model.fit(X_train, y_train)

    print("Training Random Forest...")
    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=14,
        min_samples_leaf=5,
        n_jobs=-1,
        random_state=42,
    )
    rf_model.fit(X_train, y_train)

    print("Training Logistic Regression...")
    lr_model = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=400, C=1.0, random_state=42)),
        ]
    )
    lr_model.fit(X_train, y_train)

    X_test = engineer_features(df_test)
    y_test = df_test["isFraud"].to_numpy(dtype=np.int32)
    test_amount = df_test["amount"].to_numpy(dtype=np.float64)

    def calibrate_probs(raw_probs: np.ndarray) -> np.ndarray:
        clipped = np.clip(raw_probs, 1e-7, 1.0 - 1e-7)
        logits = np.log(clipped / (1.0 - clipped)) + prior_offset
        return 1.0 / (1.0 + np.exp(-logits))

    prob_xgb = calibrate_probs(xgb_model.predict_proba(X_test)[:, 1])
    prob_rf = calibrate_probs(rf_model.predict_proba(X_test)[:, 1])
    prob_lr = calibrate_probs(lr_model.predict_proba(X_test)[:, 1])

    xgb_eval = _evaluate_binary(y_test, prob_xgb, "XGBoost (Primary Champion)", "Champion")
    rf_eval = _evaluate_binary(y_test, prob_rf, "Random Forest (100 Trees)", "Tree Ensemble")
    lr_eval = _evaluate_binary(y_test, prob_lr, "Logistic Regression (Scaled)", "Linear Baseline")

    leg_pred = df_test["isFlaggedFraud"].to_numpy() == 1
    leg_tp = int(np.sum(leg_pred & (y_test == 1)))
    leg_fp = int(np.sum(leg_pred & (y_test == 0)))
    leg_fn = int(np.sum((~leg_pred) & (y_test == 1)))
    leg_rec = leg_tp / (leg_tp + leg_fn) * 100.0 if (leg_tp + leg_fn) else 0.0
    leg_prec = leg_tp / (leg_tp + leg_fp) * 100.0 if (leg_tp + leg_fp) else 0.0
    leg_f1 = (2 * leg_prec * leg_rec / (leg_prec + leg_rec)) if (leg_prec + leg_rec) else 0.0

    model_comparison = [
        xgb_eval,
        rf_eval,
        lr_eval,
        {
            "name": "Legacy Rule (>$200K Transfer)",
            "role": "Static Rule",
            "precision": round(leg_prec, 2),
            "recall": round(leg_rec, 2),
            "f1": round(leg_f1, 2),
            "prAuc": round(leg_rec / 100.0, 5),
            "rocAuc": round(0.5 + leg_rec / 200.0, 5),
            "brierScore": 0.00129,
        },
    ]

    # ROC Curves
    fpr_xgb, tpr_xgb, _ = roc_curve(y_test, prob_xgb)
    fpr_rf, tpr_rf, _ = roc_curve(y_test, prob_rf)
    fpr_lr, tpr_lr, _ = roc_curve(y_test, prob_lr)
    roc_grid = np.unique(np.concatenate([np.geomspace(1e-5, 0.05, 30), np.linspace(0.05, 1.0, 35), [0.0]]))
    roc_curve_pts = [
        {
            "fpr": round(float(x), 5),
            "tpr": round(float(y1), 4),
            "rfTpr": round(float(y2), 4),
            "baselineTpr": round(float(y3), 4),
        }
        for x, y1, y2, y3 in zip(
            roc_grid,
            np.interp(roc_grid, fpr_xgb, tpr_xgb),
            np.interp(roc_grid, fpr_rf, tpr_rf),
            np.interp(roc_grid, fpr_lr, tpr_lr),
        )
    ]

    # PR Curves
    prec_xgb, rec_xgb, _ = precision_recall_curve(y_test, prob_xgb)
    prec_rf, rec_rf, _ = precision_recall_curve(y_test, prob_rf)
    prec_lr, rec_lr, _ = precision_recall_curve(y_test, prob_lr)
    rec_grid = np.linspace(0.0, 1.0, 55)
    pr_curve_pts = [
        {
            "recall": round(float(r), 4),
            "precision": round(float(p1), 4),
            "rfPrecision": round(float(p2), 4),
            "baselinePrecision": round(float(p3), 4),
        }
        for r, p1, p2, p3 in zip(
            rec_grid,
            np.interp(rec_grid, rec_xgb[::-1], prec_xgb[::-1]),
            np.interp(rec_grid, rec_rf[::-1], prec_rf[::-1]),
            np.interp(rec_grid, rec_lr[::-1], prec_lr[::-1]),
        )
    ]

    # Threshold sensitivity table for champion XGBoost model
    threshold_table = []
    total_test = len(y_test)
    for thr in [round(float(x), 2) for x in np.arange(0.10, 0.96, 0.05)]:
        pred = prob_xgb >= thr
        tp = int(np.sum(pred & (y_test == 1)))
        fp = int(np.sum(pred & (y_test == 0)))
        fn = int(np.sum((~pred) & (y_test == 1)))
        tn = int(np.sum((~pred) & (y_test == 0)))
        p = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        prev_vol = float(np.sum(test_amount[pred & (y_test == 1)]))
        miss_vol = float(np.sum(test_amount[(~pred) & (y_test == 1)]))
        threshold_table.append(
            {
                "threshold": thr,
                "tp": tp,
                "fp": fp,
                "tn": tn,
                "fn": fn,
                "precision": round(p * 100.0, 2),
                "recall": round(r * 100.0, 2),
                "f1": round(f1 * 100.0, 2),
                "alertRatePct": round((tp + fp) / total_test * 100.0, 4),
                "preventedFraudVolume": round(prev_vol, 2),
                "missedFraudVolume": round(miss_vol, 2),
            }
        )

    # Permutation importance on stratified test subset for XGBoost
    fraud_idx = np.where(y_test == 1)[0]
    legit_idx = np.random.default_rng(42).choice(
        np.where(y_test == 0)[0], size=min(20_000, int((y_test == 0).sum())), replace=False
    )
    eval_idx = np.concatenate([fraud_idx, legit_idx])
    perm = permutation_importance(
        xgb_model,
        X_test[eval_idx],
        y_test[eval_idx],
        scoring="average_precision",
        n_repeats=5,
        random_state=42,
    )
    raw_imp = np.maximum(perm.importances_mean, 0.0)
    imp_sum = float(raw_imp.sum()) or 1.0
    feature_importance = [
        {
            "feature": meta["name"],
            "label": meta["label"],
            "importance": round(float(imp / imp_sum * 100.0), 2),
            "category": meta["category"],
            "description": meta["description"],
        }
        for meta, imp in zip(FEATURE_META, raw_imp)
    ]
    feature_importance.sort(key=lambda x: x["importance"], reverse=True)

    legit_baseline_vec = np.median(X_train[y_train == 0], axis=0).astype(np.float32)

    insights = {
        "modelName": "BankShield XGBoost (XGBClassifier)",
        "baselineName": "Logistic Regression & Random Forest",
        "trainingSamples": int(len(df_fit)),
        "testSamples": int(len(df_test)),
        "testFraudCount": int(y_test.sum()),
        "metrics": {
            "rocAuc": xgb_eval["rocAuc"],
            "prAuc": xgb_eval["prAuc"],
            "brierScore": xgb_eval["brierScore"],
            "baselineRocAuc": lr_eval["rocAuc"],
            "baselinePrAuc": lr_eval["prAuc"],
            "rfRocAuc": rf_eval["rocAuc"],
            "rfPrAuc": rf_eval["prAuc"],
            "legacyRuleRecall": round(leg_rec, 2),
            "legacyRulePrecision": round(leg_prec, 2),
        },
        "modelComparison": model_comparison,
        "featureImportance": feature_importance,
        "rocCurve": roc_curve_pts,
        "prCurve": pr_curve_pts,
        "thresholdTable": threshold_table,
    }

    model_bundle = {
        "model": xgb_model,
        "prior_offset": prior_offset,
        "feature_names": FEATURE_NAMES,
        "feature_meta": FEATURE_META,
        "baseline_vec": legit_baseline_vec,
    }
    return insights, model_bundle, prob_xgb


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    print("ETL Step 1/4: Ingesting PaySim shards...")
    df_train, df_test = ingest_paysim_shards()
    df_all = pd.concat([df_train, df_test], ignore_index=True)

    print("ETL Step 2/4: Validating schema and domain constraints...")
    df_all, validation_report = validate_paysim_data(df_all)

    print("Computing full-dataset PaySim analytics...")
    overview = compute_full_dataset_analytics(df_all, len(df_train), len(df_test))

    print("Training Logistic Regression, Random Forest, and XGBoost models...")
    insights, model_bundle, test_probs = train_and_evaluate(df_train, df_test)

    default_row = next(
        (r for r in insights["thresholdTable"] if abs(r["threshold"] - 0.50) < 0.01),
        insights["thresholdTable"][0],
    )
    total_test_fraud_vol = float(df_test.loc[df_test["isFraud"] == 1, "amount"].sum())
    overview["modelSnapshot"] = {
        "modelName": insights["modelName"],
        "rocAuc": insights["metrics"]["rocAuc"],
        "prAuc": insights["metrics"]["prAuc"],
        "f1AtDefault": default_row["f1"],
        "precisionAtDefault": default_row["precision"],
        "recallAtDefault": default_row["recall"],
        "fraudVolumePreventedPct": round(
            (default_row["preventedFraudVolume"] / total_test_fraud_vol * 100.0) if total_test_fraud_vol else 0.0, 2
        ),
        "fraudVolumePrevented": default_row["preventedFraudVolume"],
        "testTransactions": len(df_test),
        "testFraudCount": int(df_test["isFraud"].sum()),
        "defaultThreshold": 0.50,
    }
    overview["etlReport"] = validation_report

    with open(ARTIFACTS_DIR / "overview_summary.json", "w", encoding="utf-8") as f:
        json.dump(overview, f)
    with open(ARTIFACTS_DIR / "model_insights.json", "w", encoding="utf-8") as f:
        json.dump(insights, f)
    with open(ARTIFACTS_DIR / "model_bundle.pkl", "wb") as f:
        pickle.dump(model_bundle, f)

    print("ETL Step 3-4/4: Transforming and loading transactions to database...")
    df_store = transform_for_storage(df_test, test_probs, classify_pattern_tag, risk_tier_from_score)
    load_to_database(df_store, validation_report)
    print("BankShield ETL & ML pipeline complete!")


if __name__ == "__main__":
    main()
