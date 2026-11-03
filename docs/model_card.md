# BankShield Model Card

## Model Details

| Field | Value |
|-------|-------|
| **Model Name** | BankShield Fraud Detection Model |
| **Task** | Binary Classification (Fraud vs. Legitimate) |
| **Architecture** | Ensemble of Logistic Regression, Random Forest, XGBoost |
| **Best Model** | Selected based on PR-AUC on validation set |
| **Framework** | scikit-learn, XGBoost |
| **Version** | 1.0 |

## Intended Use

- **Primary**: Demonstrate fraud detection techniques on synthetic financial data
- **Users**: Data scientists, ML engineers, developers learning about fraud detection
- **Scope**: Research and educational prototype only

> ⚠️ **This model is trained on synthetic data and must NOT be used for real financial decisions.**

## Training Data

- **Dataset**: PaySim Synthetic Financial Dataset
- **Source**: https://www.kaggle.com/datasets/ealaxi/paysim1
- **Size**: ~6.3 million transactions (full dataset)
- **Target**: `isFraud` (binary)
- **Class Distribution**: ~0.13% fraud, ~99.87% legitimate
- **Split**: 70% train, 15% validation, 15% test (stratified)

## Features

See [Data Dictionary](data_dictionary.md) for full feature descriptions.

14 engineered features derived from transaction metadata, with explicit exclusion of post-transaction and identifier columns to prevent data leakage.

## Class Imbalance Handling

- **SMOTE**: Applied to training data only (not validation/test)
- **Class Weights**: Balanced class weights for Logistic Regression and Random Forest
- **Scale Pos Weight**: Calculated ratio for XGBoost

## Evaluation Metrics

Metrics are computed on the held-out test set. Actual values are populated after training.

| Metric | Description | Why It Matters |
|--------|-------------|----------------|
| Precision | TP / (TP + FP) | Reduces false alarms |
| Recall | TP / (TP + FN) | Catches actual fraud |
| F1-Score | Harmonic mean of Precision and Recall | Balances both concerns |
| PR-AUC | Area under Precision-Recall curve | Primary selection metric for imbalanced data |
| ROC-AUC | Area under ROC curve | Overall discriminative ability |

> **Selection Criterion**: Best model selected by PR-AUC on the validation set. PR-AUC is preferred over accuracy for highly imbalanced datasets.

## Limitations

1. **Synthetic Data**: Patterns may not reflect real-world financial fraud
2. **Static Model**: No online learning or concept drift adaptation
3. **Limited Features**: No account history, behavioral, or network features
4. **Time Simulation**: Steps simulate hours but don't capture real temporal patterns
5. **Single Dataset**: No cross-validation across different data sources
6. **No Adversarial Testing**: Not tested against adversarial attacks

## Ethical Considerations

- This is a synthetic-data demonstration and should not be deployed for real fraud detection
- Real fraud detection systems require extensive regulatory compliance
- Model predictions should never be the sole basis for blocking transactions
- Feature importance shows statistical correlations, not causal relationships

## References

- Lopez-Rojas, E. A., Elmir, A., & Axelsson, S. (2016). PaySim: A financial mobile money simulator for fraud detection.
