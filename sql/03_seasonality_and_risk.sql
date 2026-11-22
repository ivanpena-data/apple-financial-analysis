-- =============================================================================
-- Apple Inc. (AAPL) Financial Analysis (1980-2026)
-- File 03: Fiscal Quarter Seasonality, Decade Risk/Return & Top-10 Fiscal Years
-- =============================================================================
-- Engine Compatibility: Standard ANSI SQL (SQLite 3.35+ & PostgreSQL 13+)
-- Analytical Guardrail:
--   - Quarterly seasonality restricts strictly to complete quarters (is_complete_quarter = 1; n = 180)
--   - Annual/decade risk-return restricts strictly to complete fiscal years (is_complete_fy = 1; n = 44)
-- =============================================================================

-- [QUERY: q1_fiscal_quarter_seasonality]
-- Evaluates Q1 (Oct-Dec Holiday) through Q4 (Jul-Sep) across all 180 complete fiscal quarters.
WITH qtr_stats AS (
    SELECT
        fiscal_quarter_num,
        fiscal_quarter,
        CASE fiscal_quarter
            WHEN 'Q1' THEN 'Oct-Dec (Holiday)'
            WHEN 'Q2' THEN 'Jan-Mar'
            WHEN 'Q3' THEN 'Apr-Jun'
            WHEN 'Q4' THEN 'Jul-Sep'
        END AS calendar_window,
        COUNT(*) AS complete_quarters,
        AVG(qtr_return_pct) AS mean_return_pct,
        MIN(qtr_return_pct) AS min_return_pct,
        MAX(qtr_return_pct) AS max_return_pct,
        SUM(CASE WHEN qtr_return_pct > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS win_rate_pct,
        AVG(ann_volatility_pct) AS avg_ann_volatility_pct,
        AVG(max_drawdown_pct) AS avg_max_drawdown_pct,
        AVG(avg_daily_volume) AS avg_daily_volume,
        AVG(avg_rsi_14) AS avg_rsi_14
    FROM aapl_quarterly
    WHERE is_complete_quarter = 1
    GROUP BY fiscal_quarter_num, fiscal_quarter
)
SELECT
    fiscal_quarter,
    calendar_window,
    complete_quarters,
    ROUND(mean_return_pct, 2)           AS mean_qtr_return_pct,
    ROUND(win_rate_pct, 2)              AS positive_qtr_win_rate_pct,
    ROUND(min_return_pct, 2)            AS worst_qtr_return_pct,
    ROUND(max_return_pct, 2)            AS best_qtr_return_pct,
    ROUND(avg_ann_volatility_pct, 2)    AS avg_ann_volatility_pct,
    ROUND(avg_max_drawdown_pct, 2)      AS avg_max_drawdown_pct,
    CAST(ROUND(avg_daily_volume, 0) AS INTEGER) AS avg_daily_volume,
    ROUND(avg_rsi_14, 2)                AS avg_rsi_14,
    RANK() OVER (ORDER BY mean_return_pct DESC) AS return_rank
FROM qtr_stats
ORDER BY fiscal_quarter_num;


-- [QUERY: q2_decade_risk_return_profile]
-- Aggregates complete fiscal years (FY1982-FY2025) by decade to show volatility maturation.
WITH fy_decades AS (
    SELECT
        (fiscal_year / 10) * 10 AS decade_start,
        CAST((fiscal_year / 10) * 10 AS TEXT) || 's' AS decade_label,
        fiscal_year,
        annual_return_pct,
        annual_volatility_pct,
        max_drawdown_pct,
        sharpe_proxy,
        avg_daily_volume,
        dividends_total_usd
    FROM aapl_annual
    WHERE is_complete_fy = 1
)
SELECT
    decade_label,
    COUNT(*)                                                                 AS complete_fys,
    MIN(fiscal_year)                                                         AS first_fy,
    MAX(fiscal_year)                                                         AS last_fy,
    ROUND(AVG(annual_return_pct), 2)                                         AS avg_annual_return_pct,
    ROUND(
        SUM(CASE WHEN annual_return_pct > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    )                                                                        AS positive_fy_win_rate_pct,
    ROUND(AVG(annual_volatility_pct), 2)                                     AS avg_ann_volatility_pct,
    ROUND(AVG(max_drawdown_pct), 2)                                          AS avg_max_drawdown_pct,
    ROUND(MIN(max_drawdown_pct), 2)                                          AS worst_intra_fy_drawdown_pct,
    ROUND(AVG(sharpe_proxy), 3)                                              AS avg_sharpe_proxy,
    ROUND(MAX(annual_return_pct), 2)                                         AS best_fy_return_pct,
    ROUND(MIN(annual_return_pct), 2)                                         AS worst_fy_return_pct,
    ROUND(SUM(dividends_total_usd), 4)                                       AS total_dividends_usd
FROM fy_decades
GROUP BY decade_start, decade_label
ORDER BY decade_start;


-- [QUERY: q3_top10_best_and_worst_fiscal_years]
-- Ranks the Top-10 best and Top-10 worst complete fiscal years using DENSE_RANK().
WITH ranked_fys AS (
    SELECT
        fiscal_year,
        fy_start_date,
        fy_end_date,
        annual_return_pct,
        annual_volatility_pct,
        max_drawdown_pct,
        sharpe_proxy,
        close_end,
        DENSE_RANK() OVER (ORDER BY annual_return_pct DESC) AS best_rank,
        DENSE_RANK() OVER (ORDER BY annual_return_pct ASC)  AS worst_rank
    FROM aapl_annual
    WHERE is_complete_fy = 1
)
SELECT
    'TOP_10_BEST'                       AS category,
    best_rank                           AS rank_in_category,
    fiscal_year,
    ROUND(annual_return_pct, 2)         AS annual_return_pct,
    ROUND(annual_volatility_pct, 2)     AS annual_volatility_pct,
    ROUND(max_drawdown_pct, 2)          AS max_drawdown_pct,
    ROUND(sharpe_proxy, 3)              AS sharpe_proxy,
    ROUND(close_end, 4)                 AS fy_close_end_usd
FROM ranked_fys
WHERE best_rank <= 10
UNION ALL
SELECT
    'TOP_10_WORST'                      AS category,
    worst_rank                          AS rank_in_category,
    fiscal_year,
    ROUND(annual_return_pct, 2)         AS annual_return_pct,
    ROUND(annual_volatility_pct, 2)     AS annual_volatility_pct,
    ROUND(max_drawdown_pct, 2)          AS max_drawdown_pct,
    ROUND(sharpe_proxy, 3)              AS sharpe_proxy,
    ROUND(close_end, 4)                 AS fy_close_end_usd
FROM ranked_fys
WHERE worst_rank <= 10
ORDER BY category, rank_in_category;
