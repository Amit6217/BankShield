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

## Quick Start

1. Install backend dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
2. Optional — configure PostgreSQL in `.env` (copy `.env.example` to `.env` and set `DATABASE_URL`). If omitted, BankShield defaults to local SQLite.
3. Run ETL + train Logistic Regression, Random Forest, and XGBoost:
   ```bash
   python backend/ml_pipeline.py
   ```
4. Build the frontend (if not already built):
   ```bash
   cd frontend && npm install && npm run build && cd ..
   ```
5. Start FastAPI:
   ```bash
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
   Then open `http://127.0.0.1:8000`.
