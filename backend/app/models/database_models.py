"""
BankShield Database ORM Models.

SQLAlchemy models for transactions, predictions, and model registry.
"""

from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Text,
    ForeignKey,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.app.database import Base


class Transaction(Base):
    """Stores processed transaction records from PaySim dataset."""

    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(String(64), unique=True, nullable=False, index=True)
    step = Column(Integer, nullable=False)
    transaction_type = Column(String(20), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    name_orig = Column(String(64), nullable=False)
    oldbalance_org = Column(Float, nullable=False, default=0)
    newbalance_org = Column(Float, nullable=False, default=0)
    name_dest = Column(String(64), nullable=False)
    oldbalance_dest = Column(Float, nullable=False, default=0)
    newbalance_dest = Column(Float, nullable=False, default=0)
    is_fraud = Column(Integer, default=0)
    is_flagged_fraud = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to predictions
    predictions = relationship("Prediction", back_populates="transaction")

    __table_args__ = (
        Index("idx_transactions_fraud", "is_fraud"),
        Index("idx_transactions_step", "step"),
        Index("idx_transactions_amount", "amount"),
    )

    def __repr__(self) -> str:
        return (
            f"<Transaction(id={self.transaction_id}, type={self.transaction_type}, "
            f"amount={self.amount}, fraud={self.is_fraud})>"
        )


class Prediction(Base):
    """Stores model prediction results for transactions."""

    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(
        String(64), ForeignKey("transactions.transaction_id"), nullable=True
    )
    predicted_class = Column(String(20), nullable=False)
    fraud_probability = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False, index=True)
    model_version = Column(String(20), nullable=False)
    model_name = Column(String(100))
    features_used = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to transaction
    transaction = relationship("Transaction", back_populates="predictions")

    __table_args__ = (
        Index("idx_predictions_created", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<Prediction(transaction={self.transaction_id}, "
            f"class={self.predicted_class}, prob={self.fraud_probability:.3f})>"
        )


class ModelRegistry(Base):
    """Tracks trained models, versions, and performance metrics."""

    __tablename__ = "model_registry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False)
    version = Column(String(20), nullable=False)
    artifact_path = Column(String(500), nullable=False)
    pipeline_path = Column(String(500))
    feature_list = Column(Text)
    training_date = Column(DateTime, nullable=False)
    evaluation_metrics = Column(Text)  # JSON string
    is_active = Column(Integer, default=0, index=True)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("model_name", "version", name="uq_model_version"),
    )

    def __repr__(self) -> str:
        return (
            f"<ModelRegistry(name={self.model_name}, version={self.version}, "
            f"active={self.is_active})>"
        )
