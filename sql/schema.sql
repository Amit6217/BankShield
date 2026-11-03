-- BankShield Database Schema
-- PostgreSQL / SQLite compatible

-- ============================================================
-- Table: transactions
-- Stores processed transaction records from PaySim dataset
-- ============================================================
CREATE TABLE IF NOT EXISTS transactions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id  VARCHAR(64) UNIQUE NOT NULL,
    step            INTEGER NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    amount          REAL NOT NULL,
    name_orig       VARCHAR(64) NOT NULL,
    oldbalance_org  REAL NOT NULL DEFAULT 0,
    newbalance_org  REAL NOT NULL DEFAULT 0,
    name_dest       VARCHAR(64) NOT NULL,
    oldbalance_dest REAL NOT NULL DEFAULT 0,
    newbalance_dest REAL NOT NULL DEFAULT 0,
    is_fraud        INTEGER DEFAULT 0,
    is_flagged_fraud INTEGER DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(transaction_type);
CREATE INDEX IF NOT EXISTS idx_transactions_fraud ON transactions(is_fraud);
CREATE INDEX IF NOT EXISTS idx_transactions_step ON transactions(step);
CREATE INDEX IF NOT EXISTS idx_transactions_amount ON transactions(amount);

-- ============================================================
-- Table: predictions
-- Stores model prediction results for transactions
-- ============================================================
CREATE TABLE IF NOT EXISTS predictions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id  VARCHAR(64),
    predicted_class VARCHAR(20) NOT NULL,
    fraud_probability REAL NOT NULL,
    risk_level      VARCHAR(20) NOT NULL,
    model_version   VARCHAR(20) NOT NULL,
    model_name      VARCHAR(100),
    features_used   TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id)
);

CREATE INDEX IF NOT EXISTS idx_predictions_transaction ON predictions(transaction_id);
CREATE INDEX IF NOT EXISTS idx_predictions_risk ON predictions(risk_level);
CREATE INDEX IF NOT EXISTS idx_predictions_created ON predictions(created_at);

-- ============================================================
-- Table: model_registry
-- Tracks trained models, versions, and performance metrics
-- ============================================================
CREATE TABLE IF NOT EXISTS model_registry (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name      VARCHAR(100) NOT NULL,
    version         VARCHAR(20) NOT NULL,
    artifact_path   VARCHAR(500) NOT NULL,
    pipeline_path   VARCHAR(500),
    feature_list    TEXT,
    training_date   TIMESTAMP NOT NULL,
    evaluation_metrics TEXT,
    is_active       INTEGER DEFAULT 0,
    description     TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(model_name, version)
);

CREATE INDEX IF NOT EXISTS idx_model_registry_active ON model_registry(is_active);
