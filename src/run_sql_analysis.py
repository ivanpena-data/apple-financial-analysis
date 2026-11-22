"""
Apple Inc. Financial Analysis (1980-2026) — SQL Analytics Suite Runner & Verifier.

Loads the three grain-safe processed CSVs (`data/processed/*.csv`) into an
in-memory SQLite database using the explicit DDL schemas defined in
`sql/01_schema_and_quality_checks.sql`, executes EVERY query across all `.sql`
files in `sql/`, validates non-empty results and 100% PASS data-quality checks,
and exports verified outputs to `outputs/sql_verification_summary.json`.

No binary `.db` file is persisted in the repository.

Usage:
    python src/run_sql_analysis.py
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SQL_DIR = PROJECT_ROOT / "sql"
OUTPUT_JSON = PROJECT_ROOT / "outputs" / "sql_verification_summary.json"

SQL_FILES = [
    "01_schema_and_quality_checks.sql",
    "02_executive_kpis_and_segments.sql",
    "03_seasonality_and_risk.sql",
    "04_fundamental_vs_market.sql",
]

CSV_TABLE_MAP = [
    ("aapl_daily", PROCESSED_DIR / "aapl_daily_clean.csv"),
    ("aapl_quarterly", PROCESSED_DIR / "aapl_quarterly_clean.csv"),
    ("aapl_annual", PROCESSED_DIR / "aapl_annual_clean.csv"),
]

TAG_PATTERN = re.compile(r"--\s*\[(DDL|QUERY):\s*([a-zA-Z0-9_]+)\]")


def parse_sql_blocks(sql_path: Path) -> list[dict[str, str]]:
    """Split a SQL script into ordered tagged statements while verifying no statement is missed."""
    text = sql_path.read_text(encoding="utf-8")
    matches = list(TAG_PATTERN.finditer(text))
    if not matches:
        raise ValueError(f"No [DDL: ...] or [QUERY: ...] tags found in {sql_path.name}")

    blocks: list[dict[str, str]] = []
    for idx, match in enumerate(matches):
        kind = match.group(1)
        name = match.group(2)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        raw_chunk = text[start:end].strip()

        # Strip leading comment-only lines for clean execution while preserving SQL body
        sql_lines = [
            line for line in raw_chunk.splitlines()
            if line.strip() and not line.strip().startswith("--")
        ]
        stmt = "\n".join(sql_lines).strip()
        if not stmt:
            raise ValueError(f"Empty SQL block for {kind}:{name} in {sql_path.name}")
        if stmt.count(";") != 1 or not stmt.endswith(";"):
            raise ValueError(
                f"Expected exactly one semicolon-terminated SQL statement for {kind}:{name} in {sql_path.name}"
            )
        blocks.append({"file": sql_path.name, "kind": kind, "name": name, "sql": stmt})

    return blocks


def sanitize_value(val: Any) -> Any:
    """Ensure JSON-safe Python primitives with zero NaN/Inf values."""
    if val is None:
        return None
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            raise ValueError(f"Invalid float value encountered in SQL result: {val}")
        return val
    return val


def load_csvs_into_sqlite(conn: sqlite3.Connection) -> dict[str, int]:
    """Load processed CSVs into schema-enforced SQLite tables."""
    loaded_counts: dict[str, int] = {}
    for table_name, csv_path in CSV_TABLE_MAP:
        if not csv_path.exists():
            raise FileNotFoundError(f"Processed CSV missing: {csv_path}")
        df = pd.read_csv(csv_path)
        # Verify schema column alignment before appending
        cursor = conn.execute(f"PRAGMA table_info({table_name})")
        schema_cols = [row[1] for row in cursor.fetchall()]
        if list(df.columns) != schema_cols:
            raise ValueError(
                f"Schema mismatch for {table_name}: CSV has {len(df.columns)} cols, DDL has {len(schema_cols)} cols."
            )
        df.to_sql(table_name, conn, if_exists="append", index=False)
        row_count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        assert row_count == len(df), f"Row count mismatch on load for {table_name}"
        loaded_counts[table_name] = int(row_count)
    return loaded_counts


def run_assertions(query_results: dict[str, dict[str, Any]]) -> None:
    """Enforce strict analytical and data-quality assertions on SQL outputs."""
    # 1. Data quality audit checks must be 100% PASS with 0 violations
    q2_rows = query_results["01_schema_and_quality_checks.sql"]["q2_primary_key_and_ohlc_quality_audit"]["rows"]
    for row in q2_rows:
        assert row["violation_count"] == 0, f"Quality check failed: {row}"
        assert row["status"] == "PASS", f"Quality check not PASS: {row}"

    # 2. Segment-to-total revenue reconciliation must be 100% PASS across all 8 FYs
    q4_rows = query_results["01_schema_and_quality_checks.sql"]["q4_segment_revenue_reconciliation_audit"]["rows"]
    assert len(q4_rows) == 8, f"Expected 8 revenue FYs, got {len(q4_rows)}"
    for row in q4_rows:
        assert row["reconciliation_status"] == "PASS", f"Reconciliation failed: {row}"
        assert abs(row["revenue_reconciliation_diff_musd"]) < 0.01, f"Non-zero diff: {row}"

    # 3. Fan-out audit confirms exact 4.0x inflation factor when naively summing broadcast quarterly rows
    q5_rows = query_results["01_schema_and_quality_checks.sql"]["q5_annual_fanout_trap_audit"]["rows"]
    assert len(q5_rows) == 8
    for row in q5_rows:
        assert row["quarterly_rows_count"] == 4
        assert row["fanout_inflation_factor"] == 4.0

    # 4. Seasonality covers 4 quarters totaling 180 complete quarters
    seas_rows = query_results["03_seasonality_and_risk.sql"]["q1_fiscal_quarter_seasonality"]["rows"]
    assert len(seas_rows) == 4
    assert sum(r["complete_quarters"] for r in seas_rows) == 180

    # 5. Decades cover 5 decades totaling 44 complete FYs (FY1982-FY2025)
    dec_rows = query_results["03_seasonality_and_risk.sql"]["q2_decade_risk_return_profile"]["rows"]
    assert len(dec_rows) == 5
    assert sum(r["complete_fys"] for r in dec_rows) == 44

    # 6. Top-10 best + Top-10 worst = 20 rows
    top_rows = query_results["03_seasonality_and_risk.sql"]["q3_top10_best_and_worst_fiscal_years"]["rows"]
    assert len(top_rows) == 20

    # 7. SMA-200 regimes cover both Bull (1) and Bear (0)
    sma_rows = query_results["04_fundamental_vs_market.sql"]["q3_sma200_technical_trend_regimes"]["rows"]
    assert len(sma_rows) == 2
    assert sum(r["trading_days"] for r in sma_rows) == 11171


def main() -> None:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    all_blocks: list[dict[str, str]] = []
    for fname in SQL_FILES:
        fpath = SQL_DIR / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Missing SQL file: {fpath}")
        all_blocks.extend(parse_sql_blocks(fpath))

    ddl_blocks = [b for b in all_blocks if b["kind"] == "DDL"]
    query_blocks = [b for b in all_blocks if b["kind"] == "QUERY"]

    # Step 1: Execute explicit DDL schemas
    for blk in ddl_blocks:
        conn.execute(blk["sql"])
    conn.commit()
    print(f"Executed {len(ddl_blocks)} DDL schema statements successfully.")

    # Step 2: Load processed CSVs into schema-enforced in-memory tables
    loaded_counts = load_csvs_into_sqlite(conn)
    for tbl, cnt in loaded_counts.items():
        print(f"Loaded {tbl:16s}: {cnt:,} rows")

    # Step 3: Execute every analytical & audit SELECT query across all 4 SQL files
    results_by_file: dict[str, dict[str, Any]] = {fname: {} for fname in SQL_FILES}
    total_queries = 0

    for blk in query_blocks:
        cur = conn.execute(blk["sql"])
        col_names = [desc[0] for desc in cur.description]
        raw_rows = cur.fetchall()
        if not raw_rows:
            raise AssertionError(f"Query returned 0 rows: {blk['file']} :: {blk['name']}")

        rows = [
            {col: sanitize_value(row[idx]) for idx, col in enumerate(col_names)}
            for row in raw_rows
        ]
        results_by_file[blk["file"]][blk["name"]] = {
            "row_count": len(rows),
            "columns": col_names,
            "rows": rows,
        }
        total_queries += 1
        print(f"  [PASS] {blk['file']} :: {blk['name']} ({len(rows)} rows x {len(col_names)} cols)")

    # Step 4: Run financial & integrity assertions
    run_assertions(results_by_file)
    print(f"\nAll {total_queries} SQL queries and integrity assertions PASSED.")

    # Step 5: Export verification summary JSON
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "metadata": {
            "project": "Apple Inc. (AAPL) Financial Analysis (1980-2026)",
            "sqlite_version": sqlite3.sqlite_version,
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "database_mode": "in_memory_ephemeral",
            "ddl_statements_executed": len(ddl_blocks),
            "queries_executed": total_queries,
            "all_assertions_passed": True,
            "loaded_table_row_counts": loaded_counts,
        },
        "files": results_by_file,
    }
    OUTPUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved verification summary -> {OUTPUT_JSON} ({OUTPUT_JSON.stat().st_size / 1024:.1f} KB)")

    conn.close()


if __name__ == "__main__":
    main()
