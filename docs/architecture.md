# BankShield Architecture

## System Overview

BankShield is a modular financial transaction fraud detection platform built with Python. It processes synthetic financial transaction data, trains machine learning models to detect fraud, serves predictions through a REST API, and presents analytics via an interactive dashboard.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        BankShield Platform                          │
│                                                                     │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────┐  │
│  │  Data Source  │───▶│ ETL Pipeline │───▶│    PostgreSQL /      │  │
│  │  (PaySim CSV) │    │              │    │    SQLite Database    │  │
│  └──────────────┘    │  • Ingest    │    └─────────┬────────────┘  │
│                      │  • Validate  │              │               │
│                      │  • Transform │              │               │
│                      │  • Load      │              ▼               │
│                      └──────────────┘    ┌──────────────────────┐  │
│                                          │   FastAPI Backend     │  │
│  ┌──────────────┐                       │                      │  │
│  │ ML Pipeline  │───▶ Model Artifacts ──▶│  • Health Check      │  │
│  │              │    (joblib files)      │  • Predictions       │  │
│  │  • Features  │                       │  • Transactions      │  │
│  │  • Train     │                       │  • Analytics         │  │
│  │  • Evaluate  │                       │  • Model Info        │  │
│  │  • Save      │                       └─────────┬────────────┘  │
│  └──────────────┘                                 │               │
│                                                   ▼               │
│                                          ┌──────────────────────┐  │
│                                          │ Streamlit Dashboard   │  │
│                                          │                      │  │
│                                          │  • Overview          │  │
│                                          │  • Explorer          │  │
│                                          │  • Fraud Analysis    │  │
│                                          │  • Model Perf.       │  │
│                                          │  • Live Prediction   │  │
│                                          └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Data Engineering Pipeline (`data_engineering/`)

| Module | Responsibility |
|--------|---------------|
| `ingestion.py` | Read CSV data with chunked processing support |
| `validation.py` | Data quality checks and validation reporting |
| `transformation.py` | Column renaming, type casting, ID generation |
| `load.py` | Bulk database insertion with deduplication |
| `pipeline.py` | Orchestrates the full ETL workflow |

### 2. Machine Learning Pipeline (`ml/`)

| Module | Responsibility |
|--------|---------------|
| `feature_engineering.py` | Create predictive features from raw transaction data |
| `preprocessing.py` | Build scikit-learn preprocessing pipeline |
| `train.py` | Train Logistic Regression, Random Forest, XGBoost |
| `evaluate.py` | Compute metrics, generate plots, compare models |
| `predict.py` | Load artifacts and run inference |
| `explainability.py` | Feature importance and prediction explanations |

### 3. FastAPI Backend (`backend/`)

| Module | Responsibility |
|--------|---------------|
| `main.py` | Application entry point, middleware, exception handlers |
| `config.py` | Environment-based configuration |
| `database.py` | SQLAlchemy engine, session management |
| `api/routes/` | HTTP endpoint handlers |
| `api/schemas/` | Pydantic request/response models |
| `services/` | Business logic layer |
| `models/` | ORM models and ML model wrapper |

### 4. Streamlit Dashboard (`dashboard/`)

| Module | Responsibility |
|--------|---------------|
| `app.py` | Main dashboard application |
| `pages/` | Individual dashboard pages |
| `components/` | Reusable UI components and API client |

## Data Flow

1. **Ingestion**: Raw PaySim CSV → validated DataFrame
2. **Transformation**: Cleaned DataFrame → normalized schema with unique IDs
3. **Loading**: Transformed data → PostgreSQL/SQLite transactions table
4. **Feature Engineering**: Transaction records → ML-ready feature vectors
5. **Training**: Features → trained models + preprocessing pipeline
6. **Prediction**: New transaction → model → fraud probability + risk level
7. **Storage**: Predictions saved to predictions table
8. **Visualization**: Dashboard reads from API endpoints

## Technology Stack

- **Language**: Python 3.12+
- **Data**: Pandas, NumPy, SQLAlchemy
- **ML**: scikit-learn, XGBoost, imbalanced-learn
- **API**: FastAPI, Pydantic, Uvicorn
- **Dashboard**: Streamlit, Plotly
- **Database**: PostgreSQL (production), SQLite (development)
- **Deployment**: Docker, Docker Compose
