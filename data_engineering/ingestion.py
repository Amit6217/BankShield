"""
BankShield Data Ingestion Module.

Reads raw PaySim CSV data with validation of required columns,
chunked reading for large files, and structured error handling.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import DataIngestionError

logger = get_logger(__name__)

# Columns expected in the PaySim dataset
REQUIRED_COLUMNS: list[str] = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]


def _validate_columns(df: pd.DataFrame) -> None:
    """
    Verify that all required PaySim columns are present.

    Args:
        df: DataFrame whose columns are checked.

    Raises:
        DataIngestionError: If any required columns are missing.
    """
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise DataIngestionError(
            f"Missing required columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )


def ingest_csv(
    file_path: str | Path,
    chunksize: Optional[int] = 50_000,
) -> pd.DataFrame:
    """
    Read a PaySim CSV file into a pandas DataFrame.

    Supports chunked reading for large files.  After reading, validates
    that all required columns are present.

    Args:
        file_path: Path to the CSV file.
        chunksize: Number of rows per chunk when reading.  Set to ``None``
                   to read the entire file in one pass.

    Returns:
        A ``pd.DataFrame`` containing the raw transaction data.

    Raises:
        DataIngestionError: On file-not-found, encoding errors, missing
                            columns, or any other read failure.
    """
    file_path = Path(file_path)
    logger.info("Starting CSV ingestion from %s", file_path)

    if not file_path.exists():
        raise DataIngestionError(f"File not found: {file_path}")

    if not file_path.is_file():
        raise DataIngestionError(f"Path is not a file: {file_path}")

    try:
        if chunksize is not None:
            logger.info(
                "Reading in chunks of %s rows …", f"{chunksize:,}"
            )
            chunks: list[pd.DataFrame] = []
            reader = pd.read_csv(
                file_path,
                chunksize=chunksize,
                encoding="utf-8",
                on_bad_lines="warn",
            )
            for i, chunk in enumerate(reader):
                chunks.append(chunk)
                logger.debug(
                    "Chunk %d: %s rows read", i + 1, f"{len(chunk):,}"
                )
            df = pd.concat(chunks, ignore_index=True)
        else:
            df = pd.read_csv(
                file_path,
                encoding="utf-8",
                on_bad_lines="warn",
            )

        logger.info("Total records ingested: %s", f"{len(df):,}")

    except UnicodeDecodeError as exc:
        raise DataIngestionError(
            f"Encoding error reading {file_path}: {exc}"
        ) from exc
    except pd.errors.ParserError as exc:
        raise DataIngestionError(
            f"Malformed CSV data in {file_path}: {exc}"
        ) from exc
    except Exception as exc:
        raise DataIngestionError(
            f"Unexpected error during ingestion: {exc}"
        ) from exc

    # Validate required columns
    _validate_columns(df)
    logger.info("All required columns validated successfully")

    return df
