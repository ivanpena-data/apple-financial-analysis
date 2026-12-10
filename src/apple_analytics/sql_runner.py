"""
Apple Inc. Financial Analysis (1980-2026) — Modular SQLite Analytics Suite Runner.

Loads the three grain-safe processed CSVs (`data/processed/*.csv`) into an
ephemeral in-memory SQLite database using the explicit DDL schemas in
`sql/01_schema_and_quality_checks.sql`, executes all 15 analytical & audit
queries across `sql/*.sql`, validates 100% PASS data-quality assertions,
and exports verified outputs to `outputs/sql_verification_summary.json`.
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

from apple_analytics.config import (
    DATA_PROCESSED_DIR,
    SQL_DIR,
    SQL_FILES,
    SQL_SUMMARY_PATH,
)

TAG_PATTERN = re.compile(r"--\s*\[(DDL|QUERY):\s*([a-zA-Z0-9_]+)\]")


def parse_sql_blocks(sql_path: Path) -> list[dict[str, str]]:
    """Split a SQL script into ordered tagged statements while verifying no statement is missed."""
    text = Path(sql_path).read_text(encoding="utf-8")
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

        sql_lines = [
            line
            for line in raw_chunk.splitlines()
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
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        raise ValueError(f"Invalid float value encountered in SQL result: {val}")
    return val


def load_csvs_into_sqlite(
    conn: sqlite3.Connection,
    processed_dir: Path = DATA_PROCESSED_DIR,
) -> dict[str, int]:
    """Load processed CSVs into schema-enforced SQLite tables."""
    processed_dir = Path(processed_dir)
    csv_table_map = [
        ("aapl_daily", processed_dir / "aapl_daily_clean.csv"),
        ("aapl_quarterly", processed_dir / "aapl_quarterly_clean.csv"),
        ("aapl_annual", processed_dir / "aapl_annual_clean.csv"),
    ]

    loaded_counts: dict[str, int] = {}
    for table_name, csv_path in csv_table_map:
        if not csv_path.exists():
            raise FileNotFoundError(f"Processed CSV missing: {csv_path}")
        df = pd.read_csv(csv_path)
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


def validate_sql_results(query_results: dict[str, dict[str, Any]]) -> None:
    """Enforce strict analytical and data-quality assertions on SQL outputs."""
    q2_rows = query_results["01_schema_and_quality_checks.sql"][
        "q2_primary_key_and_ohlc_quality_audit"
    ]["rows"]
    for row in q2_rows:
        assert row["violation_count"] == 0, f"Quality check failed: {row}"
        assert row["status"] == "PASS", f"Quality check not PASS: {row}"

    q4_rows = query_results["01_schema_and_quality_checks.sql"][
        "q4_segment_revenue_reconciliation_audit"
    ]["rows"]
    assert len(q4_rows) == 8, f"Expected 8 revenue FYs, got {len(q4_rows)}"
    for row in q4_rows:
        assert row["reconciliation_status"] == "PASS", f"Reconciliation failed: {row}"
        assert abs(row["revenue_reconciliation_diff_musd"]) < 0.01, f"Non-zero diff: {row}"

    q5_rows = query_results["01_schema_and_quality_checks.sql"][
        "q5_annual_fanout_trap_audit"
    ]["rows"]
    assert len(q5_rows) == 8
    for row in q5_rows:
        assert row["quarterly_rows_count"] == 4
        assert row["fanout_inflation_factor"] == 4.0

    seas_rows = query_results["03_seasonality_and_risk.sql"]["q1_fiscal_quarter_seasonality"][
        "rows"
    ]
    assert len(seas_rows) == 4
    assert sum(r["complete_quarters"] for r in seas_rows) == 180

    dec_rows = query_results["03_seasonality_and_risk.sql"]["q2_decade_risk_return_profile"][
        "rows"
    ]
    assert len(dec_rows) == 5
    assert sum(r["complete_fys"] for r in dec_rows) == 44

    top_rows = query_results["03_seasonality_and_risk.sql"][
        "q3_top10_best_and_worst_fiscal_years"
    ]["rows"]
    assert len(top_rows) == 20

    sma_rows = query_results["04_fundamental_vs_market.sql"][
        "q3_sma200_technical_trend_regimes"
    ]["rows"]
    assert len(sma_rows) == 2
    assert sum(r["trading_days"] for r in sma_rows) == 11171


def run_sql_suite(
    sql_dir: Path = SQL_DIR,
    processed_dir: Path = DATA_PROCESSED_DIR,
    output_json: Path | None = SQL_SUMMARY_PATH,
    verbose: bool = True,
) -> dict[str, Any]:
    """Execute all DDL & SELECT queries in an ephemeral SQLite DB and optionally export summary JSON."""
    sql_dir = Path(sql_dir)
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    try:
        all_blocks: list[dict[str, str]] = []
        for fname in SQL_FILES:
            fpath = sql_dir / fname
            if not fpath.exists():
                raise FileNotFoundError(f"Missing SQL file: {fpath}")
            all_blocks.extend(parse_sql_blocks(fpath))

        ddl_blocks = [b for b in all_blocks if b["kind"] == "DDL"]
        query_blocks = [b for b in all_blocks if b["kind"] == "QUERY"]

        for blk in ddl_blocks:
            conn.execute(blk["sql"])
        conn.commit()
        if verbose:
            print(f"Executed {len(ddl_blocks)} DDL schema statements successfully.")

        loaded_counts = load_csvs_into_sqlite(conn, processed_dir=processed_dir)
        if verbose:
            for tbl, cnt in loaded_counts.items():
                print(f"Loaded {tbl:16s}: {cnt:,} rows")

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
            if verbose:
                print(
                    f"  [PASS] {blk['file']} :: {blk['name']} ({len(rows)} rows x {len(col_names)} cols)"
                )

        validate_sql_results(results_by_file)
        if verbose:
            print(f"\nAll {total_queries} SQL queries and integrity assertions PASSED.")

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

        if output_json is not None:
            output_json = Path(output_json)
            output_json.parent.mkdir(parents=True, exist_ok=True)
            output_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
            if verbose:
                print(
                    f"Saved verification summary -> {output_json} ({output_json.stat().st_size / 1024:.1f} KB)"
                )

        return summary
    finally:
        conn.close()
