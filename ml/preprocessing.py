"""
BankShield ML Preprocessing Pipeline.

Builds scikit-learn transformers for numerical scaling and categorical encoding.
Ensures identical transformations between model training and inference.
"""

from typing import List
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline

from ml.feature_engineering import get_feature_columns


CATEGORICAL_FEATURES: List[str] = ["transaction_type"]


def get_categorical_features() -> List[str]:
    """Return categorical feature names."""
    return list(CATEGORICAL_FEATURES)


def get_numeric_features(feature_columns: List[str] | None = None) -> List[str]:
    """
    Return numerical feature names from the feature columns list.

    Args:
        feature_columns: Optional feature list. If None, uses default get_feature_columns().

    Returns:
        List of numeric feature names.
    """
    cols = feature_columns if feature_columns is not None else get_feature_columns()
    return [col for col in cols if col not in CATEGORICAL_FEATURES]


def build_preprocessing_pipeline(feature_columns: List[str] | None = None) -> ColumnTransformer:
    """
    Build scikit-learn ColumnTransformer for preprocessing.

    - Numerical features are standardized using StandardScaler.
    - Categorical features (transaction_type) are one-hot encoded.

    Args:
        feature_columns: Feature names to include.

    Returns:
        Configured ColumnTransformer instance.
    """
    numeric_cols = get_numeric_features(feature_columns)
    categorical_cols = get_categorical_features()

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                StandardScaler(),
                numeric_cols,
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_cols,
            ),
        ],
        remainder="drop",
    )

    return preprocessor
