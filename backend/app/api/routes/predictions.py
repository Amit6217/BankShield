"""
BankShield Prediction Routes.

Endpoints for single and batch fraud predictions, plus model metadata.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db, get_fraud_model
from backend.app.models.ml_models import FraudDetectionModel
from backend.app.api.schemas.prediction import (
    PredictionRequest,
    PredictionResponse,
    BatchPredictionRequest,
    BatchPredictionResponse,
    ModelInfoResponse,
)
from backend.app.services.prediction_service import (
    make_prediction,
    make_batch_predictions,
)
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict_single(
    request: PredictionRequest,
    model: FraudDetectionModel = Depends(get_fraud_model),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """
    Predict fraud likelihood for a single transaction.

    Returns prediction class, probability, risk level, and model version.
    Returns 503 if the model is not loaded.
    """
    if not model.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="Fraud detection model is not loaded. Please try again later.",
        )

    features = request.model_dump(by_alias=True)
    result = make_prediction(model=model, features_dict=features, db_session=db, save=True)

    return PredictionResponse(**result)


@router.post("/predict/batch", response_model=BatchPredictionResponse)
def predict_batch(
    request: BatchPredictionRequest,
    model: FraudDetectionModel = Depends(get_fraud_model),
    db: Session = Depends(get_db),
) -> BatchPredictionResponse:
    """
    Predict fraud likelihood for a batch of transactions (max 100).

    Returns a list of prediction results and the total count.
    Returns 503 if the model is not loaded.
    """
    if not model.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="Fraud detection model is not loaded. Please try again later.",
        )

    features_list = [txn.model_dump(by_alias=True) for txn in request.transactions]
    results = make_batch_predictions(
        model=model, features_list=features_list, db_session=db, save=True,
    )

    return BatchPredictionResponse(
        predictions=[PredictionResponse(**r) for r in results],
        total=len(results),
    )


@router.get("/model/info", response_model=ModelInfoResponse)
def model_info(
    model: FraudDetectionModel = Depends(get_fraud_model),
) -> ModelInfoResponse:
    """
    Return metadata about the currently loaded fraud detection model.
    """
    metadata = model.model_metadata

    return ModelInfoResponse(
        model_name=metadata.get("model_name", "FraudDetectionModel"),
        version=metadata.get("version", "1.0"),
        training_date=metadata.get("training_date"),
        evaluation_metrics=metadata.get("evaluation_metrics"),
        feature_list=model.feature_list or [],
        is_loaded=model.is_loaded,
    )
