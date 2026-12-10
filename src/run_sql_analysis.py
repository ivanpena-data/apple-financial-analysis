"""
CLI wrapper for the Apple Financial Analysis in-memory SQLite verification suite.

Executes `apple_analytics.sql_runner.run_sql_suite()` out-of-the-box without
requiring an editable package install.

Usage:
    python src/run_sql_analysis.py
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from apple_analytics.sql_runner import run_sql_suite  # noqa: E402


def main() -> None:
    run_sql_suite(verbose=True)


if __name__ == "__main__":
    main()
