"""
BankShield Transaction Routes.

CRUD-style endpoints for querying stored transactions.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.dependencies import get_db
from backend.app.api.schemas.transaction import (
    TransactionResponse,
    TransactionListResponse,
    TransactionFilter,
)
from backend.app.services.transaction_service import (
    get_transactions,
    get_transaction_by_id,
    count_transactions,
)
from backend.app.utils.exceptions import TransactionNotFoundError
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/transactions", tags=["Transactions"])


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    transaction_type: Optional[str] = Query(None, description="Filter by transaction type"),
    min_amount: Optional[float] = Query(None, ge=0, description="Minimum amount"),
    max_amount: Optional[float] = Query(None, ge=0, description="Maximum amount"),
    min_step: Optional[int] = Query(None, ge=0, description="Minimum step"),
    max_step: Optional[int] = Query(None, ge=0, description="Maximum step"),
    is_fraud: Optional[int] = Query(None, ge=0, le=1, description="Fraud flag (0 or 1)"),
    db: Session = Depends(get_db),
) -> TransactionListResponse:
    """
    List transactions with pagination and optional filters.

    Returns a paginated list of transactions matching the given criteria.
    """
    filters = TransactionFilter(
        transaction_type=transaction_type,
        min_amount=min_amount,
        max_amount=max_amount,
        min_step=min_step,
        max_step=max_step,
        is_fraud=is_fraud,
    )

    items = get_transactions(db, page=page, page_size=page_size, filters=filters)
    total = count_transactions(db, filters=filters)

    return TransactionListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_single_transaction(
    transaction_id: str,
    db: Session = Depends(get_db),
) -> TransactionResponse:
    """
    Retrieve a single transaction by its transaction_id.

    Raises 404 if the transaction does not exist.
    """
    try:
        transaction = get_transaction_by_id(db, transaction_id)
    except TransactionNotFoundError:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {transaction_id}")

    return transaction
