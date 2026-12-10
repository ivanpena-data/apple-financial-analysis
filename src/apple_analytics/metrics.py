"""
Apple Inc. Financial Analysis (1980-2026) — Reusable Financial & Statistical Analytics Engine.

Reads the grain-normalized CSV tables in `data/processed/` (and optionally the
raw source CSV for the 1:N fan-out proof) and computes all verified KPIs,
audit proofs, CAGRs, seasonality hypothesis tests, correlations, crisis
drawdowns, and technical trend regimes.

Guarantees 100% numerical parity with `outputs/key_metrics.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from apple_analytics.config import (
    CRISIS_WINDOWS,
    DATA_PROCESSED_DIR,
    KEY_METRICS_PATH,
    RAW_CSV_PATH,
    SEGMENT_SPECS,
    TRADING_DAYS_PER_YEAR,
)


def load_processed_data(
    processed_dir: Path = DATA_PROCESSED_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load `daily`, `quarterly`, and `annual` cleaned CSV tables with parsed timestamps."""
    processed_dir = Path(processed_dir)
    daily = pd.read_csv(processed_dir / "aapl_daily_clean.csv", parse_dates=["date"])
    quarterly = pd.read_csv(
        processed_dir / "aapl_quarterly_clean.csv",
        parse_dates=["qtr_start_date", "qtr_end_date"],
    )
    annual = pd.read_csv(
        processed_dir / "aapl_annual_clean.csv",
        parse_dates=["fy_start_date", "fy_end_date"],
    )
    return daily, quarterly, annual


def compute_dataset_audit(
    daily: pd.DataFrame,
    quarterly: pd.DataFrame,
    annual: pd.DataFrame,
    raw: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Compute data-quality inventory, 1:N fan-out proof, and USD-volatility bug audit."""
    rev_fys = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year")
    fy25_true_b = float(annual.loc[annual["fiscal_year"] == 2025, "revenue_total_musd"].iloc[0] / 1e3)

    if raw is not None:
        fy25_raw = raw[raw["fiscal_year"] == 2025]
        fy25_daily_sum_b = float(fy25_raw["revenue_total"].sum() / 1e9)
        fy25_qtr_sum_b = float(
            fy25_raw.drop_duplicates(["fiscal_year", "fiscal_quarter"])["revenue_total"].sum() / 1e9
        )
    else:
        fy25_days = int(annual.loc[annual["fiscal_year"] == 2025, "trading_days"].iloc[0])
        fy25_daily_sum_b = fy25_true_b * fy25_days
        fy25_qtr_sum_b = float(
            quarterly.loc[quarterly["fiscal_year"] == 2025, "fy_revenue_total_musd"].sum() / 1e3
        )

    max_recon_diff = float(rev_fys["revenue_reconciliation_diff_musd"].abs().max())

    vol_audit_rows: list[dict[str, Any]] = []
    for yr in [1985, 2000, 2015, 2025]:
        sub = daily[daily["year"] == yr]
        vol_audit_rows.append(
            {
                "Calendar Year": yr,
                "Avg Adj Close ($)": round(float(sub["close"].mean()), 4),
                "Raw volatility_20d (USD Std)": round(float(sub["price_std_20d_usd"].mean()), 4),
                "True 20d Ann. Return Vol (%)": round(
                    float(sub["return_vol_20d_ann_pct"].mean()), 2
                ),
            }
        )

    zero_vol_days = int(daily["is_zero_volume"].sum())
    zero_vol_date = str(
        daily.loc[daily["is_zero_volume"] == 1, "date"].dt.strftime("%Y-%m-%d").iloc[0]
    )
    dividend_events = int((daily["dividends"] > 0).sum())
    split_events = daily[daily["stock_splits"] > 0]
    cum_split_mult = float(np.prod(split_events["stock_splits"]))

    return {
        "daily_rows": int(len(daily)),
        "date_start": str(daily["date"].min().date()),
        "date_end": str(daily["date"].max().date()),
        "quarterly_rows_total": int(len(quarterly)),
        "quarterly_rows_complete": int((quarterly["is_complete_quarter"] == 1).sum()),
        "annual_rows_total": int(len(annual)),
        "annual_rows_complete": int((annual["is_complete_fy"] == 1).sum()),
        "revenue_fiscal_years_count": int(len(rev_fys)),
        "revenue_fiscal_years_range": (
            f"FY{int(rev_fys['fiscal_year'].min())}-FY{int(rev_fys['fiscal_year'].max())}"
        ),
        "fanout_fy2025_raw_daily_sum_busd": round(fy25_daily_sum_b, 2),
        "fanout_fy2025_quarterly_sum_busd": round(fy25_qtr_sum_b, 2),
        "fanout_fy2025_true_busd": round(fy25_true_b, 2),
        "max_segment_reconciliation_diff_musd": round(max_recon_diff, 4),
        "zero_volume_days": zero_vol_days,
        "zero_volume_date": zero_vol_date,
        "dividend_dates_count": dividend_events,
        "stock_splits_count": int(len(split_events)),
        "cumulative_split_multiplier": round(cum_split_mult, 1),
        "volatility_bug_demo": vol_audit_rows,
    }


def compute_fiscal_decade_summary(annual: pd.DataFrame) -> list[dict[str, Any]]:
    """Compute complete-FY decade risk-return profile (44 complete FYs, FY1982-FY2025)."""
    complete = annual[annual["is_complete_fy"] == 1].copy()
    complete["decade"] = (complete["fiscal_year"] // 10) * 10

    records: list[dict[str, Any]] = []
    for dec, grp in complete.groupby("decade", sort=True):
        records.append(
            {
                "Decade": f"{int(dec)}s",
                "Complete FYs": int(len(grp)),
                "First FY": int(grp["fiscal_year"].min()),
                "Last FY": int(grp["fiscal_year"].max()),
                "Avg Annual Return (%)": round(float(grp["annual_return_pct"].mean()), 2),
                "Positive FY Win Rate (%)": round(
                    float((grp["annual_return_pct"] > 0).mean() * 100.0), 2
                ),
                "Avg Ann. Volatility (%)": round(float(grp["annual_volatility_pct"].mean()), 2),
                "Avg Max Drawdown (%)": round(float(grp["max_drawdown_pct"].mean()), 2),
                "Worst Intra-FY DD (%)": round(float(grp["max_drawdown_pct"].min()), 2),
                "Avg Sharpe Proxy": round(float(grp["sharpe_proxy"].mean()), 3),
                "Best FY Return (%)": round(float(grp["annual_return_pct"].max()), 2),
                "Worst FY Return (%)": round(float(grp["annual_return_pct"].min()), 2),
                "Total Dividends ($)": round(float(grp["dividends_total_usd"].sum()), 4),
            }
        )
    return records


def compute_market_trajectory(daily: pd.DataFrame, annual: pd.DataFrame) -> dict[str, Any]:
    """Compute 45.1-year compounding, ATH, splits, complete-FY stats, and calendar-decade metrics."""
    ipo_date = daily["date"].iloc[0]
    end_date = daily["date"].iloc[-1]
    ipo_close = float(daily["close"].iloc[0])
    end_close = float(daily["close"].iloc[-1])

    years_elapsed = float((end_date - ipo_date).days / 365.25)
    wealth_multiple_end = end_close / ipo_close
    cum_return_end_pct = (wealth_multiple_end - 1.0) * 100.0
    cagr_ipo_end_pct = (wealth_multiple_end ** (1.0 / years_elapsed) - 1.0) * 100.0

    ath_idx = daily["close"].idxmax()
    ath_date = daily.loc[ath_idx, "date"]
    ath_close = float(daily.loc[ath_idx, "close"])
    intraday_ath = float(daily["high"].max())
    intraday_ath_date = daily.loc[daily["high"].idxmax(), "date"]
    ath_years = float((ath_date - ipo_date).days / 365.25)
    ath_multiple = ath_close / ipo_close
    cagr_ipo_ath_pct = (ath_multiple ** (1.0 / ath_years) - 1.0) * 100.0

    min_idx = daily["close"].idxmin()
    min_close = float(daily.loc[min_idx, "close"])
    min_close_date = daily.loc[min_idx, "date"]

    max_dd_idx = daily["drawdown_pct"].idxmin()
    max_dd_pct = float(daily.loc[max_dd_idx, "drawdown_pct"])
    max_dd_date = daily.loc[max_dd_idx, "date"]

    work_daily = daily.copy()
    work_daily["decade"] = (work_daily["year"] // 10) * 10
    decade_records: list[dict[str, Any]] = []
    for dec, grp in work_daily.groupby("decade", sort=True):
        yrs = float((grp["date"].iloc[-1] - grp["date"].iloc[0]).days / 365.25)
        cagr = ((grp["close"].iloc[-1] / grp["close"].iloc[0]) ** (1.0 / yrs) - 1.0) * 100.0
        tot_ret = (grp["close"].iloc[-1] / grp["close"].iloc[0] - 1.0) * 100.0
        ann_vol = float(
            grp["daily_return"].dropna().std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0
        )
        ann_mean = float(grp["daily_return"].dropna().mean() * TRADING_DAYS_PER_YEAR * 100.0)
        sharpe = ann_mean / ann_vol
        intra_dd = float(((grp["close"] / grp["close"].cummax()) - 1.0).min() * 100.0)
        decade_records.append(
            {
                "Decade": f"{int(dec)}s",
                "Trading Days": int(len(grp)),
                "Start Close ($)": round(float(grp["close"].iloc[0]), 4),
                "End Close ($)": round(float(grp["close"].iloc[-1]), 2),
                "Decade Return (%)": round(tot_ret, 1),
                "CAGR (%)": round(cagr, 2),
                "Ann. Volatility (%)": round(ann_vol, 2),
                "Sharpe Proxy": round(sharpe, 2),
                "Max Intra-Decade DD (%)": round(intra_dd, 2),
            }
        )

    complete_fy = annual[annual["is_complete_fy"] == 1].copy()
    avg_complete_fy_ret = float(complete_fy["annual_return_pct"].mean())
    med_complete_fy_ret = float(complete_fy["annual_return_pct"].median())
    best_fy = complete_fy.loc[complete_fy["annual_return_pct"].idxmax()]
    worst_fy = complete_fy.loc[complete_fy["annual_return_pct"].idxmin()]

    split_events = daily[daily["stock_splits"] > 0][["date", "stock_splits"]]

    return {
        "ipo_date": str(ipo_date.date()),
        "end_date": str(end_date.date()),
        "years_elapsed": round(years_elapsed, 2),
        "ipo_close_usd": round(ipo_close, 6),
        "end_close_usd": round(end_close, 2),
        "min_close_usd": round(min_close, 6),
        "min_close_date": str(min_close_date.date()),
        "ath_close_usd": round(ath_close, 2),
        "ath_close_date": str(ath_date.date()),
        "ath_intraday_high_usd": round(intraday_ath, 2),
        "ath_intraday_high_date": str(intraday_ath_date.date()),
        "wealth_multiple_end": round(wealth_multiple_end, 1),
        "cum_return_end_pct": round(cum_return_end_pct, 1),
        "cagr_ipo_to_end_pct": round(cagr_ipo_end_pct, 2),
        "ath_multiple": round(ath_multiple, 1),
        "cagr_ipo_to_ath_pct": round(cagr_ipo_ath_pct, 2),
        "max_historical_drawdown_pct": round(max_dd_pct, 2),
        "max_historical_drawdown_date": str(max_dd_date.date()),
        "complete_fy_count": int(len(complete_fy)),
        "complete_fy_avg_return_pct": round(avg_complete_fy_ret, 2),
        "complete_fy_median_return_pct": round(med_complete_fy_ret, 2),
        "best_complete_fy": {
            "fiscal_year": int(best_fy["fiscal_year"]),
            "return_pct": round(float(best_fy["annual_return_pct"]), 2),
        },
        "worst_complete_fy": {
            "fiscal_year": int(worst_fy["fiscal_year"]),
            "return_pct": round(float(worst_fy["annual_return_pct"]), 2),
        },
        "splits": [
            {"date": str(r["date"].date()), "ratio": f"{int(r['stock_splits'])}:1"}
            for _, r in split_events.iterrows()
        ],
        "decades": decade_records,
    }


def compute_revenue_segments(annual: pd.DataFrame) -> dict[str, Any]:
    """Compute FY2018-FY2025 segment scale, 7-year CAGRs, share shifts, and dollar growth contributions."""
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)
    r18, r25 = rev.iloc[0], rev.iloc[-1]
    total_dollar_growth = float(r25["revenue_total_musd"] - r18["revenue_total_musd"])

    seg_rows: list[dict[str, Any]] = []
    for name, rcol, scol in SEGMENT_SPECS:
        v18 = float(r18[rcol])
        v25 = float(r25[rcol])
        add_m = v25 - v18
        pct_chg = (v25 / v18 - 1.0) * 100.0
        cagr = ((v25 / v18) ** (1.0 / 7.0) - 1.0) * 100.0
        contrib = (add_m / total_dollar_growth) * 100.0
        s18 = float(r18[scol])
        s25 = float(r25[scol])
        seg_rows.append(
            {
                "Segment": name,
                "FY2018 ($M)": round(v18, 2),
                "FY2025 ($M)": round(v25, 2),
                "7-Yr Growth ($M)": round(add_m, 2),
                "7-Yr Growth (%)": round(pct_chg, 2),
                "7-Yr CAGR (%)": round(cagr, 2),
                "Share of Total Growth (%)": round(contrib, 2),
                "FY2018 Share (%)": round(s18, 2),
                "FY2025 Share (%)": round(s25, 2),
                "Share Shift (pp)": round(s25 - s18, 2),
            }
        )

    tot_v18 = float(r18["revenue_total_musd"])
    tot_v25 = float(r25["revenue_total_musd"])
    tot_cagr = ((tot_v25 / tot_v18) ** (1.0 / 7.0) - 1.0) * 100.0
    tot_pct_chg = (tot_v25 / tot_v18 - 1.0) * 100.0

    return {
        "fy2018_total_musd": round(tot_v18, 2),
        "fy2025_total_musd": round(tot_v25, 2),
        "total_dollar_growth_musd": round(total_dollar_growth, 2),
        "total_pct_growth": round(tot_pct_chg, 2),
        "total_7yr_cagr_pct": round(tot_cagr, 2),
        "services_to_iphone_fy2018": round(float(r18["services_to_iphone_ratio"]), 4),
        "services_to_iphone_fy2025": round(float(r25["services_to_iphone_ratio"]), 4),
        "non_iphone_share_fy2018_pct": round(float(r18["non_iphone_share_pct"]), 2),
        "non_iphone_share_fy2025_pct": round(float(r25["non_iphone_share_pct"]), 2),
        "annual_totals": [
            {
                "fiscal_year": int(r["fiscal_year"]),
                "revenue_total_musd": round(float(r["revenue_total_musd"]), 2),
                "yoy_pct": (
                    None
                    if pd.isna(r["revenue_total_yoy_pct"])
                    else round(float(r["revenue_total_yoy_pct"]), 2)
                ),
                "share_iphone_pct": round(float(r["share_iphone_pct"]), 2),
                "share_services_pct": round(float(r["share_services_pct"]), 2),
                "services_to_iphone_ratio": round(float(r["services_to_iphone_ratio"]), 4),
            }
            for _, r in rev.iterrows()
        ],
        "segment_breakdown": seg_rows,
    }


def compute_seasonality_analysis(quarterly: pd.DataFrame) -> dict[str, Any]:
    """Evaluate 180-quarter fiscal seasonality (Q1-Q4) with Kruskal-Wallis & One-Way ANOVA."""
    qc = quarterly[quarterly["is_complete_quarter"] == 1].copy()
    q_order = ["Q1", "Q2", "Q3", "Q4"]
    q_calendar_map = {
        "Q1": "Q1 (Oct–Dec)",
        "Q2": "Q2 (Jan–Mar)",
        "Q3": "Q3 (Apr–Jun)",
        "Q4": "Q4 (Jul–Sep)",
    }

    season_rows: list[dict[str, Any]] = []
    for q in q_order:
        g = qc[qc["fiscal_quarter"] == q]
        season_rows.append(
            {
                "Fiscal Quarter": q,
                "Calendar Months": q_calendar_map[q],
                "Complete Quarters (n)": int(len(g)),
                "Mean Return (%)": round(float(g["qtr_return_pct"].mean()), 2),
                "Median Return (%)": round(float(g["qtr_return_pct"].median()), 2),
                "Return Std Dev (%)": round(float(g["qtr_return_pct"].std()), 2),
                "Win Rate (%)": round(float((g["qtr_return_pct"] > 0).mean() * 100.0), 2),
                "Mean Ann. Volatility (%)": round(float(g["ann_volatility_pct"].mean()), 2),
                "Mean Max Drawdown (%)": round(float(g["max_drawdown_pct"].mean()), 2),
                "Avg Daily Volume (M)": round(float(g["avg_daily_volume"].mean() / 1e6), 1),
            }
        )

    groups = [
        qc.loc[qc["fiscal_quarter"] == q, "qtr_return_pct"].dropna().to_numpy() for q in q_order
    ]
    kw_stat, kw_p = stats.kruskal(*groups)
    anova_f, anova_p = stats.f_oneway(*groups)

    vol_groups = [
        qc.loc[qc["fiscal_quarter"] == q, "ann_volatility_pct"].dropna().to_numpy()
        for q in q_order
    ]
    kw_vol_stat, kw_vol_p = stats.kruskal(*vol_groups)

    return {
        "complete_quarters_count": int(len(qc)),
        "period_start": str(qc["fiscal_period"].iloc[0]),
        "period_end": str(qc["fiscal_period"].iloc[-1]),
        "by_quarter": season_rows,
        "kruskal_wallis_return": {
            "H": round(float(kw_stat), 4),
            "p_value": round(float(kw_p), 4),
            "significant_alpha_05": bool(kw_p < 0.05),
        },
        "anova_return": {
            "F": round(float(anova_f), 4),
            "p_value": round(float(anova_p), 4),
            "significant_alpha_05": bool(anova_p < 0.05),
        },
        "kruskal_wallis_volatility": {
            "H": round(float(kw_vol_stat), 4),
            "p_value": round(float(kw_vol_p), 4),
        },
    }


def compute_fundamental_vs_market(annual: pd.DataFrame) -> dict[str, Any]:
    """Compute Pearson/Spearman fundamental-vs-market correlations and multiple-expansion spreads."""
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)

    corr_pairs = [
        ("Total Revenue ($M) vs. FY-End Close ($)", "revenue_total_musd", "close_end"),
        ("Total Revenue ($M) vs. FY-Avg Close ($)", "revenue_total_musd", "close_avg"),
        ("Services Revenue ($M) vs. FY-End Close ($)", "revenue_services_musd", "close_end"),
        ("iPhone Revenue ($M) vs. FY-End Close ($)", "revenue_iphone_musd", "close_end"),
        (
            "Total Revenue YoY (%) vs. Annual Stock Return (%)",
            "revenue_total_yoy_pct",
            "annual_return_pct",
        ),
    ]

    corr_rows: list[dict[str, Any]] = []
    for label, xcol, ycol in corr_pairs:
        sub = rev[[xcol, ycol]].dropna()
        pr, pp = stats.pearsonr(sub[xcol], sub[ycol])
        sr, sp = stats.spearmanr(sub[xcol], sub[ycol])
        corr_rows.append(
            {
                "Relationship": label,
                "n (FYs)": int(len(sub)),
                "Pearson r": round(float(pr), 4),
                "Pearson p-value": round(float(pp), 6),
                "Spearman rho": round(float(sr), 4),
                "Spearman p-value": round(float(sp), 6),
            }
        )

    return {
        "correlations": corr_rows,
        "annual_decomposition": [
            {
                "fiscal_year": int(r["fiscal_year"]),
                "close_end_usd": round(float(r["close_end"]), 2),
                "annual_return_pct": round(float(r["annual_return_pct"]), 2),
                "revenue_total_yoy_pct": (
                    None
                    if pd.isna(r["revenue_total_yoy_pct"])
                    else round(float(r["revenue_total_yoy_pct"]), 2)
                ),
                "return_minus_rev_growth_pp": (
                    None
                    if pd.isna(r["return_minus_rev_growth_pp"])
                    else round(float(r["return_minus_rev_growth_pp"]), 2)
                ),
            }
            for _, r in rev.iterrows()
        ],
    }


def compute_risk_and_regimes(daily: pd.DataFrame) -> dict[str, Any]:
    """Compute historical crisis drawdowns, SMA-200 forward trend regimes, and RSI-14 distribution."""
    crisis_rows: list[dict[str, Any]] = []
    for name, start_s, end_s in CRISIS_WINDOWS:
        sub = daily[(daily["date"] >= start_s) & (daily["date"] <= end_s)]
        dd_s = (sub["close"] / sub["close"].cummax() - 1.0) * 100.0
        trough_idx = dd_s.idxmin()
        peak_idx = sub.loc[:trough_idx, "close"].idxmax()
        crisis_rows.append(
            {
                "Crisis / Drawdown Event": name,
                "Peak Date": str(sub.loc[peak_idx, "date"].date()),
                "Trough Date": str(sub.loc[trough_idx, "date"].date()),
                "Peak Close ($)": round(float(sub.loc[peak_idx, "close"]), 2),
                "Trough Close ($)": round(float(sub.loc[trough_idx, "close"]), 2),
                "Max Drawdown (%)": round(float(dd_s.loc[trough_idx]), 2),
            }
        )

    valid_sma = daily.dropna(subset=["above_sma_200", "daily_return"]).copy()
    valid_sma["fwd_1d"] = valid_sma["daily_return"].shift(-1)
    valid_sma["fwd_20d"] = valid_sma["close"].shift(-20) / valid_sma["close"] - 1.0
    valid_sma["fwd_60d"] = valid_sma["close"].shift(-60) / valid_sma["close"] - 1.0

    regime_rows: list[dict[str, Any]] = []
    for flag, label in [(1, "Above SMA-200 (Uptrend)"), (0, "Below SMA-200 (Downtrend)")]:
        g = valid_sma[valid_sma["above_sma_200"] == flag]
        f1 = g["fwd_1d"].dropna()
        f20 = g["fwd_20d"].dropna()
        f60 = g["fwd_60d"].dropna()
        ann_ret = float(f1.mean() * TRADING_DAYS_PER_YEAR * 100.0)
        ann_vol = float(f1.std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0)
        sharpe = ann_ret / ann_vol
        regime_rows.append(
            {
                "Trend Regime": label,
                "Trading Days": int(len(g)),
                "Share of Time (%)": round(len(g) / len(valid_sma) * 100.0, 2),
                "Fwd 1-Day Ann. Return (%)": round(ann_ret, 2),
                "Fwd 1-Day Ann. Vol (%)": round(ann_vol, 2),
                "Fwd Sharpe Proxy": round(sharpe, 2),
                "Fwd 20-Day Mean (%)": round(float(f20.mean() * 100.0), 2),
                "Fwd 20-Day Win Rate (%)": round(float((f20 > 0).mean() * 100.0), 2),
                "Fwd 60-Day Mean (%)": round(float(f60.mean() * 100.0), 2),
            }
        )

    rsi_valid = daily["rsi_14"].dropna()
    rsi_summary = {
        "valid_days": int(len(rsi_valid)),
        "mean": round(float(rsi_valid.mean()), 2),
        "median": round(float(rsi_valid.median()), 2),
        "std": round(float(rsi_valid.std()), 2),
        "pct_oversold_lt_30": round(float((rsi_valid < 30).mean() * 100.0), 2),
        "pct_neutral_30_70": round(
            float(((rsi_valid >= 30) & (rsi_valid <= 70)).mean() * 100.0), 2
        ),
        "pct_overbought_gt_70": round(float((rsi_valid > 70).mean() * 100.0), 2),
    }

    return {
        "crisis_drawdowns": crisis_rows,
        "sma200_valid_days": int(len(valid_sma)),
        "sma200_regimes": regime_rows,
        "rsi_14": rsi_summary,
    }


def compute_all_metrics(
    processed_dir: Path = DATA_PROCESSED_DIR,
    raw_path: Path | None = RAW_CSV_PATH,
) -> dict[str, Any]:
    """Compute the complete structured KPI dictionary across all analytical pillars."""
    daily, quarterly, annual = load_processed_data(processed_dir)
    raw = (
        pd.read_csv(raw_path, parse_dates=["date"])
        if raw_path is not None and Path(raw_path).exists()
        else None
    )

    return {
        "dataset_audit": compute_dataset_audit(daily, quarterly, annual, raw=raw),
        "market_trajectory": compute_market_trajectory(daily, annual),
        "revenue_segments": compute_revenue_segments(annual),
        "seasonality": compute_seasonality_analysis(quarterly),
        "fundamental_vs_market": compute_fundamental_vs_market(annual),
        "risk_and_regimes": compute_risk_and_regimes(daily),
    }


def export_key_metrics(
    output_path: Path = KEY_METRICS_PATH,
    processed_dir: Path = DATA_PROCESSED_DIR,
    raw_path: Path | None = RAW_CSV_PATH,
) -> dict[str, Any]:
    """Compute all verified KPIs and write machine-readable JSON to `outputs/key_metrics.json`."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_dict = compute_all_metrics(processed_dir=processed_dir, raw_path=raw_path)
    output_path.write_text(json.dumps(metrics_dict, indent=2), encoding="utf-8")
    return metrics_dict
