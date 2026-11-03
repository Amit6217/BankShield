"""
BankShield ETL Pipeline Orchestrator.

Coordinates the full ingest → validate → transform → load pipeline and
logs timing information for every stage.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

from backend.app.utils.logging import get_logger
from backend.app.utils.exceptions import (
    BankShieldError,
    DataIngestionError,
    DataValidationError,
    DataTransformationError,
    DatabaseLoadError,
)

from data_engineering.ingestion import ingest_csv
from data_engineering.validation import validate_dataframe, save_validation_report
from data_engineering.transformation import transform_dataframe
from data_engineering.load import load_to_database, init_database

logger = get_logger(__name__)


def run_pipeline(
    input_path: str | Path,
    database_url: Optional[str] = None,
    save_processed: bool = True,
    skip_db: bool = False,
) -> dict[str, Any]:
    """
    Orchestrate the full BankShield ETL pipeline.

    Stages:
    1. **Ingest** — read the raw CSV.
    2. **Validate** — run quality checks; produce a report.
    3. **Transform** — rename columns, generate IDs, cast types.
    4. **Save** — (optional) write processed CSV to ``data/processed/``.
    5. **Load** — (optional) bulk-insert into the database.

    Args:
        input_path: Path to the raw PaySim CSV.
        database_url: Optional database connection string override.
        save_processed: Whether to save the transformed CSV to disk.
        skip_db: If ``True``, skip the database loading stage entirely.

    Returns:
        A dict summarising pipeline results::

            {
                "records_ingested": int,
                "records_valid": int,
                "records_loaded": int,
                "validation_report": dict,
                "duration_seconds": float,
            }
    """
    input_path = Path(input_path)
    project_root = Path(__file__).resolve().parent.parent
    pipeline_start = time.perf_counter()

    results: dict[str, Any] = {
        "records_ingested": 0,
        "records_valid": 0,
        "records_loaded": 0,
        "validation_report": {},
        "duration_seconds": 0.0,
    }

    # ── Stage 1: Ingest ──────────────────────────────────────────────────
    try:
        logger.info("═══ Stage 1/5: Ingestion ═══")
        t0 = time.perf_counter()
        raw_df = ingest_csv(input_path)
        results["records_ingested"] = len(raw_df)
        logger.info(
            "Ingestion completed in %.2f s (%s records)",
            time.perf_counter() - t0,
            f"{len(raw_df):,}",
        )
    except DataIngestionError:
        logger.exception("Pipeline aborted during ingestion")
        raise
    except Exception as exc:
        logger.exception("Unexpected error during ingestion")
        raise DataIngestionError(
            f"Ingestion stage failed: {exc}"
        ) from exc

    # ── Stage 2: Validation ──────────────────────────────────────────────
    try:
        logger.info("═══ Stage 2/5: Validation ═══")
        t0 = time.perf_counter()
        clean_df, validation_report = validate_dataframe(raw_df)
        results["records_valid"] = len(clean_df)
        results["validation_report"] = validation_report
        logger.info(
            "Validation completed in %.2f s (%s valid / %s invalid)",
            time.perf_counter() - t0,
            f"{len(clean_df):,}",
            f"{validation_report.get('invalid_records', 0):,}",
        )

        # Persist validation report.
        report_path = project_root / "data" / "processed" / "validation_report.json"
        save_validation_report(validation_report, report_path)
    except DataValidationError:
        logger.exception("Pipeline aborted during validation")
        raise
    except Exception as exc:
        logger.exception("Unexpected error during validation")
        raise DataValidationError(
            f"Validation stage failed: {exc}"
        ) from exc

    # ── Stage 3: Transformation ──────────────────────────────────────────
    try:
        logger.info("═══ Stage 3/5: Transformation ═══")
        t0 = time.perf_counter()
        transformed_df = transform_dataframe(clean_df)
        logger.info(
            "Transformation completed in %.2f s (%s records)",
            time.perf_counter() - t0,
            f"{len(transformed_df):,}",
        )
    except DataTransformationError:
        logger.exception("Pipeline aborted during transformation")
        raise
    except Exception as exc:
        logger.exception("Unexpected error during transformation")
        raise DataTransformationError(
            f"Transformation stage failed: {exc}"
        ) from exc

    # ── Stage 4: Save Processed CSV ──────────────────────────────────────
    if save_processed:
        try:
            logger.info("═══ Stage 4/5: Saving processed CSV ═══")
            t0 = time.perf_counter()
            processed_path = (
                project_root / "data" / "processed" / "transactions_clean.csv"
            )
            processed_path.parent.mkdir(parents=True, exist_ok=True)
            transformed_df.to_csv(processed_path, index=False)
            logger.info(
                "Processed CSV saved to %s in %.2f s",
                processed_path,
                time.perf_counter() - t0,
            )
        except Exception as exc:
            logger.warning(
                "Failed to save processed CSV (non-fatal): %s", exc
            )
    else:
        logger.info("═══ Stage 4/5: Saving processed CSV (skipped) ═══")

    # ── Stage 5: Database Load ───────────────────────────────────────────
    if not skip_db:
        try:
            logger.info("═══ Stage 5/5: Database Load ═══")
            t0 = time.perf_counter()
            init_database(database_url)
            load_result = load_to_database(
                transformed_df, database_url=database_url
            )
            results["records_loaded"] = load_result.get("inserted", 0)
            logger.info(
                "Database load completed in %.2f s — inserted: %s, skipped: %s",
                time.perf_counter() - t0,
                f"{load_result['inserted']:,}",
                f"{load_result['skipped']:,}",
            )
        except DatabaseLoadError:
            logger.exception("Pipeline aborted during database load")
            raise
        except Exception as exc:
            logger.exception("Unexpected error during database load")
            raise DatabaseLoadError(
                f"Database load stage failed: {exc}"
            ) from exc
    else:
        logger.info("═══ Stage 5/5: Database Load (skipped) ═══")

    # ── Summary ──────────────────────────────────────────────────────────
    results["duration_seconds"] = round(
        time.perf_counter() - pipeline_start, 2
    )
    logger.info(
        "Pipeline finished in %.2f s — ingested: %s, valid: %s, loaded: %s",
        results["duration_seconds"],
        f"{results['records_ingested']:,}",
        f"{results['records_valid']:,}",
        f"{results['records_loaded']:,}",
    )

    return results
