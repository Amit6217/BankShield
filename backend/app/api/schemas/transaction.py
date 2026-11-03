"""
BankShield Transaction Pydantic Schemas.

Request/response models for transaction endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class TransactionBase(BaseModel):
    """Base transaction fields shared across create/update schemas."""

    type: str = Field(..., alias="type", description="Transaction type (e.g. PAYMENT, TRANSFER)")
    amount: float = Field(..., gt=0, description="Transaction amount")
    oldbalanceOrg: float = Field(..., alias="oldbalanceOrg", ge=0, description="Origin account balance before transaction")
    oldbalanceDest: float = Field(..., alias="oldbalanceDest", ge=0, description="Destination account balance before transaction")
    step: int = Field(..., ge=0, description="Simulation time step")

    model_config = ConfigDict(populate_by_name=True)


class TransactionCreate(TransactionBase):
    """Schema for creating a new transaction via the API."""

    pass


class TransactionResponse(BaseModel):
    """Schema for a single transaction returned from the API."""

    id: int
    transaction_id: str
    step: int
    transaction_type: str
    amount: float
    name_orig: str
    oldbalance_org: float
    newbalance_org: float
    name_dest: str
    oldbalance_dest: float
    newbalance_dest: float
    is_fraud: int
    is_flagged_fraud: int
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class TransactionListResponse(BaseModel):
    """Paginated list of transactions."""

    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int


class TransactionFilter(BaseModel):
    """Optional filter parameters for querying transactions."""

    transaction_type: Optional[str] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    risk_level: Optional[str] = None
    min_step: Optional[int] = None
    max_step: Optional[int] = None
    is_fraud: Optional[int] = None
