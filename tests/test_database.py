"""
Tests for database operations.
"""

import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def db_session(sqlite_db_url):
    """Create a database session for testing."""
    from backend.app.database import Base
    from backend.app.models.database_models import Transaction, Prediction, ModelRegistry

    engine = create_engine(sqlite_db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    yield session

    session.close()
    engine.dispose()


class TestDatabaseModels:
    """Tests for database ORM models."""

    def test_create_transaction(self, db_session):
        """Test creating a transaction record."""
        from backend.app.models.database_models import Transaction

        txn = Transaction(
            transaction_id="test_txn_001",
            step=1,
            transaction_type="TRANSFER",
            amount=50000.0,
            name_orig="C0001",
            oldbalance_org=100000.0,
            newbalance_org=50000.0,
            name_dest="C0002",
            oldbalance_dest=20000.0,
            newbalance_dest=70000.0,
            is_fraud=0,
            is_flagged_fraud=0,
        )
        db_session.add(txn)
        db_session.commit()

        result = db_session.query(Transaction).filter_by(transaction_id="test_txn_001").first()
        assert result is not None
        assert result.amount == 50000.0
        assert result.transaction_type == "TRANSFER"

    def test_create_prediction(self, db_session):
        """Test creating a prediction record."""
        from backend.app.models.database_models import Transaction, Prediction

        # Create transaction first
        txn = Transaction(
            transaction_id="test_txn_002",
            step=1,
            transaction_type="CASH_OUT",
            amount=30000.0,
            name_orig="C0003",
            oldbalance_org=80000.0,
            newbalance_org=50000.0,
            name_dest="C0004",
            oldbalance_dest=10000.0,
            newbalance_dest=40000.0,
        )
        db_session.add(txn)
        db_session.commit()

        pred = Prediction(
            transaction_id="test_txn_002",
            predicted_class="LEGITIMATE",
            fraud_probability=0.12,
            risk_level="LOW",
            model_version="1.0",
            model_name="xgboost",
        )
        db_session.add(pred)
        db_session.commit()

        result = db_session.query(Prediction).filter_by(transaction_id="test_txn_002").first()
        assert result is not None
        assert result.fraud_probability == 0.12
        assert result.risk_level == "LOW"

    def test_create_model_registry(self, db_session):
        """Test creating a model registry record."""
        from backend.app.models.database_models import ModelRegistry
        from datetime import datetime

        model = ModelRegistry(
            model_name="xgboost",
            version="1.0",
            artifact_path="/ml/artifacts/best_model.joblib",
            pipeline_path="/ml/artifacts/preprocessing_pipeline.joblib",
            feature_list="amount,step,oldbalance_org",
            training_date=datetime.utcnow(),
            is_active=1,
        )
        db_session.add(model)
        db_session.commit()

        result = db_session.query(ModelRegistry).filter_by(is_active=1).first()
        assert result is not None
        assert result.model_name == "xgboost"

    def test_transaction_uniqueness(self, db_session):
        """Test that duplicate transaction_ids are rejected."""
        from backend.app.models.database_models import Transaction
        from sqlalchemy.exc import IntegrityError

        txn1 = Transaction(
            transaction_id="unique_test",
            step=1,
            transaction_type="PAYMENT",
            amount=1000.0,
            name_orig="C001",
            name_dest="M001",
        )
        db_session.add(txn1)
        db_session.commit()

        txn2 = Transaction(
            transaction_id="unique_test",
            step=2,
            transaction_type="PAYMENT",
            amount=2000.0,
            name_orig="C002",
            name_dest="M002",
        )
        db_session.add(txn2)

        with pytest.raises(IntegrityError):
            db_session.commit()
