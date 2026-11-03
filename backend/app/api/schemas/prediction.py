"""
BankShield Prediction Pydantic Schemas.

Request/response models for prediction endpoints.
"""

from typing import Optional

from pydantic import BaseModel, Field, ConfigDict, field_validator


class PredictionRequest(BaseModel):
    """Schema for a single fraud-prediction request."""

    type: str = Field(..., alias="type", description="Transaction type")
    amount: float = Field(..., gt=0, alias="amount", description="Transaction amount")
    oldbalanceOrg: float = Field(..., ge=0, alias="oldbalanceOrg", description="Origin balance before transaction")
    oldbalanceDest: float = Field(..., ge=0, alias="oldbalanceDest", description="Destination balance before transaction")
    step: int = Field(..., ge=0, alias="step", description="Simulation time step")

    model_config = ConfigDict(populate_by_name=True)


class PredictionResponse(BaseModel):
    """Schema for a single prediction result."""

    prediction: str
    fraud_probability: float
    risk_level: str
    model_version: str


class BatchPredictionRequest(BaseModel):
    """Schema for batch prediction requests (max 100 transactions)."""

    transactions: list[PredictionRequest]

    @field_validator("transactions")
    @classmethod
    def validate_batch_size(cls, v: list[PredictionRequest]) -> list[PredictionRequest]:
        """Ensure the batch does not exceed 100 transactions."""
        if len(v) > 100:
            raise ValueError("Batch size must not exceed 100 transactions")
        if len(v) == 0:
            raise ValueError("Batch must contain at least one transaction")
        return v


class BatchPredictionResponse(BaseModel):
    """Schema for batch prediction results."""

    predictions: list[PredictionResponse]
    total: int


class ModelInfoResponse(BaseModel):
    """Schema describing the currently loaded model."""

    model_name: str
    version: str
    training_date: Optional[str] = None
    evaluation_metrics: Optional[dict] = None
    feature_list: list[str]
    is_loaded: bool
