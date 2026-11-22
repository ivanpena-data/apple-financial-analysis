-- =============================================================================
-- Apple Inc. (AAPL) Financial Analysis (1980-2026)
-- File 02: Executive Revenue KPIs, Window Functions & Segment Mix Evolution
-- =============================================================================
-- Engine Compatibility: Standard ANSI SQL (SQLite 3.35+ & PostgreSQL 13+)
-- Analytical Grain: Annual 10-K Fiscal Years (FY2018-FY2025, has_revenue_data = 1)
-- Demonstrates: CTEs, LAG(), FIRST_VALUE(), SUM() OVER, AVG() OVER, RANK()
-- =============================================================================

-- [QUERY: q1_annual_revenue_growth_and_rolling]
-- Computes FY2018-FY2025 total revenue, YoY dollar & % growth, cumulative revenue,
-- 3-year rolling revenue average, FY2018-indexed scale, and revenue rank.
WITH annual_rev AS (
    SELECT
        fiscal_year,
        revenue_total_musd,
        LAG(revenue_total_musd) OVER (ORDER BY fiscal_year) AS prev_fy_revenue_musd,
        FIRST_VALUE(revenue_total_musd) OVER (ORDER BY fiscal_year) AS fy2018_baseline_musd
    FROM aapl_annual
    WHERE has_revenue_data = 1
)
SELECT
    fiscal_year,
    ROUND(revenue_total_musd, 2) AS revenue_total_musd,
    ROUND(revenue_total_musd - prev_fy_revenue_musd, 2) AS yoy_dollar_growth_musd,
    ROUND(
        (revenue_total_musd - prev_fy_revenue_musd) * 100.0
        / NULLIF(prev_fy_revenue_musd, 0),
        2
    ) AS yoy_growth_pct,
    ROUND(
        SUM(revenue_total_musd) OVER (
            ORDER BY fiscal_year
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS cumulative_revenue_musd,
    ROUND(
        AVG(revenue_total_musd) OVER (
            ORDER BY fiscal_year
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3yr_avg_revenue_musd,
    ROUND(revenue_total_musd * 100.0 / NULLIF(fy2018_baseline_musd, 0), 2) AS index_fy2018_100,
    RANK() OVER (ORDER BY revenue_total_musd DESC) AS revenue_rank
FROM annual_rev
ORDER BY fiscal_year;


-- [QUERY: q2_segment_mix_shift_and_diversification]
-- Tracks segment mix evolution (iPhone, Services, Wearables, Mac, iPad),
-- Non-iPhone diversification, Services-to-iPhone ratio, and cumulative share shift vs FY2018.
WITH segment_base AS (
    SELECT
        fiscal_year,
        revenue_total_musd,
        revenue_iphone_musd,
        revenue_services_musd,
        revenue_wearables_musd,
        revenue_mac_musd,
        revenue_ipad_musd,
        non_iphone_revenue_musd,
        share_iphone_pct,
        share_services_pct,
        share_wearables_pct,
        share_mac_pct,
        share_ipad_pct,
        non_iphone_share_pct,
        services_to_iphone_ratio,
        FIRST_VALUE(share_iphone_pct) OVER (ORDER BY fiscal_year)     AS fy18_iphone_share_pct,
        FIRST_VALUE(share_services_pct) OVER (ORDER BY fiscal_year)   AS fy18_services_share_pct,
        FIRST_VALUE(non_iphone_share_pct) OVER (ORDER BY fiscal_year) AS fy18_non_iphone_share_pct
    FROM aapl_annual
    WHERE has_revenue_data = 1
)
SELECT
    fiscal_year,
    ROUND(revenue_total_musd, 2)                                    AS total_rev_musd,
    ROUND(revenue_iphone_musd, 2)                                   AS iphone_rev_musd,
    ROUND(revenue_services_musd, 2)                                 AS services_rev_musd,
    ROUND(non_iphone_revenue_musd, 2)                               AS non_iphone_rev_musd,
    ROUND(share_iphone_pct, 2)                                      AS iphone_share_pct,
    ROUND(share_services_pct, 2)                                    AS services_share_pct,
    ROUND(share_wearables_pct, 2)                                   AS wearables_share_pct,
    ROUND(share_mac_pct, 2)                                         AS mac_share_pct,
    ROUND(share_ipad_pct, 2)                                        AS ipad_share_pct,
    ROUND(non_iphone_share_pct, 2)                                  AS non_iphone_share_pct,
    ROUND(services_to_iphone_ratio, 4)                              AS services_to_iphone_ratio,
    ROUND(share_iphone_pct - fy18_iphone_share_pct, 2)              AS iphone_share_shift_vs_fy18_pp,
    ROUND(share_services_pct - fy18_services_share_pct, 2)          AS services_share_shift_vs_fy18_pp,
    ROUND(non_iphone_share_pct - fy18_non_iphone_share_pct, 2)      AS non_iphone_shift_vs_fy18_pp
FROM segment_base
ORDER BY fiscal_year;


-- [QUERY: q3_segment_fy18_vs_fy25_scorecard]
-- Unpivots all 5 product lines to compare FY2018 vs FY2025 scale, dollar growth,
-- growth contribution share, share shift (pp), and growth ranking.
WITH segment_long AS (
    SELECT fiscal_year, 'iPhone' AS segment, revenue_iphone_musd AS rev_musd, share_iphone_pct AS share_pct, revenue_iphone_yoy_pct AS yoy_pct
    FROM aapl_annual WHERE has_revenue_data = 1
    UNION ALL
    SELECT fiscal_year, 'Services', revenue_services_musd, share_services_pct, revenue_services_yoy_pct
    FROM aapl_annual WHERE has_revenue_data = 1
    UNION ALL
    SELECT fiscal_year, 'Wearables, Home & Accessories', revenue_wearables_musd, share_wearables_pct, revenue_wearables_yoy_pct
    FROM aapl_annual WHERE has_revenue_data = 1
    UNION ALL
    SELECT fiscal_year, 'Mac', revenue_mac_musd, share_mac_pct, revenue_mac_yoy_pct
    FROM aapl_annual WHERE has_revenue_data = 1
    UNION ALL
    SELECT fiscal_year, 'iPad', revenue_ipad_musd, share_ipad_pct, revenue_ipad_yoy_pct
    FROM aapl_annual WHERE has_revenue_data = 1
),
segment_endpoints AS (
    SELECT
        segment,
        MAX(CASE WHEN fiscal_year = 2018 THEN rev_musd END)   AS rev_fy2018_musd,
        MAX(CASE WHEN fiscal_year = 2025 THEN rev_musd END)   AS rev_fy2025_musd,
        MAX(CASE WHEN fiscal_year = 2018 THEN share_pct END)  AS share_fy2018_pct,
        MAX(CASE WHEN fiscal_year = 2025 THEN share_pct END)  AS share_fy2025_pct,
        AVG(yoy_pct)                                          AS avg_yoy_growth_pct,
        SUM(rev_musd)                                         AS cumulative_8yr_rev_musd
    FROM segment_long
    GROUP BY segment
),
growth_calc AS (
    SELECT
        segment,
        rev_fy2018_musd,
        rev_fy2025_musd,
        rev_fy2025_musd - rev_fy2018_musd                     AS dollar_growth_musd,
        (rev_fy2025_musd - rev_fy2018_musd) * 100.0
            / NULLIF(rev_fy2018_musd, 0)                      AS total_growth_pct,
        rev_fy2025_musd / NULLIF(rev_fy2018_musd, 0)          AS growth_multiple_7yr,
        share_fy2018_pct,
        share_fy2025_pct,
        share_fy2025_pct - share_fy2018_pct                   AS share_shift_pp,
        avg_yoy_growth_pct,
        cumulative_8yr_rev_musd
    FROM segment_endpoints
)
SELECT
    segment,
    ROUND(rev_fy2018_musd, 2)                                 AS rev_fy2018_musd,
    ROUND(rev_fy2025_musd, 2)                                 AS rev_fy2025_musd,
    ROUND(dollar_growth_musd, 2)                              AS dollar_growth_musd,
    ROUND(
        dollar_growth_musd * 100.0 / SUM(dollar_growth_musd) OVER (),
        2
    )                                                         AS pct_of_total_company_growth,
    ROUND(total_growth_pct, 2)                                AS total_growth_pct,
    ROUND(growth_multiple_7yr, 3)                             AS growth_multiple_7yr,
    ROUND(share_fy2018_pct, 2)                                AS share_fy2018_pct,
    ROUND(share_fy2025_pct, 2)                                AS share_fy2025_pct,
    ROUND(share_shift_pp, 2)                                  AS share_shift_pp,
    ROUND(avg_yoy_growth_pct, 2)                              AS avg_annual_yoy_pct,
    ROUND(cumulative_8yr_rev_musd, 2)                         AS cumulative_8yr_rev_musd,
    RANK() OVER (ORDER BY total_growth_pct DESC)              AS pct_growth_rank,
    RANK() OVER (ORDER BY dollar_growth_musd DESC)            AS dollar_growth_rank
FROM growth_calc
ORDER BY dollar_growth_rank;
