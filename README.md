# 🛡️ BankShield – Financial Transaction Intelligence & Fraud Detection Platform

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-FF4B4B.svg)](https://streamlit.io/)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.0+-FF7A00.svg)](https://xgboost.readthedocs.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED.svg)](https://www.docker.com/)

BankShield is an enterprise-grade, modular financial transaction fraud detection and risk analytics platform. Designed to process streaming or batch transactions, extract leakage-free domain features, train and evaluate machine learning models (Logistic Regression, Random Forest, XGBoost), serve millisecond-latency predictions via a FastAPI REST service, and display real-time fraud metrics via an interactive Streamlit dashboard.

---

## 📌 Table of Contents

1. [Project Overview & Problem Statement](#1-project-overview--problem-statement)
2. [Key Features](#2-key-features)
3. [System Architecture](#3-system-architecture)
4. [Technology Stack](#4-technology-stack)
5. [ETL Data Pipeline](#5-etl-data-pipeline)
6. [Database Schema & Design](#6-database-schema--design)
7. [Machine Learning Methodology](#7-machine-learning-methodology)
8. [Model Evaluation & Selection](#8-model-evaluation--selection)
9. [FastAPI Backend Service](#9-fastapi-backend-service)
10. [Streamlit Risk Intelligence Dashboard](#10-streamlit-risk-intelligence-dashboard)
11. [Installation & Setup](#11-installation--setup)
12. [Running the Application](#12-running-the-application)
13. [Docker & Containerized Deployment](#13-docker--containerized-deployment)
14. [Automated Testing Suite](#14-automated-testing-suite)
15. [Limitations & Future Roadmap](#15-limitations--future-roadmap)
16. [License & Disclaimers](#16-license--disclaimers)

---

## 1. Project Overview & Problem Statement

Financial institutions process millions of electronic transactions daily across multiple payment rails. Among these, fraudulent activities (such as account takeovers, unauthorized cash-outs, and rapid fund dispersals) pose severe financial and reputational risks.

**The Challenges:**
- **Extreme Class Imbalance:** Fraudulent transactions typically represent less than 0.2% of total transaction volume. Standard accuracy is a misleading metric.
- **Strict Latency Constraints:** Real-time scoring APIs must evaluate incoming transactions in milliseconds without post-transaction information.
- **Preventing Target Leakage:** Features that use post-transaction balances (`newbalanceOrig`, `newbalanceDest`) falsely inflate training performance but are unavailable or unstable during live authorization.
- **Explainability:** Compliance teams and risk officers need clear drivers behind risk classifications without treating heuristic models as absolute proof.

**BankShield's Solution:**
BankShield implements a complete, leak-free ML engineering lifecycle coupled with robust database persistence, automated data validation reports, high-throughput REST endpoints, and an executive-grade analytics dashboard.

---

## 2. Key Features

- **Chunked Ingestion & Data Quality Audits:** Ingests large datasets (PaySim 6.3M+ records) with memory efficiency, producing structured validation reports flagging missing values, negative amounts, and anomalies.
- **Leak-Free Feature Engineering:** Derives 14 financial domain features (origin deficit, ratio-to-balance, zero-balance flags, temporal cycles, log volumes) strictly using pre-transaction information.
- **Multi-Model Tournament:** Compares Logistic Regression (class-weighted), Random Forest, and XGBoost using stratified splits and training-only SMOTE oversampling.
- **Autonomous Champion Selection:** Evaluates candidate models on Precision-Recall AUC (PR-AUC) and ROC-AUC, automatically serializing the champion pipeline.
- **FastAPI Production Backend:** RESTful endpoints for single/batch inference, transaction queries, model metadata, and aggregated risk analytics.
- **Interactive Multi-Page Streamlit Dashboard:** Visualizes volume trends, ground-truth fraud rates, model risk tiers, confusion matrices, and allows live interactive simulation.
- **Dual Database Support:** Native PostgreSQL for production with seamless SQLite fallback for local testing and zero-dependency development.

---

## 3. System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        BankShield Platform                             │
│                                                                        │
│  ┌─────────────────┐       ┌─────────────────┐    ┌─────────────────┐  │
│  │   PaySim CSV    │──────▶│  ETL Pipeline   │───▶│  PostgreSQL /   │  │
│  │ (Raw Data Lake) │       │ (Ingest/Clean)  │    │  SQLite DB      │  │
│  └─────────────────┘       └─────────────────┘    └────────┬────────┘  │
│                                                            │           │
│  ┌─────────────────┐       ┌─────────────────┐             │           │
│  │ Feature Eng. &  │──────▶│ Best Model      │             │           │
│  │ Model Training  │       │ (XGBoost/RF)    │             │           │
│  └─────────────────┘       └────────┬────────┘             │           │
│                                     │                      ▼           │
│                                     │             ┌─────────────────┐  │
│                                     └────────────▶│ FastAPI Backend │  │
│                                                   │ (REST Endpoints)│  │
│                                                   └────────┬────────┘  │
│                                                            │           │
│                                                            ▼           │
│                                                   ┌─────────────────┐  │
│                                                   │ Streamlit App   │  │
│                                                   │ (Risk Dashboard)│  │
│                                                   └─────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Technology Stack

| Domain | Technology | Purpose |
|---|---|---|
| **Language** | Python 3.11 / 3.12 | Primary application runtime |
| **Data Processing** | Pandas 2.x, NumPy 1.24+ | Vectorized ETL, transformations, matrix calculations |
| **Database & ORM** | PostgreSQL 16, SQLite3, SQLAlchemy 2.x | Relational transaction and prediction storage |
| **Machine Learning** | Scikit-learn, XGBoost, Imbalanced-learn | Preprocessing, SMOTE oversampling, model training |
| **Artifact Storage** | Joblib, JSON | Serialization of champion estimators and pipelines |
| **Visualization** | Plotly, Matplotlib, Seaborn | Static and dynamic financial risk visualizations |
| **Backend API** | FastAPI, Pydantic v2, Uvicorn | High-throughput asynchronous prediction and analytics API |
| **Frontend UI** | Streamlit | Multi-page analytics portal |
| **Testing** | Pytest, Pytest-asyncio, HTTPX | Unit, integration, and endpoint validation |
| **Containers** | Docker, Docker Compose | Multi-container orchestration |

---

## 5. ETL Data Pipeline

Located in `data_engineering/`, the pipeline executes in four modular stages:

1. **Ingestion (`ingestion.py`):**
   - Supports batch and chunked loading (`chunksize=50,000`).
   - Validates column presence: `step`, `type`, `amount`, `nameOrig`, `oldbalanceOrg`, `newbalanceOrig`, `nameDest`, `oldbalanceDest`, `newbalanceDest`, `isFraud`.
2. **Validation (`validation.py`):**
   - Audits invalid records: negative amounts, unsupported transaction types, balance inconsistencies.
   - Generates a JSON data quality report preserving error details without silent failures.
3. **Transformation (`transformation.py`):**
   - Standardizes schema to `snake_case`.
   - Generates deterministic hash-based transaction IDs (`hashlib.sha256(step + type + amount + origin + dest + idx)`).
   - Casts strict types and filters duplicate records.
4. **Database Loading (`load.py`):**
   - Performs bulk inserts using SQLAlchemy ORM.
   - Gracefully handles duplicate primary keys without crashing.

Run ETL pipeline via:
```bash
python scripts/run_pipeline.py --input data/raw/paysim.csv
```

---

## 6. Database Schema & Design

BankShield utilizes three core relational tables:

### `transactions` Table
Stores raw and transformed transaction history along with ground-truth fraud labels.
- `transaction_id` (VARCHAR(64), Primary Key, Indexed)
- `step` (INTEGER, Indexed)
- `transaction_type` (VARCHAR(20), Indexed)
- `amount` (FLOAT, Indexed)
- `name_orig` (VARCHAR(64)), `oldbalance_org` (FLOAT), `newbalance_org` (FLOAT)
- `name_dest` (VARCHAR(64)), `oldbalance_dest` (FLOAT), `newbalance_dest` (FLOAT)
- `is_fraud` (INTEGER, Indexed)
- `is_flagged_fraud` (INTEGER)
- `created_at` (TIMESTAMP)

### `predictions` Table
Persists all inferences made through the FastAPI endpoint.
- `id` (INTEGER, Primary Key)
- `transaction_id` (VARCHAR(64), Foreign Key -> transactions)
- `predicted_class` (VARCHAR(20))
- `fraud_probability` (FLOAT)
- `risk_level` (VARCHAR(20) - LOW / MEDIUM / HIGH)
- `model_version` (VARCHAR(20))
- `created_at` (TIMESTAMP, Indexed)

### `model_registry` Table
Tracks versioned ML models, weights, evaluation metrics, and active production status.
- `model_name`, `version`, `artifact_path`, `pipeline_path`, `training_date`, `evaluation_metrics` (JSON), `is_active`.

---

## 7. Machine Learning Methodology

### Leakage Prevention
To ensure real-world readiness:
- ❌ Excluded `newbalanceOrig` & `newbalanceDest` (post-transaction balance information).
- ❌ Excluded `isFlaggedFraud` (heuristic flag correlated with label).
- ❌ Excluded raw string identifiers `nameOrig` and `nameDest` (avoids overfitting to specific users).

### Engineered Features
- `amount_ratio_org`: $\frac{\text{amount}}{\text{oldbalance\_org} + 1}$
- `amount_ratio_dest`: $\frac{\text{amount}}{\text{oldbalance\_dest} + 1}$
- `balance_org_deficit`: $\max(0, \text{amount} - \text{oldbalance\_org})$
- `is_balance_org_zero`: Flag if origin account has zero balance
- `is_balance_dest_zero`: Flag if destination has zero balance
- `step_hour`: $\text{step} \pmod{24}$ (simulated hour of the day)
- `step_day`: $\lfloor \text{step} / 24 \rfloor$ (simulated day index)
- `is_large_transaction`: Binary flag for amounts $> 200,000$
- `amount_log`: $\ln(1 + \text{amount})$

### Class Imbalance Handling
- Stratified 70% Train / 15% Validation / 15% Test split.
- **SMOTE** applied strictly to the training fold.
- Candidate models incorporate `class_weight='balanced'` and `scale_pos_weight`.

---

## 8. Model Evaluation & Selection

Models are judged primarily by **Precision-Recall Area Under Curve (PR-AUC)** rather than standard accuracy, ensuring optimal detection of low-frequency fraud without overwhelming compliance analysts with false positives.

```bash
python scripts/train_model.py
```

Generated evaluation outputs saved to `ml/artifacts/`:
- `best_model.joblib`: Serialized champion model.
- `preprocessing_pipeline.joblib`: Standardized ColumnTransformer.
- `model_metadata.json`: Complete hyperparameters, features, and test results.
- `plots/confusion_matrix_*.png`: Confusion matrix visualization.
- `plots/roc_curves_comparison.png`: Receiver Operating Characteristic curves.
- `plots/pr_curves_comparison.png`: Precision-Recall curves.
- `plots/feature_importance_*.png`: Top predictive features.

---

## 9. FastAPI Backend Service

Start backend:
```bash
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive docs at: `http://localhost:8000/docs`

### Key Endpoints:
- `GET /health`: Health status, DB connectivity, model loading status.
- `POST /api/v1/predict`: Real-time transaction scoring.
- `POST /api/v1/predict/batch`: High-throughput scoring (up to 100 transactions/request).
- `GET /api/v1/transactions`: Filterable, paginated transaction queries.
- `GET /api/v1/transactions/{id}`: Transaction inspection.
- `GET /api/v1/analytics/summary`: Aggregate transaction metrics and risk distribution.
- `GET /api/v1/model/info`: Current champion model metadata and test performance.

---

## 10. Streamlit Risk Intelligence Dashboard

Launch dashboard:
```bash
python -m streamlit run dashboard/app.py --server.port 8501
```
Navigate to `http://localhost:8501`.

### Multi-Page Suite:
1. **Overview:** Executive KPI cards (Total Volume, Fraud Count, High-Risk Alerts), volume trendlines, and transaction mix charts.
2. **Transaction Explorer:** Filterable transaction grid with pagination, amount sliders, and transaction inspection expanders.
3. **Fraud Analysis:** Breakdown of fraud rate by transaction type (TRANSFER vs CASH_OUT), amount distributions, and behavioral insights.
4. **Model Performance:** Real-time metrics display (PR-AUC, ROC-AUC, Recall, Precision, F1), confusion matrix, and feature importance rankings.
5. **Live Prediction:** Interactive simulator allowing risk analysts to input custom transaction parameters and review instant risk scores and explanations.

---

## 11. Installation & Setup

### Prerequisites
- Python 3.11+
- Git
- Docker (optional, for PostgreSQL and containerized runs)

### Local Environment Setup
```bash
# Clone the repository
git clone https://github.com/your-username/BankShield.git
cd BankShield

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy configuration
cp .env.example .env
```

---

## 12. Running the Application

### Step 1: Generate or Download Data
For rapid development, generate a realistic sample dataset:
```bash
python scripts/generate_sample_data.py
```
*(Or download the full PaySim dataset from Kaggle and place it at `data/raw/paysim.csv`)*.

### Step 2: Run ETL Pipeline
```bash
python scripts/run_pipeline.py
```

### Step 3: Train Machine Learning Models
```bash
python scripts/train_model.py
```

### Step 4: Launch FastAPI Backend
```bash
python -m uvicorn backend.app.main:app --port 8000 --reload
```

### Step 5: Launch Streamlit Dashboard
```bash
python -m streamlit run dashboard/app.py --server.port 8501
```

---

## 13. Docker & Containerized Deployment

Run the complete multi-service architecture (PostgreSQL 16 + FastAPI + Streamlit):
```bash
docker compose up -d --build
```
- **FastAPI Documentation:** `http://localhost:8000/docs`
- **Streamlit Dashboard:** `http://localhost:8501`
- **PostgreSQL:** `localhost:5432`

Stop services:
```bash
docker compose down
```

---

## 14. Automated Testing Suite

Run all unit and integration tests across ETL, feature engineering, models, database, and APIs:
```bash
pytest tests/ -v
```

---

## 15. Limitations & Future Roadmap

### Current Limitations
- **Synthetic Simulator:** Trained on PaySim synthetic records; live production requires calibration to real banking behaviors.
- **Static Batch Inference:** Models are retrained via batch scripts rather than online continuous learning.

### Future Roadmap
- **Apache Airflow DAGs:** Scheduled ingestion and model retraining orchestrations.
- **Graph Neural Networks (GNN):** Multi-hop fraud syndicate detection analyzing money flows between originator and beneficiary nodes.
- **SHAP TreeExplainer:** Dynamic game-theoretic feature attribution explanations exposed on every prediction endpoint.

---

## 16. License & Disclaimers

This project is licensed under the MIT License.

> **Disclaimer:** BankShield is an educational, research, and technical interview showcase developed using the PaySim synthetic mobile money simulator dataset. It does not process real consumer financial records and should not be used as the sole basis for real-world transaction authorization.
