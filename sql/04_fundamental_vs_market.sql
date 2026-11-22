-- =============================================================================
-- Apple Inc. (AAPL) Financial Analysis (1980-2026)
-- File 04: Fundamentals vs. Market Valuation & SMA-200 Technical Trend Regimes
-- =============================================================================
-- Engine Compatibility: Standard ANSI SQL (SQLite 3.35+ & PostgreSQL 13+)
-- Analytical Scope:
--   - Fundamental vs. Market comparison strictly at Annual grain (FY2018-FY2025, n = 8)
--   - SMA-200 Trend Regime performance across full daily history (1980-2026, n = 11,171 valid days)
-- =============================================================================

-- [QUERY: q1_fundamental_vs_market_annual]
-- Compares annual revenue growth, Services mix, and Services-to-iPhone ratio against
-- fiscal-year stock return and the valuation gap (return_minus_rev_growth_pp).
SELECT
    fiscal_year,
    ROUND(revenue_total_musd, 2)            AS revenue_total_musd,
    ROUND(revenue_total_yoy_pct, 2)         AS revenue_yoy_pct,
    ROUND(revenue_services_yoy_pct, 2)      AS services_yoy_pct,
    ROUND(share_services_pct, 2)            AS services_share_pct,
    ROUND(non_iphone_share_pct, 2)          AS non_iphone_share_pct,
    ROUND(services_to_iphone_ratio, 4)      AS services_to_iphone_ratio,
    ROUND(close_end, 2)                     AS fy_end_close_usd,
    ROUND(annual_return_pct, 2)             AS annual_stock_return_pct,
    ROUND(return_minus_rev_growth_pp, 2)    AS valuation_gap_pp,
    ROUND(annual_volatility_pct, 2)         AS annual_volatility_pct,
    ROUND(sharpe_proxy, 3)                  AS sharpe_proxy,
    CASE
        WHEN return_minus_rev_growth_pp IS NULL THEN 'Baseline (No Prior-FY Rev)'
        WHEN return_minus_rev_growth_pp > 5.0   THEN 'Multiple Expansion'
        WHEN return_minus_rev_growth_pp < -5.0  THEN 'Multiple Compression'
        ELSE 'Aligned with Fundamentals'
    END                                     AS valuation_regime
FROM aapl_annual
WHERE has_revenue_data = 1
ORDER BY fiscal_year;


-- [QUERY: q2_services_era_vs_stock_performance]
-- Compares Early Revenue Window (FY2018-FY2021) vs Services-Scale Era (FY2022-FY2025)
-- linking structural revenue mix shift with market risk/return metrics.
WITH era_tagged AS (
    SELECT
        CASE
            WHEN fiscal_year BETWEEN 2018 AND 2021 THEN '1_Early_Services_Ramp (FY2018-FY2021)'
            WHEN fiscal_year BETWEEN 2022 AND 2025 THEN '2_Services_Scale_Era (FY2022-FY2025)'
        END AS business_era,
        revenue_total_musd,
        revenue_services_musd,
        share_iphone_pct,
        share_services_pct,
        non_iphone_share_pct,
        services_to_iphone_ratio,
        revenue_total_yoy_pct,
        annual_return_pct,
        return_minus_rev_growth_pp,
        annual_volatility_pct,
        max_drawdown_pct,
        sharpe_proxy
    FROM aapl_annual
    WHERE has_revenue_data = 1
)
SELECT
    business_era,
    COUNT(*)                                AS fiscal_years,
    ROUND(AVG(revenue_total_musd), 2)       AS avg_total_rev_musd,
    ROUND(AVG(revenue_services_musd), 2)    AS avg_services_rev_musd,
    ROUND(AVG(share_iphone_pct), 2)         AS avg_iphone_share_pct,
    ROUND(AVG(share_services_pct), 2)       AS avg_services_share_pct,
    ROUND(AVG(non_iphone_share_pct), 2)     AS avg_non_iphone_share_pct,
    ROUND(AVG(services_to_iphone_ratio), 4) AS avg_services_to_iphone_ratio,
    ROUND(AVG(revenue_total_yoy_pct), 2)    AS avg_rev_yoy_pct,
    ROUND(AVG(annual_return_pct), 2)        AS avg_stock_return_pct,
    ROUND(AVG(return_minus_rev_growth_pp), 2) AS avg_valuation_gap_pp,
    ROUND(AVG(annual_volatility_pct), 2)    AS avg_ann_volatility_pct,
    ROUND(AVG(max_drawdown_pct), 2)         AS avg_max_drawdown_pct,
    ROUND(AVG(sharpe_proxy), 3)             AS avg_sharpe_proxy
FROM era_tagged
GROUP BY business_era
ORDER BY business_era;


-- [QUERY: q3_sma200_technical_trend_regimes]
-- Evaluates AAPL daily and forward 20d/60d performance above vs below the 200-day SMA.
WITH daily_forward AS (
    SELECT
        date,
        above_sma_200,
        daily_return,
        return_vol_20d_ann_pct,
        return_vol_60d_ann_pct,
        drawdown_pct,
        rsi_14,
        volume_ratio,
        (LEAD(close, 20) OVER (ORDER BY date) / NULLIF(close, 0) - 1.0) * 100.0 AS fwd_20d_return_pct,
        (LEAD(close, 60) OVER (ORDER BY date) / NULLIF(close, 0) - 1.0) * 100.0 AS fwd_60d_return_pct
    FROM aapl_daily
),
regime_summary AS (
    SELECT
        above_sma_200,
        CASE
            WHEN above_sma_200 = 1 THEN 'Above SMA-200 (Bull Trend)'
            ELSE 'Below SMA-200 (Bear / Correction)'
        END AS trend_regime,
        COUNT(*) AS trading_days,
        AVG(daily_return) * 10000.0 AS avg_daily_return_bps,
        AVG(daily_return) * 252.0 * 100.0 AS annualized_return_proxy_pct,
        SUM(CASE WHEN daily_return > 0 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN daily_return IS NOT NULL THEN 1 ELSE 0 END), 0) AS positive_day_win_rate_pct,
        AVG(return_vol_20d_ann_pct) AS avg_vol_20d_ann_pct,
        AVG(return_vol_60d_ann_pct) AS avg_vol_60d_ann_pct,
        AVG(drawdown_pct) AS avg_drawdown_from_ath_pct,
        AVG(rsi_14) AS avg_rsi_14,
        AVG(volume_ratio) AS avg_volume_ratio,
        AVG(fwd_20d_return_pct) AS avg_fwd_20d_return_pct,
        AVG(fwd_60d_return_pct) AS avg_fwd_60d_return_pct
    FROM daily_forward
    WHERE above_sma_200 IN (0, 1)
    GROUP BY above_sma_200
)
SELECT
    above_sma_200,
    trend_regime,
    trading_days,
    ROUND(trading_days * 100.0 / SUM(trading_days) OVER (), 2) AS pct_of_valid_days,
    ROUND(avg_daily_return_bps, 2)                              AS avg_daily_return_bps,
    ROUND(annualized_return_proxy_pct, 2)                       AS annualized_return_proxy_pct,
    ROUND(positive_day_win_rate_pct, 2)                         AS positive_day_win_rate_pct,
    ROUND(avg_vol_20d_ann_pct, 2)                               AS avg_vol_20d_ann_pct,
    ROUND(avg_vol_60d_ann_pct, 2)                               AS avg_vol_60d_ann_pct,
    ROUND(avg_drawdown_from_ath_pct, 2)                         AS avg_drawdown_from_ath_pct,
    ROUND(avg_rsi_14, 2)                                        AS avg_rsi_14,
    ROUND(avg_volume_ratio, 3)                                  AS avg_volume_ratio,
    ROUND(avg_fwd_20d_return_pct, 2)                            AS avg_fwd_20d_return_pct,
    ROUND(avg_fwd_60d_return_pct, 2)                            AS avg_fwd_60d_return_pct
FROM regime_summary
ORDER BY above_sma_200 DESC;


-- [QUERY: q4_annual_fundamental_join_with_daily_regime]
-- Joins annual 10-K revenue performance with daily SMA-200 bull-regime share per fiscal year (FY2018-FY2025).
WITH daily_fy_regime AS (
    SELECT
        fiscal_year,
        COUNT(*) AS trading_days,
        ROUND(
            SUM(CASE WHEN above_sma_200 = 1 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN above_sma_200 IN (0, 1) THEN 1 ELSE 0 END), 0),
            2
        ) AS pct_days_above_sma_200,
        ROUND(AVG(rsi_14), 2) AS avg_daily_rsi_14,
        ROUND(MIN(drawdown_pct), 2) AS worst_ath_drawdown_pct
    FROM aapl_daily
    GROUP BY fiscal_year
)
SELECT
    a.fiscal_year,
    ROUND(a.revenue_total_musd, 2)      AS revenue_total_musd,
    ROUND(a.revenue_total_yoy_pct, 2)   AS revenue_yoy_pct,
    ROUND(a.share_services_pct, 2)      AS services_share_pct,
    ROUND(a.annual_return_pct, 2)       AS annual_stock_return_pct,
    ROUND(a.return_minus_rev_growth_pp, 2) AS valuation_gap_pp,
    d.pct_days_above_sma_200,
    d.avg_daily_rsi_14,
    d.worst_ath_drawdown_pct
FROM aapl_annual a
INNER JOIN daily_fy_regime d
    ON a.fiscal_year = d.fiscal_year
WHERE a.has_revenue_data = 1
ORDER BY a.fiscal_year;
