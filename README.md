# Apple Inc. (AAPL) — 45-Year Financial & Market Analysis (1980–2026) IA developed

**End-to-end financial analytics, data-integrity engineering, and valuation study covering 45.1 years of Apple Inc. market history (11,370 trading days) and 8 years of audited 10-K product segment revenue (FY2018–FY2025).**  
Built as a modular, 100% reproducible **Python + ANSI SQL** analytics platform featuring an interactive **Streamlit** web terminal, a standalone **Plotly** HTML executive report, 7 dark-institutional 300-DPI visuals, and **12 automated `pytest` checks** — with zero reconciliation variance (`$0.00`) across every deliverable.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-6.3-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Interactive%20App-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-ANSI%20%2F%20SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-12%20Passing-2EA44F?style=flat-square&logo=pytest&logoColor=white)
![Workflow](https://img.shields.io/badge/Workflow-Human--Directed%20%2B%20AI--Assisted-6E56CF?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-0071E3?style=flat-square)

![Executive Financial Intelligence Dashboard](outputs/charts/00_executive_dashboard_overview.png)

---

## Executive KPI Summary

| Metric | Verified Value | Scope & Context |
|---|---|---|
| **FY2025 Total Revenue** | **$416.2B** (`$416,161M`) | All-time high annual revenue (`+$150.6B` / `+56.69%` vs. FY2018) |
| **FY2018–FY2025 Revenue CAGR** | **6.63%** | 7-year compound annual growth across 8 audited 10-K fiscal years |
| **Services Revenue (FY2025)** | **$109.2B** (`26.23%` share) | **15.53% CAGR** (`+174.63%`); generated **46.10%** of total company dollar growth |
| **45-Year Stock Return** | **2,521x** (`18.96%` CAGR) | Adj. close `$0.0984` (`1980-12-12`) to `$248.04` (`2026-01-23`), `224x` cumulative splits |
| **All-Time High Close** | **$286.19** (`2025-12-02`) | `2,908.8x` IPO close (`19.40%` CAGR); intraday peak `$288.62` (`2025-12-03`) |
| **Segment Reconciliation Error** | **$0.00** (`0.000%` diff) | Exact parity (`SUM(5 segments) == revenue_total`) across all 8 fiscal years |

---

## Interactive Python Dashboards

All interactive analytics run on a unified **100% Python + Plotly 6.3** visualization layer (`src/apple_analytics/charts.py`), shipped in two complementary executive formats:

### 1. Interactive Streamlit Web Terminal ([`app/dashboard.py`](app/dashboard.py))
- **6 Interactive Analytical Tabs:** `Executive Overview`, `Product Segments`, `Seasonality Audit`, `Fundamentals & Valuation`, `Risk & Regimes`, and `Data Integrity & SQL Audit`.
- **Institutional Dark Theme & Controls:** Styled via [`.streamlit/config.toml`](.streamlit/config.toml) with custom KPI cards, interactive date-range filtering (`1980–2026`), `Log` / `Linear` price scale toggle, `SMA-200` and historical milestone overlays, product segment multi-select, a live viewer for all **15 verified ANSI SQL queries** (`outputs/sql_verification_summary.json`), and one-click clean CSV downloads.
- **Launch locally:** `streamlit run app/dashboard.py` (smoke-tested via Streamlit `AppTest` with zero exceptions and zero deprecation warnings).

### 2. Standalone Interactive HTML Executive Dashboard ([`outputs/dashboard/apple_executive_dashboard.html`](outputs/dashboard/apple_executive_dashboard.html))
- **Zero-Server Browser Delivery:** A self-contained, responsive **`744 KB`** dark Apple-Keynote HTML report generated reproducibly by [`src/build_dashboard.py`](src/build_dashboard.py).
- **Full Interactivity:** Embeds all **7 interactive Plotly figures** across all `11,370` daily trading days with rich hover tooltips, zoom/pan, `1Y / 5Y / 10Y / ALL` range selectors, sticky navigation, 6 KPI cards, and a live reconciliation badge — open directly in any web browser with zero server setup.

---

## Data Engineering Highlight — Catching the 1:N Fan-Out & Volatility Traps

Before modeling or charting, a forensic schema audit of `data/raw/aapl_master_enriched.csv` (`11,370 rows × 81 columns`) uncovered two severe real-world data integrity traps that silently corrupt naive analyses:

### 1. The 1:N Annual Revenue Fan-Out Trap (4x to 250x Overcounting)
- **What went wrong in the raw dataset:** Apple's 6 `revenue_*` and 5 `share_*` columns contain **annual 10-K totals** for FY2018–FY2025 (`2,010` daily rows; `82.3%` null pre-FY2018) broadcast identically onto every trading day and all four fiscal quarters (`Q1 = Q2 = Q3 = Q4`) of each fiscal year.
- **Impact of naive aggregation (FY2025 example):**
  - Naive daily `SUM(revenue_total)`: **`$104,040.25B`** (~250x inflation)
  - Naive quarterly `SUM(revenue_total)` across Q1–Q4: **`$1,664.64B`** (exact **4.0x** inflation)
  - True deduplicated annual 10-K revenue: **`$416.16B`** (`$416,161M`)
- **Engineering fix (`src/apple_analytics/etl.py` via `src/data_cleaning.py`):** Enforced strict **multi-grain table separation** — removing broadcast annual revenue from the daily market table, explicitly prefixing reference annual columns (`fy_*` + `revenue_grain` flag) in the quarterly table, and isolating 10-K fundamentals in an annual table with automated `$0.00` reconciliation assertions and `is_complete_fy` / `is_complete_quarter` boundary flags (isolating partial periods `FY1981`, `FY2026`, `FY1981-Q1`, and `FY2026-Q2`).

### 2. The Raw USD Volatility Bug (`volatility_20d` ≠ Return Volatility)
- **What went wrong in the raw dataset:** The raw `volatility_20d` column computes `close.rolling(20).std()` in **raw USD** rather than percentage returns. Because AAPL grew from pennies to ~$250+, raw `volatility_20d` scales mechanically with share price, falsely implying that risk exploded **2,152x** over 40 years:

| Calendar Year | Avg Adj. Close ($) | Raw `volatility_20d` (USD Std) | True 20-Day Ann. Return Vol (%) |
|---|---:|---:|---:|
| **1985** | `$0.0692` | `$0.0033` | **43.09%** |
| **2000** | `$0.6855` | `$0.0586` | **78.94%** |
| **2015** | `$26.8447` | `$0.6589` | **25.73%** |
| **2025** | `$231.7797` | `$7.1021` | **28.69%** |

- **Engineering fix (`src/apple_analytics/etl.py`):** Renamed the raw column to `price_std_20d_usd` for transparency and engineered true annualized percentage return volatility (`return_vol_20d_ann_pct`, `return_vol_60d_ann_pct`, `ann_volatility_pct`) using `std(daily_return) × √252 × 100`. Also flagged the single historical zero-volume trading day (`1981-08-10`, `is_zero_volume = 1`).

---

## Business Questions & Verified Findings

### 1. How Did Apple's Product Segment Mix Evolve (FY2018–FY2025)?
Apple transitioned from an iPhone-concentrated hardware manufacturer into a balanced hardware-plus-recurring-services ecosystem. Total revenue grew from **$265.6B** (FY2018) to **$416.2B** (FY2025), while **Non-iPhone revenue nearly doubled** from `$100.7B` (`37.92%`) to `$206.6B` (`49.64%`), raising the **Services-to-iPhone ratio from `0.241x` to `0.521x`**.

| Product Segment | FY2018 ($M) | FY2025 ($M) | 7-Yr Growth ($M) | 7-Yr Growth (%) | 7-Yr CAGR (%) | Share of Total Growth | FY18 → FY25 Share |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Services** | $39,748 | $109,158 | +$69,410 | +174.63% | **15.53%** | **46.10%** | 14.97% → **26.23%** (`+11.26 pp`) |
| **iPhone** | $164,888 | $209,586 | +$44,698 | +27.11% | 3.49% | 29.69% | 62.08% → **50.36%** (`-11.72 pp`) |
| **Wearables, Home & Acc.** | $17,381 | $35,686 | +$18,305 | +105.32% | **10.82%** | 12.16% | 6.54% → **8.57%** (`+2.03 pp`) |
| **iPad** | $18,380 | $28,023 | +$9,643 | +52.46% | 6.21% | 6.40% | 6.92% → **6.73%** (`-0.19 pp`) |
| **Mac** | $25,198 | $33,708 | +$8,510 | +33.77% | 4.24% | 5.65% | 9.49% → **8.10%** (`-1.39 pp`) |
| **Total Apple Inc.** | **$265,595** | **$416,161** | **+$150,566** | **+56.69%** | **6.63%** | **100.00%** | **100.00% (`$0.00` diff)** |

### 2. What Does 45 Years of Compounding & Drawdown Survival Look Like?
- From its IPO close (`$0.0984` on `1980-12-12`) to `2026-01-23` (`$248.04`), AAPL compounded at **18.96% CAGR** (`2,521.0x`), surviving **5 stock splits** (`2:1`, `2:1`, `2:1`, `7:1`, `4:1` = `224x` cumulative) and **89 dividend distributions** (`1987–2025`).
- Across **44 complete fiscal years** (`FY1982–FY2025`), AAPL averaged **+31.93%** annual return (median `+23.79%`), ranging from **+238.26%** (`FY1987`) to **-47.64%** (`FY1993`).
- Compounding required enduring severe early-era drawdowns — deepest at **-81.80%** (`2003-04-17`, Dot-Com Bust) and **-81.24%** (`1997-12-23`, Pre-Jobs Crisis) — whereas post-2018 macro shocks compressed to **-31.43%** (2020 COVID-19), **-30.91%** (2022–2023 rate hikes), and **-33.36%** (2025 tariff/macro pullback).

### 3. Is Fiscal-Quarter Stock Seasonality Statistically Significant?
Because 10-K revenue is annual-only, seasonality was audited rigorously on **180 complete fiscal quarters** (`FY1981-Q2` through `FY2026-Q1`, 45 observations per quarter):

| Fiscal Quarter | Calendar Window | Complete Qtrs (n) | Mean Return | Median Return | Win Rate | Mean Ann. Volatility | Mean Max Drawdown |
|---|---|---:|---:|---:|---:|---:|---:|
| **Q1** | Oct–Dec (Holiday) | 45 | **+11.45%** | **+10.21%** | **71.11%** | 40.30% | -16.54% |
| **Q2** | Jan–Mar | 45 | +8.80% | +3.52% | 53.33% | 41.63% | -17.57% |
| **Q3** | Apr–Jun | 45 | +3.85% | +5.35% | 60.00% | **37.58%** | -18.01% |
| **Q4** | Jul–Sep | 45 | +5.47% | +8.95% | 64.44% | 41.69% | -18.97% |

- **Honest Statistical Verdict:** While Q1 Holiday leads descriptively (`+11.45%` mean, `71.11%` win rate), formal hypothesis tests confirm the cross-quarter difference is **not statistically significant** at `α = 0.05` (**Kruskal-Wallis `H = 1.955, p = 0.5818`**; **One-Way ANOVA `F = 0.826, p = 0.4809`**; volatility Kruskal-Wallis `H = 1.384, p = 0.7092`). Wide quarterly return dispersion (`20.15%–27.54%` std dev) means Q1 outperformance should be treated as a soft historical tendency rather than a reliable standalone trading edge.

### 4. Does Annual Revenue Growth Explain Annual Stock Returns?
- **Long-term levels are tightly anchored by Services (`n = 8` FYs):** Services Revenue shows the strongest correlation with FY-End Close (**Pearson `r = 0.9749, p = 3.9e-5`; Spearman `ρ = 0.9762`**), outpacing Total Revenue vs. FY-End Close (`r = 0.8719, ρ = 0.8333`; vs. FY-Avg Close `r = 0.9623`) and iPhone Revenue (`r = 0.7636, ρ = 0.7619`).
- **Short-term YoY growth decouples via valuation multiple expansion (`n = 7` FYs):** Contemporaneous Total Revenue YoY (%) vs. Annual Stock Return (%) yields **`r = -0.0111` (`p = 0.981`)** and **`ρ = -0.2857`**. Forward-looking valuation shifts dominate single-year returns — most dramatically in **FY2020** (`+5.51%` revenue growth vs. `+108.88%` stock return, a **`+103.37 pp`** multiple-expansion gap), followed by digestion in **FY2021** (`+33.26%` revenue vs. `+22.97%` stock return, `-10.29 pp`), and renewed re-rating in **FY2023–FY2024** (`+27.42 pp` and `+34.76 pp`) as Services surpassed `22%–25%` of revenue.

### 5. Risk Maturation & SMA-200 Technical Trend Regimes
- **Volatility Halved Across Both Calendar & Fiscal Decade Definitions:**
  - *Calendar-decade daily grain (`apple_analytics.metrics` & `notebooks/EDA_Apple.ipynb`, Chart 6):* Annualized volatility fell from **49.88%** (1980s), **50.55%** (1990s), and **50.94%** (2000s) to **25.75%** (2010s, Sharpe proxy `1.07`) and **31.71%** (2020s through Jan 2026, Sharpe proxy `0.81`).
  - *Fiscal-year-decade complete-FY grain (44 complete FYs, FY1982–FY2025; `sql/03_seasonality_and_risk.sql` & `apple_analytics.metrics`):* Average annual volatility similarly fell from **48.47%** (1980s) / **49.26%** (1990s) / **49.47%** (2000s) to **25.55%** (2010s, `90.0%` positive-FY win rate) and **31.10%** (2020s, `83.33%` win rate).
- **SMA-200 Trend Filter (`11,171` valid trading days):** AAPL traded **Above SMA-200** `65.63%` of the time (`7,331` days), delivering **+33.05%** forward 1-day annualized return at **38.75%** volatility (**`0.85` Sharpe proxy**), versus **+21.03%** annualized return at **51.67%** volatility (**`0.41` Sharpe proxy**) when **Below SMA-200** (`34.37%` of days) — a **~2.1x risk-adjusted efficiency advantage** in uptrends. Longer-horizon forward 60-day returns average `+6.63%` above SMA-200 vs. `+8.36%` below SMA-200, reflecting sharp post-correction dip rebounds at materially higher volatility (`46.49%` vs. `34.85%` 20-day ann. vol).
- **RSI-14 Momentum Profile (`11,357` valid days):** Mean `53.33` (median `53.35`), spending `18.60%` of sessions overbought (`>70`), `71.59%` neutral (`30–70`), and `9.81%` oversold (`<30`).

---

## Visual Gallery

All 7 dark-slate institutional visuals (`300 DPI`, Apple Keynote × Bloomberg palette — including the hero overview above and the 6 analytical plates below) are generated deterministically by [`src/apple_analytics/static_charts.py`](src/apple_analytics/static_charts.py), embedded inline in [`notebooks/EDA_Apple.ipynb`](notebooks/EDA_Apple.ipynb), and stored in `outputs/charts/`.

### 1. 45-Year Stock Trajectory, Product Eras & Drawdown History
![45-Year Stock Price History & Drawdowns](outputs/charts/01_stock_price_history_eras.png)
*Log-scale compounding from `$0.0984` to `$286.19` ATH (`2,908.8x`) across Apple's defining product eras, paired with historical underwater drawdowns highlighting the structural compression of tail risk after 2010.*

### 2. Annual Revenue Scale & Structural Product Mix Shift (FY2018–FY2025)
![Revenue by Segment Evolution](outputs/charts/02_revenue_by_segment_evolution.png)
*Official 10-K revenue scaling from `$265.6B` to `$416.2B` (`$0.00` reconciliation diff), illustrating iPhone's share declining `-11.72 pp` (`62.08% → 50.36%`) as Services expanded `+11.26 pp` (`14.97% → 26.23%`).*

### 3. The Services Transformation: Indexed Growth, 7-Yr CAGR & Dollar Contribution
![Services Transformation & CAGR](outputs/charts/03_services_transformation_cagr.png)
*Services compounded at `15.53%` CAGR (`2.75x` since FY2018), outpacing every hardware segment and contributing `46.10%` (`+$69.4B`) of Apple's total `$150.6B` incremental revenue growth.*

### 4. Fiscal Quarter Market Seasonality & Statistical Hypothesis Audit (180 Complete Quarters)
![Fiscal Quarter Seasonality](outputs/charts/04_fiscal_seasonality_market.png)
*Across 45 years of complete fiscal quarters (`FY1981-Q2`–`FY2026-Q1`), Q1 Holiday leads descriptively (`+11.45%` mean, `71.11%` win rate), yet Kruskal-Wallis (`p = 0.5818`) and ANOVA (`p = 0.4809`) confirm no statistically significant quarterly return edge.*

### 5. Fundamental Revenue Anchors vs. Annual Multiple Expansion (FY2018–FY2025)
![Fundamental vs Market Correlation](outputs/charts/05_fundamental_vs_market_correlation.png)
*Services Revenue tracks FY-End share price most closely (`r = 0.9749`, `ρ = 0.9762`), while single-year stock returns decouple from contemporaneous revenue growth (`r = -0.0111`) due to forward-looking valuation multiple swings (e.g., FY2020 `+103.4 pp`).*

### 6. Volatility Maturation by Decade, SMA-200 Trend Regimes & RSI-14 Distribution
![Risk, Volatility & Technical Regimes](outputs/charts/06_risk_volatility_technical_regimes.png)
*Calendar-decade annualized volatility fell by nearly half from `~50%` (1980s–2000s) to `25.8%` (2010s) and `31.7%` (2020s), while trading above the SMA-200 delivered more than 2x the forward risk-adjusted return (`0.85` vs. `0.41` Sharpe proxy).*

---

## Technical Architecture & Deliverables

### Modular Repository Structure
```text
apple-financial-analysis/
├── .streamlit/
│   └── config.toml                              # Dark Apple-institutional Streamlit theme
├── app/
│   └── dashboard.py                             # 6-tab interactive Streamlit web terminal
├── data/
│   ├── raw/
│   │   └── aapl_master_enriched.csv             # Raw dataset (11,370 rows × 81 cols, 1980–2026)
│   └── processed/
│       ├── aapl_daily_clean.csv                 # Daily market grain (11,370 × 50; fan-out removed)
│       ├── aapl_quarterly_clean.csv             # Fiscal quarter grain (182 × 41; 180 complete)
│       └── aapl_annual_clean.csv                # Fiscal year 10-K grain (46 × 44; $0.00 recon diff)
├── src/
│   ├── apple_analytics/                         # Modular Python analytics package (src layout)
│   │   ├── __init__.py
│   │   ├── config.py                            # Centralized paths, dark/light color tokens, milestones
│   │   ├── etl.py                               # Deterministic multi-grain ETL & reconciliation assertions
│   │   ├── metrics.py                           # Statistical & financial KPI engine (exports key_metrics.json)
│   │   ├── sql_runner.py                        # Ephemeral SQLite verification engine (3 DDL + 15 queries)
│   │   ├── charts.py                            # Plotly 6.3 interactive chart factory (7 figures)
│   │   └── static_charts.py                     # 300-DPI Matplotlib/Seaborn dark-slate chart suite (7 plates)
│   ├── data_cleaning.py                         # CLI entrypoint for deterministic ETL pipeline
│   ├── run_sql_analysis.py                      # CLI entrypoint for ANSI SQL verification suite
│   └── build_dashboard.py                       # CLI builder for standalone interactive HTML dashboard
├── sql/
│   ├── 01_schema_and_quality_checks.sql         # Explicit DDL, PK/OHLC audits, 4.0x fan-out proof
│   ├── 02_executive_kpis_and_segments.sql       # CTEs & window functions (LAG, FIRST_VALUE, RANK, OVER)
│   ├── 03_seasonality_and_risk.sql              # Q1–Q4 seasonality, decade rollups, Top-10 FYs (DENSE_RANK)
│   └── 04_fundamental_vs_market.sql             # Valuation gaps, Services eras, SMA-200 regimes (LEAD)
├── notebooks/
│   └── EDA_Apple.ipynb                          # Executed 23-cell narrative EDA (7 inline dark-slate charts)
├── outputs/
│   ├── charts/
│   │   ├── 00_executive_dashboard_overview.png
│   │   ├── 01_stock_price_history_eras.png
│   │   ├── 02_revenue_by_segment_evolution.png
│   │   ├── 03_services_transformation_cagr.png
│   │   ├── 04_fiscal_seasonality_market.png
│   │   ├── 05_fundamental_vs_market_correlation.png
│   │   └── 06_risk_volatility_technical_regimes.png
│   ├── dashboard/
│   │   └── apple_executive_dashboard.html       # Standalone interactive Plotly HTML dashboard (744 KB)
│   ├── key_metrics.json                         # Machine-readable KPI & statistical test export
│   └── sql_verification_summary.json            # Automated SQL audit & query verification log
├── tests/
│   ├── test_pipeline.py                         # 7 tests: ETL determinism, $0.00 recon, fan-out, 15 SQL checks
│   └── test_dashboard.py                        # 5 tests: Plotly builders, HTML output, Streamlit AppTest smoke
├── pyproject.toml                               # PEP 621 package, pytest, and ruff configuration
├── requirements.txt                             # Reproducible Python dependencies
├── LICENSE                                      # MIT License
└── README.md
```

### Analytical Pillars
1. **Modular Python Package & Executed EDA Notebook** (`src/apple_analytics/`, `notebooks/EDA_Apple.ipynb`)
   - Clean `src` package architecture (`pyproject.toml`) separating configuration, deterministic ETL (`etl.py`), financial & statistical computation (`metrics.py`), SQL verification (`sql_runner.py`), interactive Plotly charts (`charts.py`), and 300-DPI executive static charts (`static_charts.py`).
   - 23-cell executed Jupyter notebook (`8` executive narrative sections + `15/15` clean code cells, `7` inline dark-slate PNGs, zero errors/warnings) importing directly from `apple_analytics`.
2. **Interactive Python Dashboards** (`app/dashboard.py`, `src/build_dashboard.py`, `outputs/dashboard/apple_executive_dashboard.html`)
   - 6-tab Streamlit web application for live exploration, filtering, SQL audit browsing, and CSV downloads, paired with a standalone `744 KB` Plotly HTML executive report for instant zero-setup viewing.
3. **Production ANSI SQL Analytical Suite** (`sql/01_...` through `04_...`, `src/run_sql_analysis.py`)
   - **3 DDL schemas + 15 analytical queries** compatible with SQLite and PostgreSQL (zero proprietary extensions), leveraging CTEs, `LAG`, `LEAD`, `FIRST_VALUE`, `DENSE_RANK`, `RANK`, `SUM() OVER`, and `AVG() OVER`.
   - Verified automatically in an ephemeral in-memory SQLite engine (`outputs/sql_verification_summary.json`: `15/15` queries passed, `0` quality violations).
4. **Automated Quality & Smoke Test Suite** (`tests/test_pipeline.py`, `tests/test_dashboard.py`)
   - **12/12 `pytest` tests passing**, verifying ETL byte-level determinism, schema integrity, `$0.00` 10-K segment reconciliation, 1:N fan-out & USD-volatility guardrails, 15/15 SQL execution checks, all 7 Plotly figure builders, standalone HTML dashboard generation, and Streamlit `AppTest` runtime execution with zero deprecation warnings.

---

## Reproducibility / Quick Start

The raw dataset (`data/raw/aapl_master_enriched.csv`) is versioned directly in the repository, so the entire pipeline — clean multi-grain CSVs, SQL audit, standalone HTML dashboard, interactive Streamlit terminal, automated tests, and executed EDA — can be reproduced from scratch in under a minute:

```bash
# 1. Clone the repository
git clone https://github.com/ivanpena-data/apple-financial-analysis.git
cd apple-financial-analysis

# 2. Install Python dependencies (Python 3.10+ recommended; verified on Python 3.13)
pip install -r requirements.txt

# 3. Run the deterministic ETL & multi-grain data cleaning pipeline
python src/data_cleaning.py

# 4. Execute and verify all 15 ANSI SQL analytical & audit queries
python src/run_sql_analysis.py

# 5. Build the standalone interactive Plotly HTML executive dashboard
python src/build_dashboard.py

# 6. Launch the 6-tab interactive Streamlit financial terminal
streamlit run app/dashboard.py

# 7. Run the automated pytest verification suite (12 checks incl. Streamlit AppTest)
pytest -v

# 8. Open the executed Exploratory Data Analysis notebook
jupyter notebook notebooks/EDA_Apple.ipynb
```

---

## Workflow Transparency — Human-Directed, AI-Assisted Development

In the spirit of full transparency and modern **Human-in-the-Loop (HITL)** analytics practices, this repository was built through a **human-directed, AI-assisted workflow**:

- **Human Direction & Domain Framing (Iván Peña):** Problem definition, Kaggle dataset selection, core business questions (segment mix shift, fiscal seasonality, and revenue-to-price relationships), initial exploratory notebook prototype, repository organization, and final portfolio review.
- **AI-Assisted Engineering & Automation:** AI coding and multi-agent workflows were orchestrated under human supervision to implement and accelerate the modular Python package (`src/apple_analytics/`), deterministic ETL pipeline (`src/data_cleaning.py`), formal statistical hypothesis tests (`scipy.stats`), ANSI SQL verification suite (`src/run_sql_analysis.py`), interactive `Plotly` / `Streamlit` & standalone HTML dashboards (`app/dashboard.py`, `src/build_dashboard.py`), dark-slate executive chart styling, and automated `pytest` test suite.
- **Verification Standard:** Rather than trusting AI outputs blindly, every script is deterministic and backed by automated checks (`$0.00` 10-K segment reconciliation, `15/15` SQL query execution tests, `12/12` `pytest` checks including Streamlit `AppTest`, and cross-artifact numerical parity). As I continue advancing my hands-on Python and SQL training, I use this project both as a transparent showcase of **AI-augmented analytics orchestration** and as a structured study reference.

---

## Author & Contact

**Iván Esteban Peña Roldán**

- **GitHub:** [github.com/ivanpena-data](https://github.com/ivanpena-data)
- **LinkedIn:** [linkedin.com/in/iván-peña](https://www.linkedin.com/in/iv%C3%A1n-pe%C3%B1a)
- **Email:** [investmentsandbusinessivan@gmail.com](mailto:investmentsandbusinessivan@gmail.com)

---

*Released under the [MIT License](LICENSE).*
