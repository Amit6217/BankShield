# BankShield — Financial Transaction Fraud Detection Platform

BankShield is an end-to-end financial transaction fraud detection, ETL, and risk monitoring platform built on the **PaySim** dataset (`6.36M+` transactions across 5 federated bank partitions).

## Architecture & Stack

- **ETL & Validation (`backend/etl.py`, `backend/db.py`)**
  - Ingests raw PaySim shards (`6,362,620` rows), validates schema, null counts, channel enums, step bounds, and non-negative balances (`etl_validation_report.json`), transforms behavioral/ledger features, and loads indexed records into **PostgreSQL** via SQLAlchemy + `psycopg` (with automatic **SQLite** fallback when `DATABASE_URL` is not configured).
- **ML Pipeline (`backend/ml_pipeline.py`)**
  - Engineers 14 domain-specific ledger, balance-drain, ratio, channel, and temporal features.
  - Trains and benchmarks **Logistic Regression**, **Random Forest**, and **XGBoost (`XGBClassifier`)** on imbalanced PaySim data using **Precision, Recall, F1-score, PR-AUC, and ROC-AUC**.
- **API & Risk Engine (`backend/main.py`)**
  - FastAPI backend exposing `/api/overview`, `/api/model-insights`, filtered/paginated `/api/transactions`, `/api/transactions/{tx_id}`, persistent analyst triage (`PATCH /api/transactions/{tx_id}/triage`), and real-time transaction scoring (`POST /api/score`) with local feature attribution.
- **Dashboard (`frontend/`)**
  - React + TypeScript + Tailwind CSS + Recharts operations console: Command Center, Fraud Patterns, Transaction Explorer, Risk Assessment Lab, and Model Explainability.
- **Containerization (`Dockerfile`, `docker-compose.yml`)**
  - Orchestrates `postgres:16-alpine` and the containerized BankShield app (`FastAPI` + built `React` SPA).

## Quick Start

### Option A: Docker Compose (PostgreSQL + BankShield App)
```bash
docker compose up --build
```
Then open `http://localhost:8000`.

### Option B: Local Python Execution
1. Install backend dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
2. Run ETL + train Logistic Regression, Random Forest, and XGBoost:
   ```bash
   python backend/ml_pipeline.py
   ```
3. Start FastAPI:
   ```bash
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
