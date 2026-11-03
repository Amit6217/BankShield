#!/usr/bin/env python
"""
BankShield ETL Pipeline Runner.

Entry-point script that orchestrates the full ingest → validate →
transform → load pipeline via the command line.

Usage examples::

    python scripts/run_pipeline.py
    python scripts/run_pipeline.py --input data/raw/paysim.csv
    python scripts/run_pipeline.py --no-db
    python scripts/run_pipeline.py --database-url sqlite:///custom.db
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the project root is on ``sys.path`` so that ``backend.*`` and
# ``data_engineering.*`` imports resolve correctly regardless of the
# working directory.
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Run the BankShield ETL pipeline.",
    )
    parser.add_argument(
        "--input",
        type=str,
        default=str(PROJECT_ROOT / "data" / "raw" / "paysim.csv"),
        help="Path to the raw PaySim CSV file (default: data/raw/paysim.csv).",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=None,
        help="SQLAlchemy database URL override (default: from app settings).",
    )
    parser.add_argument(
        "--no-db",
        action="store_true",
        default=False,
        help="Skip the database loading stage.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Run the pipeline and print a summary."""
    args = _parse_args(argv)

    from data_engineering.pipeline import run_pipeline

    print("=" * 60)
    print("  BankShield ETL Pipeline")
    print("=" * 60)
    print(f"  Input file  : {args.input}")
    print(f"  Database URL: {args.database_url or '(default from settings)'}")
    print(f"  Load to DB  : {'No' if args.no_db else 'Yes'}")
    print("=" * 60)
    print()

    try:
        results = run_pipeline(
            input_path=args.input,
            database_url=args.database_url,
            save_processed=True,
            skip_db=args.no_db,
        )
    except Exception as exc:
        print(f"\n[ERROR] Pipeline failed: {exc}", file=sys.stderr)
        sys.exit(1)

    # ── Summary ──────────────────────────────────────────────────────────
    print()
    print("=" * 60)
    print("  Pipeline Summary")
    print("=" * 60)
    print(f"  Records ingested : {results['records_ingested']:,}")
    print(f"  Records valid    : {results['records_valid']:,}")
    print(f"  Records loaded   : {results['records_loaded']:,}")
    print(f"  Duration         : {results['duration_seconds']:.2f} s")

    vr = results.get("validation_report", {})
    if vr.get("invalid_records"):
        print(f"  Invalid records  : {vr['invalid_records']:,}")
    if vr.get("duplicate_records"):
        print(f"  Duplicate records: {vr['duplicate_records']:,}")
    if vr.get("validation_failures"):
        print(f"  Validation issues: {len(vr['validation_failures'])}")

    print("=" * 60)
    print("[SUCCESS] Pipeline completed successfully.")


if __name__ == "__main__":
    main()
