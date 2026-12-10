"""Automated QA & Financial Integrity Test Suite for `apple_analytics`."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import pytest

from apple_analytics import config
from apple_analytics.etl import run_etl_pipeline
from apple_analytics.metrics import (
    compute_all_metrics,
    compute_fiscal_decade_summary,
    export_key_metrics,
    load_processed_data,
)
from apple_analytics.sql_runner import run_sql_suite


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestETLPipeline:
    """Verify ETL determinism, schemas, reconciliation, and anti-fan-out guardrails."""

    def test_etl_determinism_and_schemas(self, tmp_path: Path) -> None:
        run1_dir = tmp_path / "run1"
        run2_dir = tmp_path / "run2"

        tables1 = run_etl_pipeline(processed_dir=run1_dir, save=True, verbose=False)
        tables2 = run_etl_pipeline(processed_dir=run2_dir, save=True, verbose=False)

        assert tables1["daily"].shape == (11370, 50)
        assert tables1["quarterly"].shape == (182, 41)
        assert tables1["annual"].shape == (46, 44)

        for fname in (
            "aapl_daily_clean.csv",
            "aapl_quarterly_clean.csv",
            "aapl_annual_clean.csv",
        ):
            assert _sha256(run1_dir / fname) == _sha256(run2_dir / fname), (
                f"Non-deterministic CSV output detected for {fname}"
            )

        assert tables1["daily"].equals(tables2["daily"])
        assert tables1["quarterly"].equals(tables2["quarterly"])
        assert tables1["annual"].equals(tables2["annual"])

    def test_segment_reconciliation_zero_diff(self) -> None:
        _, _, annual = load_processed_data()
        rev = annual[annual["has_revenue_data"] == 1]

        assert len(rev) == 8
        assert rev["fiscal_year"].tolist() == list(range(2018, 2026))
        assert rev["revenue_reconciliation_diff_musd"].abs().max() == 0.0

        share_cols = [
            "share_iphone_pct",
            "share_services_pct",
            "share_mac_pct",
            "share_wearables_pct",
            "share_ipad_pct",
        ]
        share_sums = rev[share_cols].sum(axis=1)
        assert (share_sums - 100.0).abs().max() < 1e-3

    def test_fanout_and_volatility_guardrails(self) -> None:
        daily, quarterly, annual = load_processed_data()

        # Daily table must NOT carry broadcast annual revenue columns
        daily_rev_cols = [c for c in daily.columns if "revenue" in c.lower()]
        assert daily_rev_cols == [], f"Unexpected revenue columns in daily table: {daily_rev_cols}"

        # Quarterly table explicitly labels annual broadcast grain and demonstrates exact 4.0x fan-out
        q_rev = quarterly[quarterly["has_fy_revenue"] == 1]
        assert len(q_rev) == 32
        assert (q_rev["revenue_grain"] == "ANNUAL_10K_FY_BROADCAST").all()

        fy25_q_sum = float(q_rev.loc[q_rev["fiscal_year"] == 2025, "fy_revenue_total_musd"].sum())
        fy25_true = float(annual.loc[annual["fiscal_year"] == 2025, "revenue_total_musd"].iloc[0])
        assert fy25_true == pytest.approx(416161.0, abs=0.01)
        assert fy25_q_sum / fy25_true == pytest.approx(4.0, abs=1e-9)

        # True annualized return volatility vs raw USD price standard deviation
        assert "return_vol_20d_ann_pct" in daily.columns
        assert "price_std_20d_usd" in daily.columns
        vol_1985 = float(daily.loc[daily["year"] == 1985, "return_vol_20d_ann_pct"].mean())
        vol_2025 = float(daily.loc[daily["year"] == 2025, "return_vol_20d_ann_pct"].mean())
        assert vol_1985 > vol_2025  # Maturation: 1985 (~43.1%) > 2025 (~28.7%)


class TestSQLAnalyticsSuite:
    """Verify ephemeral SQLite DDL & 15/15 analytical query execution."""

    def test_all_sql_queries_pass(self) -> None:
        summary = run_sql_suite(output_json=None, verbose=False)
        meta = summary["metadata"]

        assert meta["ddl_statements_executed"] == 3
        assert meta["queries_executed"] == 15
        assert meta["all_assertions_passed"] is True
        assert meta["loaded_table_row_counts"] == {
            "aapl_daily": 11370,
            "aapl_quarterly": 182,
            "aapl_annual": 46,
        }


class TestMetricsEngine:
    """Verify reusable financial/statistical metrics and JSON export parity."""

    def test_key_metrics_assertions(self, tmp_path: Path) -> None:
        out_json = tmp_path / "key_metrics_test.json"
        m = export_key_metrics(output_path=out_json)

        assert out_json.exists()
        reloaded = json.loads(out_json.read_text(encoding="utf-8"))
        assert reloaded == m

        # Audit metrics
        audit = m["dataset_audit"]
        assert audit["daily_rows"] == 11370
        assert audit["quarterly_rows_complete"] == 180
        assert audit["annual_rows_complete"] == 44
        assert audit["fanout_fy2025_true_busd"] == 416.16
        assert audit["fanout_fy2025_quarterly_sum_busd"] == 1664.64
        assert audit["fanout_fy2025_raw_daily_sum_busd"] == 104040.25
        assert audit["max_segment_reconciliation_diff_musd"] == 0.0

        # Wealth creation & trajectory
        traj = m["market_trajectory"]
        assert traj["years_elapsed"] == 45.11
        assert traj["cagr_ipo_to_end_pct"] == 18.96
        assert traj["ath_close_usd"] == 286.19
        assert traj["max_historical_drawdown_pct"] == -81.8

        # Segment mix & Services transformation
        segs = m["revenue_segments"]
        assert segs["fy2018_total_musd"] == 265595.0
        assert segs["fy2025_total_musd"] == 416161.0
        assert segs["total_7yr_cagr_pct"] == 6.63
        services_row = next(r for r in segs["segment_breakdown"] if r["Segment"] == "Services")
        assert services_row["7-Yr CAGR (%)"] == 15.53
        assert services_row["Share of Total Growth (%)"] == 46.1

        # Seasonality hypothesis tests (honest non-significance)
        seas = m["seasonality"]
        assert seas["complete_quarters_count"] == 180
        assert seas["kruskal_wallis_return"]["p_value"] == 0.5818
        assert seas["kruskal_wallis_return"]["significant_alpha_05"] is False
        assert seas["anova_return"]["p_value"] == 0.4809
        assert seas["anova_return"]["significant_alpha_05"] is False

        # Fundamental vs market correlation
        corr_map = {r["Relationship"]: r for r in m["fundamental_vs_market"]["correlations"]}
        assert corr_map["Services Revenue ($M) vs. FY-End Close ($)"]["Pearson r"] == 0.9749
        assert corr_map["Total Revenue ($M) vs. FY-End Close ($)"]["Pearson r"] == 0.8719

        # Risk & technical regimes
        risk = m["risk_and_regimes"]
        assert risk["sma200_valid_days"] == 11171
        assert risk["rsi_14"]["mean"] == 53.33
        assert len(risk["crisis_drawdowns"]) == 9

    def test_fiscal_decade_summary(self) -> None:
        _, _, annual = load_processed_data()
        decades = compute_fiscal_decade_summary(annual)
        assert len(decades) == 5
        assert sum(d["Complete FYs"] for d in decades) == 44
        assert [d["Decade"] for d in decades] == ["1980s", "1990s", "2000s", "2010s", "2020s"]


class TestZeroExcelFootprint:
    """Verify complete removal of Excel / openpyxl artifacts from code, SQL, and dependencies."""

    def test_no_excel_dir_or_openpyxl_references(self) -> None:
        assert not (config.ROOT_DIR / "excel").exists()
        assert not (config.ROOT_DIR / "src" / "build_excel_dashboard.py").exists()

        req_text = (config.ROOT_DIR / "requirements.txt").read_text(encoding="utf-8").lower()
        assert "openpyxl" not in req_text

        pattern = re.compile(r"openpyxl|dashboard_apple|\.xlsx", re.IGNORECASE)
        for folder in (config.ROOT_DIR / "src", config.ROOT_DIR / "sql"):
            for path in folder.rglob("*"):
                if path.is_file() and path.suffix in {".py", ".sql"}:
                    content = path.read_text(encoding="utf-8")
                    assert not pattern.search(content), f"Found legacy Excel reference in {path}"
