"""
Tests for ML model training and prediction.
"""

import sys
from pathlib import Path

import pandas as pd
import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def training_data(sample_transformed_dataframe):
    """Prepare training data with features."""
    from ml.feature_engineering import engineer_features, get_feature_columns
    from ml.preprocessing import build_preprocessing_pipeline, get_numeric_features, get_categorical_features

    featured = engineer_features(sample_transformed_dataframe)
    feature_cols = get_feature_columns()

    X = featured[feature_cols]
    y = featured["is_fraud"]

    pipeline = build_preprocessing_pipeline(feature_cols)
    X_transformed = pipeline.fit_transform(X)

    return X, y, pipeline, X_transformed


class TestModelTraining:
    """Tests for model training."""

    def test_preprocessing_pipeline_builds(self):
        """Test that the preprocessing pipeline can be built."""
        from ml.preprocessing import build_preprocessing_pipeline
        from ml.feature_engineering import get_feature_columns

        pipeline = build_preprocessing_pipeline(get_feature_columns())
        assert pipeline is not None

    def test_preprocessing_pipeline_transforms(self, training_data):
        """Test that the pipeline transforms data correctly."""
        X, y, pipeline, X_transformed = training_data
        assert X_transformed.shape[0] == len(X)
        assert X_transformed.shape[1] > 0

    def test_feature_engineering_consistency(self, sample_transformed_dataframe):
        """Test that feature engineering produces same columns consistently."""
        from ml.feature_engineering import engineer_features, get_feature_columns

        result1 = engineer_features(sample_transformed_dataframe)
        result2 = engineer_features(sample_transformed_dataframe)

        assert list(result1.columns) == list(result2.columns)
        assert result1.equals(result2)


class TestModelPrediction:
    """Tests for model prediction."""

    def test_predict_returns_required_fields(self, training_data, tmp_path):
        """Test that prediction returns required fields."""
        from sklearn.ensemble import RandomForestClassifier
        from ml.predict import predict_single
        import joblib

        X, y, pipeline, X_transformed = training_data

        # Train a simple model
        model = RandomForestClassifier(n_estimators=10, random_state=42)
        model.fit(X_transformed, y)

        # Save artifacts
        model_path = tmp_path / "test_model.joblib"
        pipeline_path = tmp_path / "test_pipeline.joblib"
        joblib.dump(model, model_path)
        joblib.dump(pipeline, pipeline_path)

        # Test prediction
        from ml.predict import load_model_artifacts

        loaded_model, loaded_pipeline, _ = load_model_artifacts(
            str(model_path), str(pipeline_path)
        )

        features = {
            "step": 100,
            "transaction_type": "TRANSFER",
            "amount": 50000,
            "oldbalance_org": 100000,
            "oldbalance_dest": 20000,
        }

        result = predict_single(loaded_model, loaded_pipeline, features)
        assert "prediction" in result
        assert "fraud_probability" in result
        assert "risk_level" in result
        assert result["prediction"] in [0, 1]
        assert 0.0 <= result["fraud_probability"] <= 1.0
        assert result["risk_level"] in ["LOW", "MEDIUM", "HIGH"]
