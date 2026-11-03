"""
BankShield Model Training Script.

Executes the end-to-end ML training workflow:
1. Load cleaned or raw transaction data
2. Feature engineering & validation
3. Stratified Train / Validation / Test split (70 / 15 / 15)
4. Fit preprocessing pipeline
5. Train Logistic Regression, Random Forest, and XGBoost
6. Select best model based on validation PR-AUC
7. Final evaluation on held-out test set
8. Generate diagnostic plots (Confusion Matrix, ROC, PR curve, Feature Importance)
9. Save artifacts to ml/artifacts/
"""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from backend.app.config import get_settings
from backend.app.utils.logging import setup_logging
from ml.feature_engineering import engineer_features, get_feature_columns
from ml.preprocessing import build_preprocessing_pipeline
from ml.train import train_models, select_best_model, save_model
from ml.evaluate import (
    evaluate_model,
    compare_models,
    save_evaluation_report,
    plot_confusion_matrix,
    plot_roc_curves,
    plot_pr_curves,
)
from ml.explainability import get_feature_importance, plot_feature_importance

logger = setup_logging("bankshield.train")


def parse_args():
    parser = argparse.ArgumentParser(description="Train BankShield fraud detection models.")
    parser.add_argument(
        "--data-path",
        type=str,
        default=None,
        help="Path to CSV dataset (defaults to processed or raw data)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(PROJECT_ROOT / "ml" / "artifacts"),
        help="Directory where model artifacts and plots will be saved",
    )
    parser.add_argument(
        "--no-smote",
        action="store_true",
        help="Disable SMOTE oversampling during training",
    )
    return parser.parse_args()


def load_dataset(data_path: str | None = None) -> pd.DataFrame:
    """Load transaction dataset from specified path or standard locations."""
    settings = get_settings()

    candidates = [
        data_path,
        settings.processed_data_path,
        settings.raw_data_path,
        str(PROJECT_ROOT / "data" / "processed" / "transactions_clean.csv"),
        str(PROJECT_ROOT / "data" / "raw" / "paysim.csv"),
    ]

    for p in candidates:
        if p and Path(p).exists():
            logger.info("Loading transaction dataset from: %s", p)
            return pd.read_csv(p)

    raise FileNotFoundError(
        "No transaction dataset found! Please run:\n"
        "  python scripts/generate_sample_data.py\n"
        "or place PaySim dataset at data/raw/paysim.csv and run:\n"
        "  python scripts/run_pipeline.py"
    )


def main():
    args = parse_args()
    output_dir = Path(args.output_dir)
    plots_dir = output_dir / "plots"
    output_dir.mkdir(parents=True, exist_ok=True)
    plots_dir.mkdir(parents=True, exist_ok=True)

    logger.info("=== Starting BankShield Model Training Pipeline ===")

    # 1. Load data
    df_raw = load_dataset(args.data_path)
    logger.info("Loaded %d transactions. Columns: %s", len(df_raw), list(df_raw.columns))

    # Standardize column naming if raw PaySim
    if "isFraud" in df_raw.columns and "is_fraud" not in df_raw.columns:
        df_raw = df_raw.rename(columns={"isFraud": "is_fraud"})
    if "type" in df_raw.columns and "transaction_type" not in df_raw.columns:
        df_raw = df_raw.rename(columns={"type": "transaction_type"})
    if "oldbalanceOrg" in df_raw.columns and "oldbalance_org" not in df_raw.columns:
        df_raw = df_raw.rename(columns={"oldbalanceOrg": "oldbalance_org"})
    if "oldbalanceDest" in df_raw.columns and "oldbalance_dest" not in df_raw.columns:
        df_raw = df_raw.rename(columns={"oldbalanceDest": "oldbalance_dest"})

    # 2. Feature engineering
    logger.info("Applying domain-specific feature engineering...")
    df_featured = engineer_features(df_raw)
    feature_cols = get_feature_columns()
    logger.info("Engineered %d features: %s", len(feature_cols), feature_cols)

    X = df_featured[feature_cols]
    y = df_featured["is_fraud"].values

    total_samples = len(y)
    fraud_samples = int(np.sum(y == 1))
    fraud_rate = fraud_samples / max(1, total_samples)
    logger.info("Total samples: %d | Fraud: %d (%.2f%%)", total_samples, fraud_samples, fraud_rate * 100)

    # 3. Stratified Split: 70% Train, 15% Validation, 15% Test
    logger.info("Splitting dataset: 70%% Train, 15%% Validation, 15%% Test (stratified)...")
    stratify = y if fraud_samples >= 5 else None

    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.15, stratify=stratify, random_state=42
    )

    stratify_val = y_train_val if np.sum(y_train_val == 1) >= 5 else None
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.1765, stratify=stratify_val, random_state=42
    )

    logger.info(
        "Split sizes: Train=%d (fraud=%d), Val=%d (fraud=%d), Test=%d (fraud=%d)",
        len(y_train), int(np.sum(y_train == 1)),
        len(y_val), int(np.sum(y_val == 1)),
        len(y_test), int(np.sum(y_test == 1)),
    )

    # 4. Preprocessing Pipeline
    logger.info("Building and fitting preprocessing pipeline on training set...")
    pipeline = build_preprocessing_pipeline(feature_cols)
    X_train_trans = pipeline.fit_transform(X_train)
    X_val_trans = pipeline.transform(X_val)
    X_test_trans = pipeline.transform(X_test)

    # 5. Model Training and Comparison
    logger.info("Training candidate models: Logistic Regression, Random Forest, XGBoost...")
    results = train_models(
        X_train=X_train_trans,
        y_train=y_train,
        X_val=X_val_trans,
        y_val=y_val,
        use_smote=not args.no_smote,
        random_state=42,
    )

    # Comparison summary table
    comparison_df = compare_models(results)
    logger.info("\nValidation Performance Comparison:\n%s", comparison_df.to_string(index=False))

    # 6. Select Best Model by Validation PR-AUC
    best_model_name, best_model = select_best_model(results)

    # 7. Final Test Evaluation
    logger.info("Evaluating selected champion model (%s) on held-out Test Set...", best_model_name)
    test_metrics = evaluate_model(best_model, X_test_trans, y_test, model_name=f"{best_model_name} (Test)")
    logger.info(
        "Test Metrics: PR-AUC=%.4f | ROC-AUC=%.4f | F1=%.4f | Recall=%.4f | Precision=%.4f",
        test_metrics["pr_auc"],
        test_metrics["roc_auc"],
        test_metrics["f1_score"],
        test_metrics["recall"],
        test_metrics["precision"],
    )

    # 8. Feature Importance
    try:
        # Extract transformed column names
        onehot_cols = list(pipeline.named_transformers_["cat"].get_feature_names_out(["transaction_type"]))
        num_cols = list(pipeline.named_transformers_["num"].feature_names_in_)
        all_feature_names = num_cols + onehot_cols
    except Exception:
        all_feature_names = [f"feat_{i}" for i in range(X_train_trans.shape[1])]

    importances = get_feature_importance(best_model, all_feature_names)
    if importances:
        top_importances = importances[:10]
        logger.info("Top 5 features for %s: %s", best_model_name, top_importances[:5])
        plot_feature_importance(importances, best_model_name, plots_dir)

    # 9. Diagnostic Plots
    plot_confusion_matrix(test_metrics["confusion_matrix"], best_model_name, plots_dir)
    plot_roc_curves(results, plots_dir)
    plot_pr_curves(results, plots_dir)

    # 10. Save Artifacts & Metadata
    metadata = {
        "model_name": best_model_name,
        "version": "1.0",
        "training_date": datetime.now().isoformat(),
        "total_samples": total_samples,
        "fraud_samples": fraud_samples,
        "fraud_rate": round(fraud_rate, 5),
        "feature_list": feature_cols,
        "transformed_features": all_feature_names,
        "top_features": [x[0] for x in importances[:10]],
        "evaluation_metrics": test_metrics,
        "validation_metrics": results[best_model_name]["val_metrics"],
        "test_metrics": test_metrics,
        "model_comparison": comparison_df.to_dict(orient="records"),
    }

    save_model(best_model, pipeline, metadata, output_dir)
    save_evaluation_report(metadata, output_dir)

    logger.info("=== BankShield ML Training Completed Successfully! ===")


if __name__ == "__main__":
    main()
