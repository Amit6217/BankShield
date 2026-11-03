# BankShield API Documentation

## Base URL

```
http://localhost:8000
```

## Authentication

No authentication is currently required (synthetic data demonstration).

---

## Endpoints

### 1. Health Check

```
GET /health
```

**Response** (200 OK):
```json
{
  "status": "healthy",
  "model_loaded": true,
  "database": "connected",
  "version": "1.0.0"
}
```

---

### 2. Single Transaction Prediction

```
POST /api/v1/predict
```

**Request Body**:
```json
{
  "type": "TRANSFER",
  "amount": 50000.0,
  "oldbalanceOrg": 100000.0,
  "oldbalanceDest": 20000.0,
  "step": 100
}
```

**Response** (200 OK):
```json
{
  "prediction": "FRAUD",
  "fraud_probability": 0.8523,
  "risk_level": "HIGH",
  "model_version": "1.0"
}
```

**Error Responses**:
- `422`: Invalid request body
- `503`: Model not loaded

---

### 3. Batch Prediction

```
POST /api/v1/predict/batch
```

**Request Body**:
```json
{
  "transactions": [
    {
      "type": "TRANSFER",
      "amount": 50000.0,
      "oldbalanceOrg": 100000.0,
      "oldbalanceDest": 20000.0,
      "step": 100
    },
    {
      "type": "PAYMENT",
      "amount": 500.0,
      "oldbalanceOrg": 10000.0,
      "oldbalanceDest": 5000.0,
      "step": 50
    }
  ]
}
```

**Response** (200 OK):
```json
{
  "predictions": [
    {
      "prediction": "FRAUD",
      "fraud_probability": 0.8523,
      "risk_level": "HIGH",
      "model_version": "1.0"
    },
    {
      "prediction": "LEGITIMATE",
      "fraud_probability": 0.0234,
      "risk_level": "LOW",
      "model_version": "1.0"
    }
  ],
  "total": 2
}
```

**Limits**: Maximum 100 transactions per batch.

---

### 4. List Transactions

```
GET /api/v1/transactions?page=1&page_size=20&transaction_type=TRANSFER&min_amount=1000
```

**Query Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `page_size` | int | 20 | Items per page (max 100) |
| `transaction_type` | string | - | Filter by type |
| `min_amount` | float | - | Minimum amount |
| `max_amount` | float | - | Maximum amount |
| `min_step` | int | - | Minimum step |
| `max_step` | int | - | Maximum step |
| `is_fraud` | int | - | Filter by fraud status (0 or 1) |

**Response** (200 OK):
```json
{
  "items": [...],
  "total": 1500,
  "page": 1,
  "page_size": 20
}
```

---

### 5. Get Transaction

```
GET /api/v1/transactions/{transaction_id}
```

**Response** (200 OK): Transaction object

**Error**: `404` if not found

---

### 6. Analytics Summary

```
GET /api/v1/analytics/summary
```

**Response** (200 OK):
```json
{
  "total_transactions": 10000,
  "total_volume": 125000000.0,
  "fraud_count": 130,
  "fraud_rate": 0.013,
  "total_predictions": 500,
  "high_risk_count": 45,
  "risk_distribution": {"HIGH": 45, "MEDIUM": 120, "LOW": 335},
  "transaction_type_distribution": {
    "PAYMENT": 3500,
    "CASH_OUT": 3500,
    "TRANSFER": 1500,
    "CASH_IN": 1000,
    "DEBIT": 500
  }
}
```

---

### 7. Fraud by Type

```
GET /api/v1/analytics/fraud-by-type
```

---

### 8. Volume by Step

```
GET /api/v1/analytics/volume-by-step
```

---

### 9. Model Information

```
GET /api/v1/model/info
```

**Response** (200 OK):
```json
{
  "model_name": "xgboost",
  "version": "1.0",
  "training_date": "2024-01-15T10:30:00",
  "evaluation_metrics": {
    "precision": 0.95,
    "recall": 0.89,
    "f1_score": 0.92,
    "pr_auc": 0.94,
    "roc_auc": 0.98
  },
  "feature_list": ["amount", "oldbalance_org", ...],
  "is_loaded": true
}
```

---

## Error Response Format

```json
{
  "detail": "Description of the error"
}
```

## OpenAPI Documentation

Interactive API documentation is available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
