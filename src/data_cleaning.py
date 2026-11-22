"""
Apple Inc. Financial Analysis (1980-2026) — Deterministic Data Cleaning Pipeline.

Reads the raw Kaggle dataset (`data/raw/aapl_master_enriched.csv`) and builds
three normalized, grain-safe analytical tables in `data/processed/`:

1. `aapl_daily_clean.csv` (11,370 rows):
   Clean daily market OHLCV, corporate actions, true annualized return volatility,
   running drawdown, and technical indicators. Repeated annual revenue columns
   are intentionally excluded from the daily fact table to prevent 252x fan-out
   summation errors.

2. `aapl_quarterly_clean.csv` (182 rows, FY1981-Q1 to FY2026-Q2):
   Deduplicated one-row-per-fiscal-quarter market performance, risk, volume,
   and QoQ/YoY price growth table. Fiscal-year 10-K revenue columns (available
   for FY2018-FY2025) are explicitly prefixed with `fy_` and flagged with
   `revenue_grain` to document that the source CSV broadcasts annual 10-K
   totals across all four quarters of each fiscal year (preventing 4x double-
   counting).

3. `aapl_annual_clean.csv` (46 rows, FY1981 to FY2026):
   Fiscal-year rollups combining full-history annual stock return, annualized
   volatility, max drawdown, and dividends with verified official 10-K product
   segment revenues (FY2018-FY2025, USD Millions), exact revenue shares, YoY
   growth rates, and segment-sum reconciliation checks.

Usage:
    python src/data_cleaning.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV_PATH = PROJECT_ROOT / "data" / "raw" / "aapl_master_enriched.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

TRADING_DAYS_PER_YEAR = 252
USD_TO_MILLIONS = 1_000_000.0

RAW_REVENUE_MAP = {
    "revenue_total": "revenue_total_musd",
    "revenue_iphone": "revenue_iphone_musd",
    "revenue_services": "revenue_services_musd",
    "revenue_mac": "revenue_mac_musd",
    "revenue_wearables_other": "revenue_wearables_musd",
    "revenue_ipad": "revenue_ipad_musd",
}

RAW_SHARE_MAP = {
    "share_iphone": "share_iphone_pct",
    "share_services": "share_services_pct",
    "share_mac": "share_mac_pct",
    "share_wearables_other": "share_wearables_pct",
    "share_ipad": "share_ipad_pct",
}


def compute_max_drawdown_pct(close_series: pd.Series) -> float:
    """Return the worst peak-to-trough percentage drawdown (<= 0.0) in a series."""
    running_peak = close_series.cummax()
    drawdowns = (close_series / running_peak - 1.0) * 100.0
    return float(drawdowns.min())


def compute_split_product(split_series: pd.Series) -> float:
    """Return the cumulative split multiplier for a period (1.0 if no splits)."""
    nonzero = split_series[split_series > 0]
    if nonzero.empty:
        return 1.0
    return float(np.prod(nonzero.to_numpy(dtype=float)))


def load_and_validate_raw(path: Path) -> pd.DataFrame:
    """Load the raw dataset and assert foundational structural invariants."""
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset not found at: {path}")

    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="raise")
    df = df.sort_values("date").reset_index(drop=True)

    # Structural assertions
    assert df["date"].isna().sum() == 0, "Null dates found in raw dataset."
    assert df["date"].duplicated().sum() == 0, "Duplicate dates found in raw dataset."
    assert df["date"].is_monotonic_increasing, "Dates are not strictly increasing."

    # OHLC sanity assertions
    assert (df["high"] < df["low"]).sum() == 0, "OHLC violation: high < low."
    assert (df["close"] > df["high"] + 1e-6).sum() == 0, "OHLC violation: close > high."
    assert (df["close"] < df["low"] - 1e-6).sum() == 0, "OHLC violation: close < low."
    assert (df[["open", "high", "low", "close"]] <= 0).sum().sum() == 0, "Non-positive prices found."

    # Verify fiscal year alignment (Apple FY starts in October: month >= 10 -> year + 1)
    expected_fy = np.where(df["date"].dt.month >= 10, df["date"].dt.year + 1, df["date"].dt.year)
    assert (df["fiscal_year"].to_numpy() == expected_fy).all(), "Fiscal year mapping mismatch."

    # Verify revenue grain: strictly constant within each fiscal year where non-null
    rev_non_null = df.dropna(subset=["revenue_total"])
    uniq_per_fy = rev_non_null.groupby("fiscal_year")["revenue_total"].nunique()
    assert (uniq_per_fy == 1).all(), "Expected single unique annual revenue per fiscal year."

    return df


def build_daily_clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Build normalized daily market & technical indicator fact table."""
    df = pd.DataFrame(index=raw.index)

    # Time & fiscal keys
    df["date"] = raw["date"].dt.strftime("%Y-%m-%d")
    df["year"] = raw["year"].astype(int)
    df["month"] = raw["month"].astype(int)
    df["day"] = raw["day"].astype(int)
    df["dayofweek"] = raw["dayofweek"].astype(int)
    df["calendar_quarter"] = raw["quarter"].astype(int)
    df["fiscal_year"] = raw["fiscal_year"].astype(int)
    df["fiscal_quarter"] = raw["fiscal_quarter"].astype(str)
    df["fiscal_quarter_num"] = raw["fiscal_quarter"].str.replace("Q", "", regex=False).astype(int)
    df["fiscal_period"] = "FY" + df["fiscal_year"].astype(str) + "-" + df["fiscal_quarter"]

    # Split- and dividend-adjusted OHLCV & corporate actions
    df["open"] = raw["open"].round(6)
    df["high"] = raw["high"].round(6)
    df["low"] = raw["low"].round(6)
    df["close"] = raw["close"].round(6)
    df["volume"] = raw["volume"].astype("int64")
    df["dividends"] = raw["dividends"].round(6)
    df["stock_splits"] = raw["stock_splits"].round(4)
    df["is_zero_volume"] = (raw["volume"] == 0).astype(int)

    # Daily returns, intraday behavior & drawdown
    daily_ret = raw["close"].pct_change()
    log_ret = np.log(raw["close"] / raw["close"].shift(1))
    running_ath = raw["close"].cummax()

    df["daily_return"] = daily_ret.round(8)
    df["log_return"] = log_ret.round(8)
    df["intraday_range"] = (raw["high"] - raw["low"]).round(6)
    df["intraday_range_pct"] = ((raw["high"] - raw["low"]) / raw["close"]).round(6)
    df["intraday_change"] = (raw["close"] - raw["open"]).round(6)
    df["cum_return_since_ipo"] = (raw["close"] / raw["close"].iloc[0] - 1.0).round(6)
    df["running_ath"] = running_ath.round(6)
    df["drawdown_pct"] = ((raw["close"] / running_ath - 1.0) * 100.0).round(4)

    # Multi-horizon returns & TRUE annualized return volatility
    df["return_5d"] = raw["return_5d"].round(6)
    df["return_20d"] = raw["return_20d"].round(6)
    df["return_60d"] = raw["return_60d"].round(6)
    df["return_252d"] = raw["return_252d"].round(6)
    df["return_vol_20d_ann_pct"] = (daily_ret.rolling(20).std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0).round(4)
    df["return_vol_60d_ann_pct"] = (daily_ret.rolling(60).std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0).round(4)
    df["price_std_20d_usd"] = raw["volatility_20d"].round(6)

    # Technical indicators
    for col in [
        "sma_20", "sma_50", "sma_200",
        "ema_20", "ema_50", "ema_200",
        "rsi_14", "macd", "macd_signal", "macd_histogram",
        "bb_upper", "bb_middle", "bb_lower", "bb_width",
        "volume_sma_20", "volume_ratio",
    ]:
        df[col] = raw[col].round(6)

    above_200 = pd.Series(pd.NA, index=raw.index, dtype="Int64")
    valid_200 = raw["sma_200"].notna()
    above_200.loc[valid_200] = (raw.loc[valid_200, "close"] > raw.loc[valid_200, "sma_200"]).astype("Int64")
    df["above_sma_200"] = above_200

    return df


def build_annual_clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Build fiscal-year rollup table combining market metrics & official 10-K revenues."""
    work = raw.copy()
    work["daily_return"] = work["close"].pct_change()

    records: list[dict] = []
    for fy, grp in work.groupby("fiscal_year", sort=True):
        grp = grp.sort_values("date")
        n_days = len(grp)
        q_count = int(grp["fiscal_quarter"].nunique())
        # Complete Apple fiscal year spans ~250-253 trading days across 4 quarters
        is_complete = int(q_count == 4 and n_days >= 245)

        has_rev = int(grp["revenue_total"].notna().all())
        rec: dict = {
            "fiscal_year": int(fy),
            "fy_start_date": grp["date"].iloc[0].strftime("%Y-%m-%d"),
            "fy_end_date": grp["date"].iloc[-1].strftime("%Y-%m-%d"),
            "trading_days": n_days,
            "quarters_covered": q_count,
            "is_complete_fy": is_complete,
            "open_start": round(float(grp["open"].iloc[0]), 6),
            "close_first": round(float(grp["close"].iloc[0]), 6),
            "close_end": round(float(grp["close"].iloc[-1]), 6),
            "close_avg": round(float(grp["close"].mean()), 6),
            "close_min": round(float(grp["close"].min()), 6),
            "close_max": round(float(grp["close"].max()), 6),
            "annual_volatility_pct": round(float(grp["daily_return"].dropna().std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0), 4),
            "max_drawdown_pct": round(compute_max_drawdown_pct(grp["close"]), 4),
            "avg_daily_volume": int(round(float(grp["volume"].mean()))),
            "total_volume": int(grp["volume"].sum()),
            "avg_rsi_14": round(float(grp["rsi_14"].mean()), 4),
            "dividends_total_usd": round(float(grp["dividends"].sum()), 6),
            "split_factor_product": round(compute_split_product(grp["stock_splits"]), 4),
            "has_revenue_data": has_rev,
        }

        if has_rev:
            for raw_col, clean_col in RAW_REVENUE_MAP.items():
                rec[clean_col] = round(float(grp[raw_col].iloc[0]) / USD_TO_MILLIONS, 2)
            seg_sum = (
                rec["revenue_iphone_musd"]
                + rec["revenue_services_musd"]
                + rec["revenue_mac_musd"]
                + rec["revenue_wearables_musd"]
                + rec["revenue_ipad_musd"]
            )
            rec["revenue_segments_sum_musd"] = round(seg_sum, 2)
            rec["revenue_reconciliation_diff_musd"] = round(seg_sum - rec["revenue_total_musd"], 4)

            for raw_col, clean_col in RAW_SHARE_MAP.items():
                rec[clean_col] = round(float(grp[raw_col].iloc[0]) * 100.0, 4)

            rec["non_iphone_revenue_musd"] = round(rec["revenue_total_musd"] - rec["revenue_iphone_musd"], 2)
            rec["non_iphone_share_pct"] = round(100.0 - rec["share_iphone_pct"], 4)
            rec["services_to_iphone_ratio"] = round(rec["revenue_services_musd"] / rec["revenue_iphone_musd"], 4)
        else:
            for clean_col in list(RAW_REVENUE_MAP.values()) + [
                "revenue_segments_sum_musd",
                "revenue_reconciliation_diff_musd",
            ] + list(RAW_SHARE_MAP.values()) + [
                "non_iphone_revenue_musd",
                "non_iphone_share_pct",
                "services_to_iphone_ratio",
            ]:
                rec[clean_col] = np.nan

        records.append(rec)

    annual = pd.DataFrame(records).sort_values("fiscal_year").reset_index(drop=True)

    # True close-to-close annual return (chain-linked across fiscal years; first FY uses IPO close_first)
    prev_close = annual["close_end"].shift(1)
    annual_ret = np.where(
        prev_close.notna(),
        (annual["close_end"] / prev_close - 1.0) * 100.0,
        (annual["close_end"] / annual["close_first"] - 1.0) * 100.0,
    )
    annual["annual_return_pct"] = pd.Series(annual_ret).round(4)
    annual["sharpe_proxy"] = (annual["annual_return_pct"] / annual["annual_volatility_pct"]).round(4)

    # YoY revenue growth rates (%) — only populated where consecutive FYs have revenue data (FY2019-FY2025)
    for seg_col, yoy_col in [
        ("revenue_total_musd", "revenue_total_yoy_pct"),
        ("revenue_iphone_musd", "revenue_iphone_yoy_pct"),
        ("revenue_services_musd", "revenue_services_yoy_pct"),
        ("revenue_mac_musd", "revenue_mac_yoy_pct"),
        ("revenue_wearables_musd", "revenue_wearables_yoy_pct"),
        ("revenue_ipad_musd", "revenue_ipad_yoy_pct"),
    ]:
        annual[yoy_col] = (annual[seg_col].pct_change(fill_method=None) * 100.0).round(4)

    annual["return_minus_rev_growth_pp"] = (
        annual["annual_return_pct"] - annual["revenue_total_yoy_pct"]
    ).round(4)

    # Reorder columns cleanly and drop helper close_first
    col_order = [
        "fiscal_year", "fy_start_date", "fy_end_date", "trading_days", "quarters_covered", "is_complete_fy",
        "open_start", "close_end", "close_avg", "close_min", "close_max",
        "annual_return_pct", "annual_volatility_pct", "max_drawdown_pct", "sharpe_proxy",
        "avg_daily_volume", "total_volume", "avg_rsi_14", "dividends_total_usd", "split_factor_product",
        "has_revenue_data",
        "revenue_total_musd", "revenue_iphone_musd", "revenue_services_musd",
        "revenue_mac_musd", "revenue_wearables_musd", "revenue_ipad_musd",
        "revenue_segments_sum_musd", "revenue_reconciliation_diff_musd",
        "share_iphone_pct", "share_services_pct", "share_mac_pct", "share_wearables_pct", "share_ipad_pct",
        "revenue_total_yoy_pct", "revenue_iphone_yoy_pct", "revenue_services_yoy_pct",
        "revenue_mac_yoy_pct", "revenue_wearables_yoy_pct", "revenue_ipad_yoy_pct",
        "non_iphone_revenue_musd", "non_iphone_share_pct", "services_to_iphone_ratio",
        "return_minus_rev_growth_pp",
    ]
    return annual[col_order]


def build_quarterly_clean(raw: pd.DataFrame, annual: pd.DataFrame) -> pd.DataFrame:
    """Build deduplicated one-row-per-fiscal-quarter market table with transparent FY revenue context."""
    work = raw.copy()
    work["daily_return"] = work["close"].pct_change()
    work["fiscal_quarter_num"] = work["fiscal_quarter"].str.replace("Q", "", regex=False).astype(int)

    # Lookup annual FY YoY revenue growth for FY context attachment
    fy_yoy_lookup = annual.set_index("fiscal_year")["revenue_total_yoy_pct"].to_dict()

    records: list[dict] = []
    for (fy, fq_num), grp in work.groupby(["fiscal_year", "fiscal_quarter_num"], sort=True):
        grp = grp.sort_values("date")
        fq_str = f"Q{fq_num}"
        n_days = len(grp)
        # Complete fiscal quarter has ~59-65 trading days
        is_complete = int(n_days >= 55)
        has_fy_rev = int(grp["revenue_total"].notna().all())

        rec: dict = {
            "fiscal_year": int(fy),
            "fiscal_quarter": fq_str,
            "fiscal_quarter_num": int(fq_num),
            "fiscal_period": f"FY{int(fy)}-{fq_str}",
            "qtr_start_date": grp["date"].iloc[0].strftime("%Y-%m-%d"),
            "qtr_end_date": grp["date"].iloc[-1].strftime("%Y-%m-%d"),
            "trading_days": n_days,
            "is_complete_quarter": is_complete,
            "open_start": round(float(grp["open"].iloc[0]), 6),
            "close_first": round(float(grp["close"].iloc[0]), 6),
            "close_end": round(float(grp["close"].iloc[-1]), 6),
            "close_avg": round(float(grp["close"].mean()), 6),
            "close_min": round(float(grp["close"].min()), 6),
            "close_max": round(float(grp["close"].max()), 6),
            "ann_volatility_pct": round(
                float(grp["daily_return"].dropna().std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0), 4
            ),
            "max_drawdown_pct": round(compute_max_drawdown_pct(grp["close"]), 4),
            "avg_daily_volume": int(round(float(grp["volume"].mean()))),
            "total_volume": int(grp["volume"].sum()),
            "avg_rsi_14": round(float(grp["rsi_14"].mean()), 4) if grp["rsi_14"].notna().any() else np.nan,
            "avg_intraday_range": round(float(grp["price_range"].mean()), 6),
            "dividends_paid_usd": round(float(grp["dividends"].sum()), 6),
            "split_factor_product": round(compute_split_product(grp["stock_splits"]), 4),
            "has_fy_revenue": has_fy_rev,
            "revenue_grain": "ANNUAL_10K_FY_BROADCAST" if has_fy_rev else "NOT_AVAILABLE",
        }

        if has_fy_rev:
            rec["fy_revenue_total_musd"] = round(float(grp["revenue_total"].iloc[0]) / USD_TO_MILLIONS, 2)
            rec["fy_revenue_iphone_musd"] = round(float(grp["revenue_iphone"].iloc[0]) / USD_TO_MILLIONS, 2)
            rec["fy_revenue_services_musd"] = round(float(grp["revenue_services"].iloc[0]) / USD_TO_MILLIONS, 2)
            rec["fy_revenue_mac_musd"] = round(float(grp["revenue_mac"].iloc[0]) / USD_TO_MILLIONS, 2)
            rec["fy_revenue_wearables_musd"] = round(float(grp["revenue_wearables_other"].iloc[0]) / USD_TO_MILLIONS, 2)
            rec["fy_revenue_ipad_musd"] = round(float(grp["revenue_ipad"].iloc[0]) / USD_TO_MILLIONS, 2)
            rec["fy_share_iphone_pct"] = round(float(grp["share_iphone"].iloc[0]) * 100.0, 4)
            rec["fy_share_services_pct"] = round(float(grp["share_services"].iloc[0]) * 100.0, 4)
            rec["fy_share_mac_pct"] = round(float(grp["share_mac"].iloc[0]) * 100.0, 4)
            rec["fy_share_wearables_pct"] = round(float(grp["share_wearables_other"].iloc[0]) * 100.0, 4)
            rec["fy_share_ipad_pct"] = round(float(grp["share_ipad"].iloc[0]) * 100.0, 4)
            rec["fy_revenue_total_yoy_pct"] = fy_yoy_lookup.get(int(fy), np.nan)
        else:
            for col in [
                "fy_revenue_total_musd", "fy_revenue_iphone_musd", "fy_revenue_services_musd",
                "fy_revenue_mac_musd", "fy_revenue_wearables_musd", "fy_revenue_ipad_musd",
                "fy_share_iphone_pct", "fy_share_services_pct", "fy_share_mac_pct",
                "fy_share_wearables_pct", "fy_share_ipad_pct", "fy_revenue_total_yoy_pct",
            ]:
                rec[col] = np.nan

        records.append(rec)

    qtr = pd.DataFrame(records).sort_values(["fiscal_year", "fiscal_quarter_num"]).reset_index(drop=True)

    # True close-to-close quarterly return (chain-linked across quarters)
    prev_q_close = qtr["close_end"].shift(1)
    qtr_ret = np.where(
        prev_q_close.notna(),
        (qtr["close_end"] / prev_q_close - 1.0) * 100.0,
        (qtr["close_end"] / qtr["close_first"] - 1.0) * 100.0,
    )
    qtr["qtr_return_pct"] = pd.Series(qtr_ret).round(4)

    # QoQ & YoY market price & volume growth rates
    qtr["close_end_qoq_pct"] = (qtr["close_end"].pct_change(1) * 100.0).round(4)
    qtr["close_end_yoy_pct"] = (qtr["close_end"].pct_change(4) * 100.0).round(4)
    qtr["close_avg_qoq_pct"] = (qtr["close_avg"].pct_change(1) * 100.0).round(4)
    qtr["close_avg_yoy_pct"] = (qtr["close_avg"].pct_change(4) * 100.0).round(4)
    qtr["avg_volume_yoy_pct"] = (qtr["avg_daily_volume"].pct_change(4) * 100.0).round(4)

    col_order = [
        "fiscal_year", "fiscal_quarter", "fiscal_quarter_num", "fiscal_period",
        "qtr_start_date", "qtr_end_date", "trading_days", "is_complete_quarter",
        "open_start", "close_end", "close_avg", "close_min", "close_max",
        "qtr_return_pct", "close_end_qoq_pct", "close_end_yoy_pct",
        "close_avg_qoq_pct", "close_avg_yoy_pct",
        "ann_volatility_pct", "max_drawdown_pct",
        "avg_daily_volume", "total_volume", "avg_volume_yoy_pct",
        "avg_rsi_14", "avg_intraday_range", "dividends_paid_usd", "split_factor_product",
        "has_fy_revenue", "revenue_grain",
        "fy_revenue_total_musd", "fy_revenue_iphone_musd", "fy_revenue_services_musd",
        "fy_revenue_mac_musd", "fy_revenue_wearables_musd", "fy_revenue_ipad_musd",
        "fy_share_iphone_pct", "fy_share_services_pct", "fy_share_mac_pct",
        "fy_share_wearables_pct", "fy_share_ipad_pct", "fy_revenue_total_yoy_pct",
    ]
    return qtr[col_order]


def run_reconciliation_checks(
    raw: pd.DataFrame,
    daily: pd.DataFrame,
    quarterly: pd.DataFrame,
    annual: pd.DataFrame,
) -> None:
    """Verify zero data loss, zero inf corruption, exact totals, and return chain-linking."""
    # 1. Row counts & trading-day conservation
    assert len(daily) == len(raw), "Daily table lost/added rows."
    assert quarterly["trading_days"].sum() == len(raw), "Quarterly trading days do not sum to raw row count."
    assert annual["trading_days"].sum() == len(raw), "Annual trading days do not sum to raw row count."

    # 2. Uniqueness of primary keys
    assert daily["date"].is_unique, "Daily primary key (date) has duplicates."
    assert quarterly["fiscal_period"].is_unique, "Quarterly primary key (fiscal_period) has duplicates."
    assert annual["fiscal_year"].is_unique, "Annual primary key (fiscal_year) has duplicates."

    # 3. Zero +/-inf values across all processed tables
    for name, frame in [("daily", daily), ("quarterly", quarterly), ("annual", annual)]:
        num = frame.select_dtypes(include=[np.number])
        assert not np.isinf(num.to_numpy(dtype=float, na_value=0.0)).any(), f"Infinite values found in {name}."

    # 4. Exact revenue reconciliation (segments sum == total revenue, shares sum == 100%)
    rev_rows = annual[annual["has_revenue_data"] == 1]
    assert len(rev_rows) == 8, f"Expected 8 fiscal years with revenue data (FY2018-FY2025), got {len(rev_rows)}."
    max_rev_diff = rev_rows["revenue_reconciliation_diff_musd"].abs().max()
    assert max_rev_diff == 0.0, f"Segment revenue reconciliation failed: max diff = {max_rev_diff}"

    share_cols = [
        "share_iphone_pct", "share_services_pct", "share_mac_pct",
        "share_wearables_pct", "share_ipad_pct",
    ]
    max_share_diff = (rev_rows[share_cols].sum(axis=1) - 100.0).abs().max()
    assert max_share_diff < 1e-3, f"Revenue share reconciliation failed: max diff = {max_share_diff}"

    # 5. Chain-linked return conservation: compounded quarterly & annual returns == total IPO-to-end return
    expected_mult = raw["close"].iloc[-1] / raw["close"].iloc[0]
    qtr_mult = float(np.prod(1.0 + quarterly["qtr_return_pct"].to_numpy() / 100.0))
    ann_mult = float(np.prod(1.0 + annual["annual_return_pct"].to_numpy() / 100.0))
    assert abs(qtr_mult - expected_mult) / expected_mult < 1e-4, (
        f"Quarterly return chain mismatch: {qtr_mult:.4f} vs {expected_mult:.4f}"
    )
    assert abs(ann_mult - expected_mult) / expected_mult < 1e-4, (
        f"Annual return chain mismatch: {ann_mult:.4f} vs {expected_mult:.4f}"
    )

    # 6. Total volume & dividend conservation
    assert daily["volume"].sum() == raw["volume"].sum()
    assert quarterly["total_volume"].sum() == raw["volume"].sum()
    assert annual["total_volume"].sum() == raw["volume"].sum()
    assert abs(quarterly["dividends_paid_usd"].sum() - raw["dividends"].sum()) < 1e-4
    assert abs(annual["dividends_total_usd"].sum() - raw["dividends"].sum()) < 1e-4


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading raw dataset: {RAW_CSV_PATH}")
    raw = load_and_validate_raw(RAW_CSV_PATH)
    print(f"Raw validated: {len(raw):,} rows x {raw.shape[1]} cols ({raw['date'].min().date()} to {raw['date'].max().date()})")

    daily = build_daily_clean(raw)
    annual = build_annual_clean(raw)
    quarterly = build_quarterly_clean(raw, annual)

    run_reconciliation_checks(raw, daily, quarterly, annual)
    print("All reconciliation & financial integrity assertions PASSED.")

    outputs = [
        (PROCESSED_DIR / "aapl_daily_clean.csv", daily),
        (PROCESSED_DIR / "aapl_quarterly_clean.csv", quarterly),
        (PROCESSED_DIR / "aapl_annual_clean.csv", annual),
    ]
    for out_path, frame in outputs:
        frame.to_csv(out_path, index=False)
        size_kb = out_path.stat().st_size / 1024.0
        print(f"Saved {out_path.name:26s} | {len(frame):6,} rows x {frame.shape[1]:2d} cols | {size_kb:8.1f} KB")


if __name__ == "__main__":
    main()
