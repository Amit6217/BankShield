"""
BankShield Data Loading Module.

Bulk-inserts transformed transaction records into the database using
SQLAlchemy.  Handles duplicate ``transaction_id`` values gracefully and
uses batch inserts for performance.
"""

from __future__ import annotations

from typing import Optional

import pandas as pd
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import sessionmaker, Session

from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import DatabaseLoadError
from backend.app.database import Base, _get_engine
from backend.app.models.database_models import Transaction

logger = get_logger(__name__)


def _build_engine(database_url: Optional[str] = None):
    """Return a SQLAlchemy engine, using the project helper."""
    return _get_engine(database_url)


def init_database(database_url: Optional[str] = None) -> None:
    """
    Create all database tables if they do not already exist.

    Args:
        database_url: Optional override for the database connection string.
                      When ``None``, the application settings are used.
    """
    engine = _build_engine(database_url)
    # Ensure models are imported so Base.metadata is populated.
    from backend.app.models import database_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialised")


def load_to_database(
    df: pd.DataFrame,
    database_url: Optional[str] = None,
    batch_size: int = 5_000,
) -> dict[str, int]:
    """
    Bulk-insert transaction records into the database.

    Rows whose ``transaction_id`` already exists in the table are
    silently skipped (no error is raised).  Inserts are performed in
    batches of ``batch_size`` rows for memory efficiency.

    Args:
        df: Transformed DataFrame with columns matching the
            :class:`Transaction` model.
        database_url: Optional database connection string override.
        batch_size: Number of rows per batch insert.

    Returns:
        A dict with ``{"inserted": int, "skipped": int}``.

    Raises:
        DatabaseLoadError: If a fatal database error occurs.
    """
    if df.empty:
        logger.warning("Empty DataFrame — nothing to load")
        return {"inserted": 0, "skipped": 0}

    engine = _build_engine(database_url)
    session_factory = sessionmaker(bind=engine)

    # Determine which transaction_ids already exist so we can skip them.
    logger.info(
        "Loading %s records into the database (batch_size=%d) …",
        f"{len(df):,}",
        batch_size,
    )

    total_inserted = 0
    total_skipped = 0

    try:
        session: Session = session_factory()
        try:
            # Fetch existing transaction_ids in one query.
            existing_ids: set[str] = set()
            if inspect(engine).has_table(Transaction.__tablename__):
                rows = session.query(Transaction.transaction_id).all()
                existing_ids = {r[0] for r in rows}

            records = df.to_dict(orient="records")
            batch: list[Transaction] = []

            for record in records:
                txn_id = record.get("transaction_id")
                if txn_id in existing_ids:
                    total_skipped += 1
                    continue

                # Build ORM object; only include columns the model defines.
                txn = Transaction(
                    transaction_id=txn_id,
                    step=record.get("step"),
                    transaction_type=record.get("transaction_type"),
                    amount=record.get("amount"),
                    name_orig=record.get("name_orig"),
                    oldbalance_org=record.get("oldbalance_org", 0),
                    newbalance_org=record.get("newbalance_org", 0),
                    name_dest=record.get("name_dest"),
                    oldbalance_dest=record.get("oldbalance_dest", 0),
                    newbalance_dest=record.get("newbalance_dest", 0),
                    is_fraud=record.get("is_fraud", 0),
                    is_flagged_fraud=record.get("is_flagged_fraud", 0),
                )
                batch.append(txn)
                existing_ids.add(txn_id)  # prevent intra-batch duplicates

                if len(batch) >= batch_size:
                    session.bulk_save_objects(batch)
                    session.commit()
                    total_inserted += len(batch)
                    logger.debug(
                        "Batch committed — %d inserted so far", total_inserted
                    )
                    batch = []

            # Flush remaining rows.
            if batch:
                session.bulk_save_objects(batch)
                session.commit()
                total_inserted += len(batch)

        except Exception as exc:
            session.rollback()
            raise DatabaseLoadError(
                f"Database load failed: {exc}"
            ) from exc
        finally:
            session.close()

    except DatabaseLoadError:
        raise
    except Exception as exc:
        raise DatabaseLoadError(
            f"Could not connect to database: {exc}"
        ) from exc

    logger.info(
        "Database load complete — inserted: %s, skipped: %s",
        f"{total_inserted:,}",
        f"{total_skipped:,}",
    )
    return {"inserted": total_inserted, "skipped": total_skipped}
