# BankShield Data Dictionary

## Source Dataset: PaySim Synthetic Financial Dataset

The PaySim dataset simulates mobile money transactions based on a sample of real transactions from a mobile money service in Africa. It was generated using a simulator called PaySim.

**Source**: [Kaggle - PaySim1](https://www.kaggle.com/datasets/ealaxi/paysim1)

---

## Raw Dataset Columns

| Column | Type | Description |
|--------|------|-------------|
| `step` | Integer | Unit of time in the simulation. 1 step = 1 hour. Total: 744 steps (31 days) |
| `type` | String | Transaction type: CASH_IN, CASH_OUT, DEBIT, PAYMENT, TRANSFER |
| `amount` | Float | Amount of the transaction in local currency |
| `nameOrig` | String | Customer originating the transaction |
| `oldbalanceOrg` | Float | Balance of the origin account before the transaction |
| `newbalanceOrig` | Float | Balance of the origin account after the transaction |
| `nameDest` | String | Customer destination of the transaction |
| `oldbalanceDest` | Float | Balance of the destination account before the transaction |
| `newbalanceDest` | Float | Balance of the destination account after the transaction |
| `isFraud` | Integer (0/1) | Whether the transaction is fraudulent (ground truth) |
| `isFlaggedFraud` | Integer (0/1) | Whether the rule-based system flagged the transaction |

## Transaction Types

| Type | Description |
|------|-------------|
| CASH_IN | Customer deposits cash into the system |
| CASH_OUT | Customer withdraws cash from the system |
| DEBIT | Automated payment deduction |
| PAYMENT | Payment for goods or services |
| TRANSFER | Transfer funds between accounts |

> **Note**: Fraud occurs only in TRANSFER and CASH_OUT transactions in the PaySim dataset.

---

## Database Schema Columns

### `transactions` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Auto-increment primary key |
| `transaction_id` | String(64) | Unique hash-based transaction identifier |
| `step` | Integer | Simulation time step |
| `transaction_type` | String(20) | Transaction type (normalized) |
| `amount` | Float | Transaction amount |
| `name_orig` | String(64) | Origin account identifier |
| `oldbalance_org` | Float | Origin balance before transaction |
| `newbalance_org` | Float | Origin balance after transaction |
| `name_dest` | String(64) | Destination account identifier |
| `oldbalance_dest` | Float | Destination balance before transaction |
| `newbalance_dest` | Float | Destination balance after transaction |
| `is_fraud` | Integer | Ground-truth fraud label |
| `is_flagged_fraud` | Integer | Rule-based system flag |
| `created_at` | Timestamp | Record creation timestamp |

### `predictions` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Auto-increment primary key |
| `transaction_id` | String(64) | Reference to transaction |
| `predicted_class` | String(20) | FRAUD or LEGITIMATE |
| `fraud_probability` | Float | Probability of fraud (0.0 to 1.0) |
| `risk_level` | String(20) | LOW, MEDIUM, or HIGH |
| `model_version` | String(20) | Model version used for prediction |
| `model_name` | String(100) | Name of the model |
| `features_used` | Text | JSON string of features used |
| `created_at` | Timestamp | Prediction timestamp |

### `model_registry` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Auto-increment primary key |
| `model_name` | String(100) | Model algorithm name |
| `version` | String(20) | Model version |
| `artifact_path` | String(500) | Path to saved model file |
| `pipeline_path` | String(500) | Path to preprocessing pipeline |
| `feature_list` | Text | Comma-separated feature names |
| `training_date` | Timestamp | When the model was trained |
| `evaluation_metrics` | Text | JSON string of metrics |
| `is_active` | Integer | Whether this is the active model |
| `description` | Text | Model description |
| `created_at` | Timestamp | Record creation timestamp |

---

## Engineered Features (ML)

| Feature | Type | Description | Leakage Risk |
|---------|------|-------------|--------------|
| `amount` | Float | Raw transaction amount | None |
| `oldbalance_org` | Float | Origin balance before transaction | None |
| `oldbalance_dest` | Float | Destination balance before transaction | None |
| `step` | Integer | Time step in simulation | None |
| `transaction_type` | Categorical | Type of transaction | None |
| `amount_ratio_org` | Float | amount / (oldbalance_org + 1) | None |
| `amount_ratio_dest` | Float | amount / (oldbalance_dest + 1) | None |
| `balance_org_deficit` | Float | max(0, amount - oldbalance_org) | None |
| `is_balance_org_zero` | Binary | 1 if oldbalance_org == 0 | None |
| `is_balance_dest_zero` | Binary | 1 if oldbalance_dest == 0 | None |
| `step_hour` | Integer | step % 24 (simulated hour) | None |
| `step_day` | Integer | step // 24 (simulated day) | None |
| `is_large_transaction` | Binary | 1 if amount > 200,000 | None |
| `amount_log` | Float | log1p(amount) | None |

### Excluded from Features (Leakage Prevention)

| Column | Reason for Exclusion |
|--------|---------------------|
| `isFraud` | Target variable |
| `isFlaggedFraud` | Derived from target / rule-based system |
| `newbalanceOrig` | Post-transaction information |
| `newbalanceDest` | Post-transaction information |
| `nameOrig` | Raw identifier, not predictive |
| `nameDest` | Raw identifier, not predictive |
