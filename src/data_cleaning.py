"""
CLI wrapper for the deterministic Apple Financial Analysis ETL pipeline.

Executes `apple_analytics.etl.run_etl_pipeline()` out-of-the-box without
requiring an editable package install.

Usage:
    python src/data_cleaning.py
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from apple_analytics.etl import run_etl_pipeline  # noqa: E402


def main() -> None:
    run_etl_pipeline(save=True, verbose=True)


if __name__ == "__main__":
    main()
