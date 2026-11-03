"""
BankShield Transaction Service.

Query logic for transactions with pagination and filtering.
"""

from sqlalchemy.orm import Session, Query

from backend.app.models.database_models import Transaction
from backend.app.api.schemas.transaction import TransactionFilter
from backend.app.utils.exceptions import TransactionNotFoundError
from backend.app.utils.logging import get_logger

logger = get_logger(__name__)


def _apply_filters(query: Query, filters: TransactionFilter | None) -> Query:
    """
    Apply optional filter criteria to a transaction query.

    Args:
        query: Base SQLAlchemy query on the Transaction model.
        filters: Optional TransactionFilter with filter values.

    Returns:
        Filtered query.
    """
    if filters is None:
        return query

    if filters.transaction_type is not None:
        query = query.filter(Transaction.transaction_type == filters.transaction_type)
    if filters.min_amount is not None:
        query = query.filter(Transaction.amount >= filters.min_amount)
    if filters.max_amount is not None:
        query = query.filter(Transaction.amount <= filters.max_amount)
    if filters.min_step is not None:
        query = query.filter(Transaction.step >= filters.min_step)
    if filters.max_step is not None:
        query = query.filter(Transaction.step <= filters.max_step)
    if filters.is_fraud is not None:
        query = query.filter(Transaction.is_fraud == filters.is_fraud)

    return query


def get_transactions(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    filters: TransactionFilter | None = None,
) -> list[Transaction]:
    """
    Retrieve a paginated list of transactions.

    Args:
        db: Active SQLAlchemy session.
        page: Page number (1-indexed).
        page_size: Number of items per page.
        filters: Optional filter criteria.

    Returns:
        List of Transaction ORM instances for the requested page.
    """
    query = db.query(Transaction)
    query = _apply_filters(query, filters)

    offset = (page - 1) * page_size
    return query.order_by(Transaction.id).offset(offset).limit(page_size).all()


def get_transaction_by_id(db: Session, transaction_id: str) -> Transaction:
    """
    Retrieve a single transaction by its transaction_id string.

    Args:
        db: Active SQLAlchemy session.
        transaction_id: Unique transaction identifier.

    Returns:
        The matching Transaction ORM instance.

    Raises:
        TransactionNotFoundError: If no transaction matches.
    """
    transaction = (
        db.query(Transaction)
        .filter(Transaction.transaction_id == transaction_id)
        .first()
    )

    if transaction is None:
        raise TransactionNotFoundError(transaction_id)

    return transaction


def count_transactions(
    db: Session,
    filters: TransactionFilter | None = None,
) -> int:
    """
    Count transactions matching the given filters.

    Args:
        db: Active SQLAlchemy session.
        filters: Optional filter criteria.

    Returns:
        Total count of matching transactions.
    """
    query = db.query(Transaction)
    query = _apply_filters(query, filters)
    return query.count()
