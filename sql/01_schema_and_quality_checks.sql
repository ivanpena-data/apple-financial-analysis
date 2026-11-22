-- =============================================================================
-- Apple Inc. (AAPL) Financial Analysis (1980-2026)
-- File 01: Relational Schema Definitions & Data Quality Audit Checks
-- =============================================================================
-- Engine Compatibility: Standard ANSI SQL (SQLite 3.35+ & PostgreSQL 13+)
-- Data Sources (data/processed/):
--   1. aapl_daily_clean.csv     -> aapl_daily     (11,370 trading days)
--   2. aapl_quarterly_clean.csv -> aapl_quarterly (182 fiscal quarters)
--   3. aapl_annual_clean.csv    -> aapl_annual    (46 fiscal years)
--
-- Data-Engineering Guardrail:
--   Official Apple 10-K segment revenues exist at the ANNUAL grain (FY2018-FY2025).
--   They are excluded from aapl_daily and prefixed with fy_ in aapl_quarterly
--   to prevent 252x / 4x fan-out summation errors.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- SECTION A: EXPLICIT TABLE SCHEMAS (DDL)
-- -----------------------------------------------------------------------------

-- [DDL: create_aapl_daily]
CREATE TABLE IF NOT EXISTS aapl_daily (
    date                    TEXT    NOT NULL PRIMARY KEY,
    year                    INTEGER NOT NULL,
    month                   INTEGER NOT NULL,
    day                     INTEGER NOT NULL,
    dayofweek               INTEGER NOT NULL,
    calendar_quarter        INTEGER NOT NULL,
    fiscal_year             INTEGER NOT NULL,
    fiscal_quarter          TEXT    NOT NULL,
    fiscal_quarter_num      INTEGER NOT NULL,
    fiscal_period           TEXT    NOT NULL,
    open                    REAL    NOT NULL,
    high                    REAL    NOT NULL,
    low                     REAL    NOT NULL,
    close                   REAL    NOT NULL,
    volume                  INTEGER NOT NULL,
    dividends               REAL    NOT NULL,
    stock_splits            REAL    NOT NULL,
    is_zero_volume          INTEGER NOT NULL,
    daily_return            REAL,
    log_return              REAL,
    intraday_range          REAL    NOT NULL,
    intraday_range_pct      REAL    NOT NULL,
    intraday_change         REAL    NOT NULL,
    cum_return_since_ipo    REAL    NOT NULL,
    running_ath             REAL    NOT NULL,
    drawdown_pct            REAL    NOT NULL,
    return_5d               REAL,
    return_20d              REAL,
    return_60d              REAL,
    return_252d             REAL,
    return_vol_20d_ann_pct  REAL,
    return_vol_60d_ann_pct  REAL,
    price_std_20d_usd       REAL,
    sma_20                  REAL,
    sma_50                  REAL,
    sma_200                 REAL,
    ema_20                  REAL,
    ema_50                  REAL,
    ema_200                 REAL,
    rsi_14                  REAL,
    macd                    REAL,
    macd_signal             REAL,
    macd_histogram          REAL,
    bb_upper                REAL,
    bb_middle               REAL,
    bb_lower                REAL,
    bb_width                REAL,
    volume_sma_20           REAL,
    volume_ratio            REAL,
    above_sma_200           INTEGER
);

-- [DDL: create_aapl_quarterly]
CREATE TABLE IF NOT EXISTS aapl_quarterly (
    fiscal_year                 INTEGER NOT NULL,
    fiscal_quarter              TEXT    NOT NULL,
    fiscal_quarter_num          INTEGER NOT NULL,
    fiscal_period               TEXT    NOT NULL PRIMARY KEY,
    qtr_start_date              TEXT    NOT NULL,
    qtr_end_date                TEXT    NOT NULL,
    trading_days                INTEGER NOT NULL,
    is_complete_quarter         INTEGER NOT NULL,
    open_start                  REAL    NOT NULL,
    close_end                   REAL    NOT NULL,
    close_avg                   REAL    NOT NULL,
    close_min                   REAL    NOT NULL,
    close_max                   REAL    NOT NULL,
    qtr_return_pct              REAL    NOT NULL,
    close_end_qoq_pct           REAL,
    close_end_yoy_pct           REAL,
    close_avg_qoq_pct           REAL,
    close_avg_yoy_pct           REAL,
    ann_volatility_pct          REAL    NOT NULL,
    max_drawdown_pct            REAL    NOT NULL,
    avg_daily_volume            INTEGER NOT NULL,
    total_volume                INTEGER NOT NULL,
    avg_volume_yoy_pct          REAL,
    avg_rsi_14                  REAL,
    avg_intraday_range          REAL    NOT NULL,
    dividends_paid_usd          REAL    NOT NULL,
    split_factor_product        REAL    NOT NULL,
    has_fy_revenue              INTEGER NOT NULL,
    revenue_grain               TEXT    NOT NULL,
    fy_revenue_total_musd       REAL,
    fy_revenue_iphone_musd      REAL,
    fy_revenue_services_musd    REAL,
    fy_revenue_mac_musd         REAL,
    fy_revenue_wearables_musd   REAL,
    fy_revenue_ipad_musd        REAL,
    fy_share_iphone_pct         REAL,
    fy_share_services_pct       REAL,
    fy_share_mac_pct            REAL,
    fy_share_wearables_pct      REAL,
    fy_share_ipad_pct           REAL,
    fy_revenue_total_yoy_pct    REAL
);

-- [DDL: create_aapl_annual]
CREATE TABLE IF NOT EXISTS aapl_annual (
    fiscal_year                         INTEGER NOT NULL PRIMARY KEY,
    fy_start_date                       TEXT    NOT NULL,
    fy_end_date                         TEXT    NOT NULL,
    trading_days                        INTEGER NOT NULL,
    quarters_covered                    INTEGER NOT NULL,
    is_complete_fy                      INTEGER NOT NULL,
    open_start                          REAL    NOT NULL,
    close_end                           REAL    NOT NULL,
    close_avg                           REAL    NOT NULL,
    close_min                           REAL    NOT NULL,
    close_max                           REAL    NOT NULL,
    annual_return_pct                   REAL    NOT NULL,
    annual_volatility_pct               REAL    NOT NULL,
    max_drawdown_pct                    REAL    NOT NULL,
    sharpe_proxy                        REAL    NOT NULL,
    avg_daily_volume                    INTEGER NOT NULL,
    total_volume                        INTEGER NOT NULL,
    avg_rsi_14                          REAL    NOT NULL,
    dividends_total_usd                 REAL    NOT NULL,
    split_factor_product                REAL    NOT NULL,
    has_revenue_data                    INTEGER NOT NULL,
    revenue_total_musd                  REAL,
    revenue_iphone_musd                 REAL,
    revenue_services_musd               REAL,
    revenue_mac_musd                    REAL,
    revenue_wearables_musd              REAL,
    revenue_ipad_musd                   REAL,
    revenue_segments_sum_musd           REAL,
    revenue_reconciliation_diff_musd    REAL,
    share_iphone_pct                    REAL,
    share_services_pct                  REAL,
    share_mac_pct                       REAL,
    share_wearables_pct                 REAL,
    share_ipad_pct                      REAL,
    revenue_total_yoy_pct               REAL,
    revenue_iphone_yoy_pct              REAL,
    revenue_services_yoy_pct            REAL,
    revenue_mac_yoy_pct                 REAL,
    revenue_wearables_yoy_pct           REAL,
    revenue_ipad_yoy_pct                REAL,
    non_iphone_revenue_musd             REAL,
    non_iphone_share_pct                REAL,
    services_to_iphone_ratio            REAL,
    return_minus_rev_growth_pp          REAL
);


-- -----------------------------------------------------------------------------
-- SECTION B: AUTOMATED DATA QUALITY & INTEGRITY CHECKS
-- -----------------------------------------------------------------------------

-- [QUERY: q1_table_inventory_and_coverage]
-- Verifies row counts, date span, and completeness across all 3 analytical tables.
SELECT
    'aapl_daily'                        AS table_name,
    COUNT(*)                            AS total_rows,
    MIN(date)                           AS start_date,
    MAX(date)                           AS end_date,
    COUNT(*)                            AS complete_records,
    0                                   AS partial_records
FROM aapl_daily
UNION ALL
SELECT
    'aapl_quarterly'                    AS table_name,
    COUNT(*)                            AS total_rows,
    MIN(qtr_start_date)                 AS start_date,
    MAX(qtr_end_date)                   AS end_date,
    SUM(CASE WHEN is_complete_quarter = 1 THEN 1 ELSE 0 END) AS complete_records,
    SUM(CASE WHEN is_complete_quarter = 0 THEN 1 ELSE 0 END) AS partial_records
FROM aapl_quarterly
UNION ALL
SELECT
    'aapl_annual'                       AS table_name,
    COUNT(*)                            AS total_rows,
    MIN(fy_start_date)                  AS start_date,
    MAX(fy_end_date)                    AS end_date,
    SUM(CASE WHEN is_complete_fy = 1 THEN 1 ELSE 0 END)      AS complete_records,
    SUM(CASE WHEN is_complete_fy = 0 THEN 1 ELSE 0 END)      AS partial_records
FROM aapl_annual;


-- [QUERY: q2_primary_key_and_ohlc_quality_audit]
-- Checks zero duplicate keys, zero OHLC/negative-price violations, and trading-day conservation.
SELECT
    'daily_duplicate_dates'             AS check_name,
    COUNT(*) - COUNT(DISTINCT date)     AS violation_count,
    CASE WHEN COUNT(*) = COUNT(DISTINCT date) THEN 'PASS' ELSE 'FAIL' END AS status
FROM aapl_daily
UNION ALL
SELECT
    'daily_ohlc_or_nonpositive_price'   AS check_name,
    SUM(CASE
        WHEN high < low
          OR close > high + 0.000001
          OR close < low - 0.000001
          OR open <= 0 OR high <= 0 OR low <= 0 OR close <= 0
        THEN 1 ELSE 0
    END)                                AS violation_count,
    CASE WHEN SUM(CASE
        WHEN high < low
          OR close > high + 0.000001
          OR close < low - 0.000001
          OR open <= 0 OR high <= 0 OR low <= 0 OR close <= 0
        THEN 1 ELSE 0
    END) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM aapl_daily
UNION ALL
SELECT
    'quarterly_duplicate_periods'       AS check_name,
    COUNT(*) - COUNT(DISTINCT fiscal_period) AS violation_count,
    CASE WHEN COUNT(*) = COUNT(DISTINCT fiscal_period) THEN 'PASS' ELSE 'FAIL' END AS status
FROM aapl_quarterly
UNION ALL
SELECT
    'annual_duplicate_fiscal_years'     AS check_name,
    COUNT(*) - COUNT(DISTINCT fiscal_year) AS violation_count,
    CASE WHEN COUNT(*) = COUNT(DISTINCT fiscal_year) THEN 'PASS' ELSE 'FAIL' END AS status
FROM aapl_annual
UNION ALL
SELECT
    'trading_days_conservation_qtr_vs_daily' AS check_name,
    ABS((SELECT SUM(trading_days) FROM aapl_quarterly) - (SELECT COUNT(*) FROM aapl_daily)) AS violation_count,
    CASE
        WHEN (SELECT SUM(trading_days) FROM aapl_quarterly) = (SELECT COUNT(*) FROM aapl_daily)
        THEN 'PASS' ELSE 'FAIL'
    END AS status
UNION ALL
SELECT
    'trading_days_conservation_ann_vs_daily' AS check_name,
    ABS((SELECT SUM(trading_days) FROM aapl_annual) - (SELECT COUNT(*) FROM aapl_daily)) AS violation_count,
    CASE
        WHEN (SELECT SUM(trading_days) FROM aapl_annual) = (SELECT COUNT(*) FROM aapl_daily)
        THEN 'PASS' ELSE 'FAIL'
    END AS status;


-- [QUERY: q3_partial_vs_complete_fiscal_periods]
-- Explicitly identifies partial edge periods excluded from seasonality & annual averages.
SELECT
    'Annual (FY)'                       AS grain,
    CAST(fiscal_year AS TEXT)           AS period_label,
    fy_start_date                       AS start_date,
    fy_end_date                         AS end_date,
    trading_days,
    CASE WHEN is_complete_fy = 1 THEN 'COMPLETE' ELSE 'PARTIAL' END AS completeness_flag
FROM aapl_annual
WHERE is_complete_fy = 0
UNION ALL
SELECT
    'Quarterly (FQ)'                    AS grain,
    fiscal_period                       AS period_label,
    qtr_start_date                      AS start_date,
    qtr_end_date                        AS end_date,
    trading_days,
    CASE WHEN is_complete_quarter = 1 THEN 'COMPLETE' ELSE 'PARTIAL' END AS completeness_flag
FROM aapl_quarterly
WHERE is_complete_quarter = 0
ORDER BY grain, period_label;


-- [QUERY: q4_segment_revenue_reconciliation_audit]
-- Confirms exact $0.00 segment-to-total revenue reconciliation and 100.00% share sum (FY2018-FY2025).
SELECT
    fiscal_year,
    revenue_total_musd,
    ROUND(
        revenue_iphone_musd
        + revenue_services_musd
        + revenue_mac_musd
        + revenue_wearables_musd
        + revenue_ipad_musd,
        2
    )                                   AS computed_segments_sum_musd,
    revenue_reconciliation_diff_musd,
    ROUND(
        share_iphone_pct
        + share_services_pct
        + share_mac_pct
        + share_wearables_pct
        + share_ipad_pct,
        4
    )                                   AS computed_shares_sum_pct,
    CASE
        WHEN ABS(revenue_reconciliation_diff_musd) < 0.01
         AND ABS(
             (revenue_iphone_musd + revenue_services_musd + revenue_mac_musd
              + revenue_wearables_musd + revenue_ipad_musd) - revenue_total_musd
         ) < 0.01
         AND ABS(
             (share_iphone_pct + share_services_pct + share_mac_pct
              + share_wearables_pct + share_ipad_pct) - 100.0
         ) < 0.01
        THEN 'PASS'
        ELSE 'FAIL'
    END                                 AS reconciliation_status
FROM aapl_annual
WHERE has_revenue_data = 1
ORDER BY fiscal_year;


-- [QUERY: q5_annual_fanout_trap_audit]
-- Documents the 1:N fan-out trap: naive SUM() on broadcast quarterly rows inflates revenue 4.0x.
SELECT
    a.fiscal_year,
    COUNT(q.fiscal_period)                          AS quarterly_rows_count,
    ROUND(a.revenue_total_musd, 2)                  AS true_annual_revenue_musd,
    ROUND(SUM(q.fy_revenue_total_musd), 2)          AS naive_quarterly_sum_musd,
    ROUND(
        SUM(q.fy_revenue_total_musd) / NULLIF(a.revenue_total_musd, 0),
        2
    )                                               AS fanout_inflation_factor
FROM aapl_annual a
INNER JOIN aapl_quarterly q
    ON a.fiscal_year = q.fiscal_year
WHERE a.has_revenue_data = 1
GROUP BY a.fiscal_year, a.revenue_total_musd
ORDER BY a.fiscal_year;
