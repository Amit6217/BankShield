-- BankShield Analytics Queries
-- Useful queries for dashboard and reporting

-- ============================================================
-- Transaction Summary Statistics
-- ============================================================
-- Total transactions and volume
SELECT
    COUNT(*) AS total_transactions,
    SUM(amount) AS total_volume,
    AVG(amount) AS avg_amount,
    MIN(amount) AS min_amount,
    MAX(amount) AS max_amount
FROM transactions;

-- Transaction distribution by type
SELECT
    transaction_type,
    COUNT(*) AS count,
    SUM(amount) AS total_volume,
    AVG(amount) AS avg_amount
FROM transactions
GROUP BY transaction_type
ORDER BY count DESC;

-- ============================================================
-- Fraud Analysis (Ground Truth)
-- ============================================================
-- Fraud rate
SELECT
    is_fraud,
    COUNT(*) AS count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM transactions), 4) AS percentage
FROM transactions
GROUP BY is_fraud;

-- Fraud by transaction type
SELECT
    transaction_type,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    COUNT(*) AS total_count,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 4) AS fraud_rate
FROM transactions
GROUP BY transaction_type
ORDER BY fraud_rate DESC;

-- Fraud amount statistics
SELECT
    transaction_type,
    AVG(CASE WHEN is_fraud = 1 THEN amount END) AS avg_fraud_amount,
    AVG(CASE WHEN is_fraud = 0 THEN amount END) AS avg_legit_amount,
    MAX(CASE WHEN is_fraud = 1 THEN amount END) AS max_fraud_amount
FROM transactions
GROUP BY transaction_type;

-- ============================================================
-- Prediction Analysis
-- ============================================================
-- Risk distribution from predictions
SELECT
    risk_level,
    COUNT(*) AS count,
    AVG(fraud_probability) AS avg_probability
FROM predictions
GROUP BY risk_level
ORDER BY avg_probability DESC;

-- Model prediction performance summary
SELECT
    model_version,
    COUNT(*) AS total_predictions,
    SUM(CASE WHEN predicted_class = 'FRAUD' THEN 1 ELSE 0 END) AS fraud_predictions,
    AVG(fraud_probability) AS avg_fraud_probability
FROM predictions
GROUP BY model_version;

-- High-risk transactions detail
SELECT
    t.transaction_id,
    t.transaction_type,
    t.amount,
    t.name_orig,
    t.name_dest,
    p.fraud_probability,
    p.risk_level,
    p.predicted_class,
    t.is_fraud AS actual_fraud
FROM transactions t
JOIN predictions p ON t.transaction_id = p.transaction_id
WHERE p.risk_level = 'HIGH'
ORDER BY p.fraud_probability DESC
LIMIT 100;

-- ============================================================
-- Temporal Analysis
-- ============================================================
-- Transaction volume by step (time period)
SELECT
    step,
    COUNT(*) AS transaction_count,
    SUM(amount) AS total_volume,
    SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count
FROM transactions
GROUP BY step
ORDER BY step;
