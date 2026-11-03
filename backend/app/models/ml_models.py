"""
BankShield ML Model Loader.

Handles loading and caching of ML model artifacts for inference.
"""

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from backend.app.config import get_settings
from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import ModelNotFoundError, ModelPredictionError

logger = get_logger(__name__)


class FraudDetectionModel:
    """Wrapper for the trained fraud detection model and preprocessing pipeline."""

    def __init__(self):
        self.model = None
        self.pipeline = None
        self.feature_list: list[str] = []
        self.model_metadata: dict[str, Any] = {}
        self._loaded = False

    def load(self, model_path: str | None = None, pipeline_path: str | None = None) -> None:
        """
        Load model and preprocessing pipeline from disk.

        Args:
            model_path: Path to the saved model artifact.
            pipeline_path: Path to the saved preprocessing pipeline.

        Raises:
            ModelNotFoundError: If model files are not found.
        """
        settings = get_settings()
        model_path = model_path or settings.model_path
        pipeline_path = pipeline_path or settings.pipeline_path

        model_file = Path(model_path)
        pipeline_file = Path(pipeline_path)

        if not model_file.exists():
            raise ModelNotFoundError(f"Model file not found: {model_path}")
        if not pipeline_file.exists():
            raise ModelNotFoundError(f"Pipeline file not found: {pipeline_path}")

        try:
            self.model = joblib.load(model_file)
            self.pipeline = joblib.load(pipeline_file)
            logger.info("Loaded model from %s", model_path)
            logger.info("Loaded pipeline from %s", pipeline_path)

            # Load metadata if available
            metadata_path = model_file.parent / "model_metadata.json"
            if metadata_path.exists():
                with open(metadata_path, "r") as f:
                    self.model_metadata = json.load(f)
                self.feature_list = self.model_metadata.get("feature_list", [])
                logger.info("Loaded model metadata with %d features", len(self.feature_list))

            self._loaded = True

        except Exception as e:
            logger.error("Failed to load model artifacts: %s", str(e))
            raise ModelNotFoundError(f"Failed to load model: {str(e)}")

    @property
    def is_loaded(self) -> bool:
        """Check if model is loaded and ready for predictions."""
        return self._loaded

    def predict(self, features: dict[str, Any]) -> dict[str, Any]:
        """
        Make a fraud prediction for a single transaction.

        Args:
            features: Dictionary of transaction features.

        Returns:
            Dictionary with prediction, probability, and risk level.

        Raises:
            ModelPredictionError: If prediction fails.
        """
        if not self._loaded:
            raise ModelPredictionError("Model is not loaded. Call load() first.")

        try:
            import pandas as pd
            from ml.feature_engineering import engineer_features, get_feature_columns

            # Create DataFrame from input features
            df = pd.DataFrame([features])

            # Apply domain-specific feature engineering
            df_featured = engineer_features(df)
            feature_cols = get_feature_columns()
            X = df_featured[feature_cols]

            # Apply fitted preprocessing pipeline
            X_trans = self.pipeline.transform(X)

            # Get prediction and probability
            prediction = self.model.predict(X_trans)[0]
            if hasattr(self.model, "predict_proba"):
                probabilities = self.model.predict_proba(X_trans)[0]
                fraud_probability = float(probabilities[1])
            elif hasattr(self.model, "decision_function"):
                scores = self.model.decision_function(X_trans)
                fraud_probability = float(1.0 / (1.0 + np.exp(-scores[0])))
            else:
                fraud_probability = float(prediction)

            # Determine risk level
            risk_level = self._calculate_risk_level(fraud_probability)

            return {
                "prediction": "FRAUD" if int(prediction) == 1 else "LEGITIMATE",
                "fraud_probability": round(fraud_probability, 4),
                "risk_level": risk_level,
                "model_version": self.model_metadata.get("version", "1.0"),
            }

        except Exception as e:
            logger.error("Prediction failed: %s", str(e))
            raise ModelPredictionError(f"Prediction failed: {str(e)}")

    def predict_batch(self, features_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Make fraud predictions for a batch of transactions.

        Args:
            features_list: List of transaction feature dictionaries.

        Returns:
            List of prediction result dictionaries.
        """
        return [self.predict(features) for features in features_list]

    @staticmethod
    def _calculate_risk_level(fraud_probability: float) -> str:
        """
        Categorize fraud probability into risk levels.

        Args:
            fraud_probability: Probability of fraud (0.0 to 1.0).

        Returns:
            Risk level string: LOW, MEDIUM, or HIGH.
        """
        if fraud_probability >= 0.7:
            return "HIGH"
        elif fraud_probability >= 0.3:
            return "MEDIUM"
        else:
            return "LOW"


# Singleton model instance
_model_instance: FraudDetectionModel | None = None


def get_model() -> FraudDetectionModel:
    """Get or create the singleton model instance."""
    global _model_instance
    if _model_instance is None:
        _model_instance = FraudDetectionModel()
    return _model_instance
