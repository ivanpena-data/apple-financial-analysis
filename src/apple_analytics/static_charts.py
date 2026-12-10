"""
Apple Inc. Financial Analysis (1980-2026) — Institutional 300-DPI Static Chart Suite.

Produces 7 cohesive dark-slate executive visualizations (Apple Keynote x Bloomberg
aesthetic) using centralized tokens from `apple_analytics.config` and verified
metrics from `apple_analytics.metrics`:

  00_executive_dashboard_overview.png     — Flagship 6-KPI + 2x2 Python Executive Overview
  01_stock_price_history_eras.png         — 45-Yr Log Price + Product Eras + Drawdowns
  02_revenue_by_segment_evolution.png     — FY18-FY25 Stacked Revenue & 100% Mix Shift
  03_services_transformation_cagr.png     — Indexed Segment Growth & 7-Yr CAGR Contribution
  04_fiscal_seasonality_market.png        — 180-Quarter Seasonality & Hypothesis Tests
  05_fundamental_vs_market_correlation.png — Revenue vs. Valuation & Multiple Expansion
  06_risk_volatility_technical_regimes.png — Decade Volatility Maturation & SMA-200 Regimes
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.dates as mdates
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
from scipy import stats

from apple_analytics.config import (
    APPLE_AMBER,
    APPLE_BLUE,
    APPLE_GREEN,
    APPLE_PURPLE,
    APPLE_RED,
    CARD_BG,
    CARD_BORDER,
    CHARTS_DIR,
    DATA_PROCESSED_DIR,
    GRID_DARK,
    MUTED_GRAY,
    RAW_CSV_PATH,
    SEGMENT_COLORS,
    SEGMENT_SPECS,
    SLATE_BG,
    TEXT_DARK_PRIMARY,
)
from apple_analytics.metrics import compute_all_metrics, load_processed_data

# High-contrast dark-mode text accents (readable on #0E1117 / #161B22)
BLUE_BRIGHT = "#409CFF"
GREEN_BRIGHT = "#30D158"
AMBER_BRIGHT = "#FFD60A"
PURPLE_BRIGHT = "#BF5AF2"
RED_BRIGHT = "#FF6961"
TEXT_SECONDARY = "#C7C7CC"


def apply_institutional_dark_style() -> None:
    """Apply the cohesive Apple Keynote x Bloomberg dark-slate Matplotlib rcParams."""
    plt.rcParams.update(
        {
            "figure.facecolor": SLATE_BG,
            "axes.facecolor": CARD_BG,
            "axes.edgecolor": CARD_BORDER,
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": GRID_DARK,
            "grid.linestyle": "-",
            "grid.linewidth": 0.7,
            "axes.axisbelow": True,
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial", "Helvetica"],
            "text.color": TEXT_DARK_PRIMARY,
            "axes.labelcolor": TEXT_SECONDARY,
            "xtick.color": MUTED_GRAY,
            "ytick.color": MUTED_GRAY,
            "xtick.labelsize": 9.8,
            "ytick.labelsize": 9.8,
            "axes.titlesize": 12.5,
            "axes.titleweight": "bold",
            "axes.titlecolor": TEXT_DARK_PRIMARY,
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "savefig.facecolor": SLATE_BG,
            "savefig.edgecolor": SLATE_BG,
            "legend.facecolor": CARD_BG,
            "legend.edgecolor": CARD_BORDER,
            "legend.labelcolor": TEXT_DARK_PRIMARY,
        }
    )


def _style_ax(ax: plt.Axes, hide_right: bool = True) -> None:
    """Apply crisp spine styling to a dark-slate Matplotlib axes."""
    ax.set_facecolor(CARD_BG)
    ax.spines["top"].set_visible(False)
    if hide_right:
        ax.spines["right"].set_visible(False)
    for spine in ("left", "bottom", "right"):
        if ax.spines[spine].get_visible():
            ax.spines[spine].set_color(CARD_BORDER)
            ax.spines[spine].set_linewidth(0.9)
    ax.tick_params(colors=MUTED_GRAY, length=4, width=0.8)


def _save_fig(fig: plt.Figure, save_path: Path | None) -> None:
    if save_path is not None:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=300, facecolor=SLATE_BG, edgecolor=SLATE_BG)


# ---------------------------------------------------------------------------
# CHART 00: FLAGSHIP EXECUTIVE DASHBOARD OVERVIEW (18 x 10.5 in, 300 DPI)
# ---------------------------------------------------------------------------
def plot_executive_dashboard_overview(
    daily: pd.DataFrame,
    annual: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Generate the flagship single-page Python Executive Dashboard hero visual."""
    apply_institutional_dark_style()

    mt = metrics["market_trajectory"]
    rs = metrics["revenue_segments"]
    da = metrics["dataset_audit"]
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)
    decade_df = pd.DataFrame(mt["decades"])

    fig = plt.figure(figsize=(18.0, 10.6), facecolor=SLATE_BG)
    gs = gridspec.GridSpec(
        3,
        2,
        figure=fig,
        height_ratios=[0.66, 1.38, 1.38],
        hspace=0.34,
        wspace=0.18,
        left=0.05,
        right=0.955,
        top=0.885,
        bottom=0.06,
    )

    # Header Banner
    fig.text(
        0.05,
        0.955,
        "APPLE INC. (AAPL) — 45-YEAR FINANCIAL & MARKET INTELLIGENCE (1980–2026)",
        fontsize=17.5,
        fontweight="bold",
        color=TEXT_DARK_PRIMARY,
        ha="left",
        va="top",
        parse_math=False,
    )
    fig.text(
        0.05,
        0.918,
        "100% Python · ANSI SQL · Plotly/Streamlit Architecture  |  $0.00 Official 10-K Segment Reconciliation Parity",
        fontsize=11.0,
        color=MUTED_GRAY,
        ha="left",
        va="top",
        parse_math=False,
    )
    # Subtle header accent rule
    header_line = plt.Line2D([0.05, 0.955], [0.896, 0.896], color=CARD_BORDER, linewidth=1.1, transform=fig.transFigure)
    fig.add_artist(header_line)

    # Row 0: 6 Sleek Rounded KPI Cards
    ax_kpi = fig.add_subplot(gs[0, :])
    ax_kpi.set_xlim(0, 1)
    ax_kpi.set_ylim(0, 1)
    ax_kpi.axis("off")

    srv_row = next(r for r in rs["segment_breakdown"] if r["Segment"] == "Services")
    kpi_cards = [
        ("FY2025 TOTAL REVENUE", f"${rs['fy2025_total_musd']/1e3:.1f}B", f"+${rs['total_dollar_growth_musd']/1e3:.1f}B vs. FY18", APPLE_BLUE),
        ("7-YR REVENUE CAGR", f"{rs['total_7yr_cagr_pct']:.2f}%", "FY2018–FY2025 (10-K)", BLUE_BRIGHT),
        ("SERVICES REVENUE (FY25)", f"${srv_row['FY2025 ($M)']/1e3:.1f}B", f"{srv_row['FY2025 Share (%)']:.1f}% Share · {srv_row['7-Yr CAGR (%)']:.2f}% CAGR", APPLE_GREEN),
        ("45.1-YR STOCK RETURN", f"{mt['wealth_multiple_end']:,.0f}x", f"{mt['cagr_ipo_to_end_pct']:.2f}% CAGR · {da['cumulative_split_multiplier']:.0f}x Splits", APPLE_AMBER),
        ("ALL-TIME HIGH CLOSE", f"${mt['ath_close_usd']:.2f}", f"Dec 2, 2025 · {mt['ath_multiple']:,.0f}x IPO", APPLE_PURPLE),
        ("10-K RECONCILIATION", f"${da['max_segment_reconciliation_diff_musd']:.2f}", "8/8 FYs · 1:N Fan-Out Audited", GREEN_BRIGHT),
    ]

    n_cards = len(kpi_cards)
    gap = 0.014
    card_w = (1.0 - gap * (n_cards - 1)) / n_cards
    for idx, (title, value, sub, accent) in enumerate(kpi_cards):
        x0 = idx * (card_w + gap)
        rect = FancyBboxPatch(
            (x0, 0.06),
            card_w,
            0.88,
            boxstyle="round,pad=0.008,rounding_size=0.025",
            facecolor=CARD_BG,
            edgecolor=CARD_BORDER,
            linewidth=1.1,
            transform=ax_kpi.transAxes,
            zorder=2,
        )
        ax_kpi.add_patch(rect)
        # Top color accent bar
        stripe = FancyBboxPatch(
            (x0 + 0.008, 0.89),
            card_w - 0.016,
            0.055,
            boxstyle="round,pad=0.0,rounding_size=0.01",
            facecolor=accent,
            edgecolor="none",
            transform=ax_kpi.transAxes,
            zorder=3,
        )
        ax_kpi.add_patch(stripe)
        cx = x0 + card_w / 2.0
        ax_kpi.text(
            cx, 0.74, title, ha="center", va="center", fontsize=8.4, fontweight="bold",
            color=MUTED_GRAY, transform=ax_kpi.transAxes, zorder=4, parse_math=False,
        )
        ax_kpi.text(
            cx, 0.45, value, ha="center", va="center", fontsize=20.0, fontweight="bold",
            color=TEXT_DARK_PRIMARY, transform=ax_kpi.transAxes, zorder=4, parse_math=False,
        )
        ax_kpi.text(
            cx, 0.19, sub, ha="center", va="center", fontsize=8.5, fontweight="bold",
            color=accent, transform=ax_kpi.transAxes, zorder=4, parse_math=False,
        )

    # Panel A (Row 1, Col 0): 45-Yr Log Price + SMA-200
    ax_a = fig.add_subplot(gs[1, 0])
    _style_ax(ax_a)
    ax_a.plot(daily["date"], daily["close"], color=BLUE_BRIGHT, linewidth=1.7, label="AAPL Adj. Close (Log)", zorder=3)
    ax_a.plot(daily["date"], daily["sma_200"], color=MUTED_GRAY, linewidth=1.1, linestyle="--", alpha=0.85, label="200-Day SMA", zorder=2)
    ax_a.fill_between(daily["date"], daily["close"], 0.025, color=APPLE_BLUE, alpha=0.11, zorder=1)
    ax_a.set_yscale("log")
    ax_a.set_ylim(0.025, 780)
    ax_a.set_xlim(pd.Timestamp("1980-06-01"), pd.Timestamp("2026-10-01"))
    ax_a.yaxis.set_major_formatter(mticker.FuncFormatter(lambda y, _: f"${y:,.2f}" if y < 1 else f"${y:,.0f}"))
    ax_a.xaxis.set_major_locator(mdates.YearLocator(10))
    ax_a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax_a.set_title("1. 45-Year Compounding Trajectory (1980–2026, Log Scale)", loc="left", pad=10)
    ax_a.set_ylabel("Adjusted Close (USD)", fontsize=9.8, fontweight="bold")

    hero_milestones = [
        ("1980-12-12", "IPO $0.10", (10, 26), "left", TEXT_DARK_PRIMARY),
        ("2007-06-29", "iPhone (2007)", (-34, 24), "center", TEXT_DARK_PRIMARY),
        ("2025-12-02", f"ATH ${mt['ath_close_usd']:.2f}", (-38, -30), "right", GREEN_BRIGHT),
    ]
    for dt_s, lbl, off, ha, col in hero_milestones:
        idx_m = (daily["date"] - pd.Timestamp(dt_s)).abs().idxmin()
        xp, yp = daily.loc[idx_m, "date"], daily.loc[idx_m, "close"]
        ax_a.scatter([xp], [yp], color=col, s=34, zorder=5, edgecolor=SLATE_BG, linewidth=0.9)
        ax_a.annotate(
            lbl, xy=(xp, yp), xytext=off, textcoords="offset points", ha=ha, va="center",
            fontsize=8.5, fontweight="bold", color=col,
            bbox=dict(boxstyle="round,pad=0.22", fc=SLATE_BG, ec=CARD_BORDER, lw=0.8),
            arrowprops=dict(arrowstyle="-", color=MUTED_GRAY, lw=0.85), zorder=6,
        )
    ax_a.legend(loc="lower right", frameon=True, fontsize=8.8)

    # Panel B (Row 1, Col 1): FY2018-FY2025 Stacked Annual Revenue ($B)
    ax_b = fig.add_subplot(gs[1, 1])
    _style_ax(ax_b)
    fy_labels = [f"FY{int(y)}" for y in rev["fiscal_year"]]
    xb = np.arange(len(fy_labels))
    bottom_b = np.zeros(len(rev))
    for seg_name, rcol, _ in SEGMENT_SPECS:
        vals_b = rev[rcol].to_numpy() / 1e3
        ax_b.bar(xb, vals_b, width=0.60, bottom=bottom_b, color=SEGMENT_COLORS[seg_name], edgecolor=CARD_BG, linewidth=0.9, label=seg_name, zorder=3)
        bottom_b += vals_b
    for i, row in rev.iterrows():
        tot_b = row["revenue_total_musd"] / 1e3
        ax_b.text(i, tot_b + 8, f"${tot_b:.1f}B", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=TEXT_DARK_PRIMARY)
    ax_b.set_title("2. Official 10-K Annual Revenue by Segment (FY2018–FY2025)", loc="left", pad=10)
    ax_b.set_xticks(xb)
    ax_b.set_xticklabels(fy_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax_b.set_ylabel("Annual Revenue (USD Billions)", fontsize=9.8, fontweight="bold")
    ax_b.set_ylim(0, 500)
    ax_b.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}B"))
    ax_b.legend(loc="upper left", ncol=5, frameon=True, fontsize=8.2, handlelength=1.1, columnspacing=1.0)

    # Panel C (Row 2, Col 0): Ecosystem Mix Shift (iPhone vs Services Share %)
    ax_c = fig.add_subplot(gs[2, 0])
    _style_ax(ax_c)
    s_iph = rev["share_iphone_pct"].to_numpy()
    s_srv = rev["share_services_pct"].to_numpy()
    ax_c.plot(xb, s_iph, color=BLUE_BRIGHT, linewidth=2.8, marker="o", markersize=6.5, label="iPhone Share (%)", zorder=4)
    ax_c.plot(xb, s_srv, color=GREEN_BRIGHT, linewidth=2.8, marker="o", markersize=6.5, label="Services Share (%)", zorder=4)
    ax_c.fill_between(xb, s_srv, s_iph, color=APPLE_BLUE, alpha=0.07, zorder=1)
    for i in (0, 3, 7):
        ax_c.text(i, s_iph[i] + 2.6, f"{s_iph[i]:.1f}%", ha="center", va="bottom", fontsize=8.9, fontweight="bold", color=BLUE_BRIGHT)
        ax_c.text(i, s_srv[i] - 3.0 if i == 0 else s_srv[i] + 2.6, f"{s_srv[i]:.1f}%", ha="center", va="top" if i == 0 else "bottom", fontsize=8.9, fontweight="bold", color=GREEN_BRIGHT)
    ax_c.text(
        0.5, 0.44,
        f"Services / iPhone Ratio More Than Doubled: {rs['services_to_iphone_fy2018']:.2f}x → {rs['services_to_iphone_fy2025']:.2f}x",
        transform=ax_c.transAxes, ha="center", va="center", fontsize=8.9, fontweight="bold", color=TEXT_DARK_PRIMARY,
        bbox=dict(boxstyle="round,pad=0.35", fc=SLATE_BG, ec=APPLE_GREEN, lw=0.95), zorder=5,
    )
    ax_c.set_title("3. Revenue Mix Transformation: iPhone De-Risking & Services Rise", loc="left", pad=10)
    ax_c.set_xticks(xb)
    ax_c.set_xticklabels(fy_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax_c.set_ylabel("Share of Total Revenue (%)", fontsize=9.8, fontweight="bold")
    ax_c.set_ylim(5, 74)
    ax_c.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax_c.legend(loc="upper right", frameon=True, fontsize=8.8)

    # Panel D (Row 2, Col 1): Decade Volatility Maturation & Sharpe Proxy
    ax_d = fig.add_subplot(gs[2, 1])
    _style_ax(ax_d, hide_right=False)
    xd = np.arange(len(decade_df))
    vols = decade_df["Ann. Volatility (%)"].to_numpy()
    sharpes = decade_df["Sharpe Proxy"].to_numpy()
    bar_cols = ["#484F58", "#484F58", "#484F58", APPLE_BLUE, APPLE_BLUE]
    ax_d.bar(xd, vols, width=0.52, color=bar_cols, edgecolor=CARD_BG, linewidth=0.9, label="Ann. Volatility (%)", zorder=3)
    for i, v in enumerate(vols):
        ax_d.text(i, v - 3.2, f"{v:.1f}%", ha="center", va="top", fontsize=9.0, fontweight="bold", color=TEXT_DARK_PRIMARY, zorder=5)
    ax_d.set_title("4. Multi-Decade Risk Maturation: Volatility Halved, Sharpe Doubled", loc="left", pad=10)
    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(decade_df["Decade"], fontweight="bold", color=TEXT_SECONDARY)
    ax_d.set_ylabel("Annualized Volatility (%)", fontsize=9.8, fontweight="bold", color=BLUE_BRIGHT)
    ax_d.set_ylim(0, 68)
    ax_d.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))

    ax_d2 = ax_d.twinx()
    ax_d2.grid(False)
    ax_d2.spines["top"].set_visible(False)
    ax_d2.spines["right"].set_color(CARD_BORDER)
    ax_d2.plot(xd, sharpes, color=APPLE_AMBER, linewidth=2.6, marker="o", markersize=7.5, markeredgecolor=SLATE_BG, markeredgewidth=1.1, label="Sharpe Proxy", zorder=6)
    for i, s in enumerate(sharpes):
        ax_d2.text(
            i, s + 0.085, f"{s:.2f}", ha="center", va="bottom", fontsize=8.9, fontweight="bold", color=AMBER_BRIGHT,
            bbox=dict(boxstyle="round,pad=0.16", fc=SLATE_BG, ec=APPLE_AMBER, lw=0.75), zorder=7,
        )
    ax_d2.set_ylabel("Sharpe Proxy (Return / Vol)", fontsize=9.8, fontweight="bold", color=AMBER_BRIGHT)
    ax_d2.set_ylim(0, 1.38)
    ax_d2.tick_params(colors=AMBER_BRIGHT, length=4, width=0.8)

    h1, l1 = ax_d.get_legend_handles_labels()
    h2, l2 = ax_d2.get_legend_handles_labels()
    ax_d.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, fontsize=8.5)

    # Footer
    fig.text(
        0.05,
        0.015,
        "Source: Normalized Apple Market & 10-K Segment Tables (11,370 trading days, Dec 1980 – Jan 2026; FY2018–FY2025 official 10-K revenues). Built with Python 3.13 & apple_analytics.",
        fontsize=8.6,
        color=MUTED_GRAY,
        parse_math=False,
    )

    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# CHART 01: 45-YEAR STOCK PRICE HISTORY (LOG SCALE) + ERAS + DRAWDOWNS
# ---------------------------------------------------------------------------
def plot_stock_price_history_eras(
    daily: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Plot 45-year log-scale adjusted closing price, product eras, and drawdowns."""
    apply_institutional_dark_style()
    mt = metrics["market_trajectory"]
    da = metrics["dataset_audit"]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(14.5, 8.8), sharex=True, facecolor=SLATE_BG,
        gridspec_kw={"height_ratios": [2.35, 1.0], "hspace": 0.12},
    )
    _style_ax(ax1)
    _style_ax(ax2)

    # Top Panel
    ax1.plot(daily["date"], daily["close"], color=BLUE_BRIGHT, linewidth=1.75, label="AAPL Adjusted Close (Log Scale)", zorder=3)
    ax1.plot(daily["date"], daily["sma_200"], color=MUTED_GRAY, linewidth=1.15, linestyle="--", alpha=0.85, label="200-Day SMA", zorder=2)
    ax1.fill_between(daily["date"], daily["close"], 0.022, color=APPLE_BLUE, alpha=0.09, zorder=1)
    ax1.set_yscale("log")
    ax1.set_ylim(0.022, 1150)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda y, _: f"${y:,.2f}" if y < 1 else f"${y:,.0f}"))
    ax1.set_ylabel("Adjusted Price (USD, Log Scale)", fontsize=10.5, fontweight="bold")

    # Subtle dark era bands
    ax1.axvspan(pd.Timestamp("1980-12-12"), pd.Timestamp("1997-07-09"), color="#FFFFFF", alpha=0.025, zorder=0)
    ax1.axvspan(pd.Timestamp("2007-06-29"), pd.Timestamp("2015-04-24"), color=APPLE_BLUE, alpha=0.055, zorder=0)
    ax1.axvspan(pd.Timestamp("2020-11-10"), pd.Timestamp("2026-01-23"), color=APPLE_GREEN, alpha=0.055, zorder=0)

    era_labels = [
        ("1988-10-01", "PC Pioneer & 1990s Struggle"),
        ("2002-04-01", "Jobs & iPod"),
        ("2011-06-01", "iPhone Era"),
        ("2018-01-01", "Services Pivot"),
        ("2023-06-01", "Silicon & AI"),
    ]
    for dt_str, txt in era_labels:
        ax1.text(pd.Timestamp(dt_str), 880, txt, ha="center", va="top", fontsize=9.0, fontweight="bold", color=TEXT_SECONDARY)

    milestones = [
        ("1980-12-12", "IPO\n$0.10", (12, 34), "left"),
        ("1997-07-09", "Jobs Returns\n(1997)", (-18, -38), "center"),
        ("2001-10-23", "iPod\n(2001)", (18, -36), "left"),
        ("2007-06-29", "iPhone\n(2007)", (-34, 30), "center"),
        ("2015-04-24", "Apple Watch &\nServices Push", (-12, -44), "center"),
        ("2020-11-10", "Apple Silicon\nM1 (2020)", (-56, 22), "center"),
        ("2025-12-02", f"ATH ${mt['ath_close_usd']:.2f}\n(Dec 2025)", (-42, -42), "right"),
    ]
    for dt_str, label, offset, ha in milestones:
        idx = (daily["date"] - pd.Timestamp(dt_str)).abs().idxmin()
        x_pt, y_pt = daily.loc[idx, "date"], daily.loc[idx, "close"]
        is_ath = "ATH" in label
        color_pt = GREEN_BRIGHT if is_ath else TEXT_DARK_PRIMARY
        ax1.scatter([x_pt], [y_pt], color=color_pt, s=38, zorder=5, edgecolor=SLATE_BG, linewidth=1.0)
        ax1.annotate(
            label,
            xy=(x_pt, y_pt),
            xytext=offset,
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color=GREEN_BRIGHT if is_ath else TEXT_DARK_PRIMARY,
            bbox=dict(boxstyle="round,pad=0.26", fc=SLATE_BG, ec=GREEN_BRIGHT if is_ath else CARD_BORDER, alpha=0.95, lw=0.85),
            arrowprops=dict(arrowstyle="-", color=MUTED_GRAY, lw=0.9, shrinkA=2, shrinkB=4),
            zorder=6,
        )

    kpi_text = (
        f"45.1-Year Wealth Creation\n"
        f"• IPO → End: {mt['wealth_multiple_end']:,.0f}x ({mt['cagr_ipo_to_end_pct']:.2f}% CAGR)\n"
        f"• Peak ATH: ${mt['ath_close_usd']:.2f} ({mt['ath_multiple']:,.0f}x)\n"
        f"• Cumulative Splits: {da['cumulative_split_multiplier']:.0f}x ({da['stock_splits_count']} splits)"
    )
    ax1.text(
        0.015, 0.77, kpi_text,
        transform=ax1.transAxes, fontsize=9.2, va="top", ha="left", color=TEXT_DARK_PRIMARY,
        bbox=dict(boxstyle="round,pad=0.52", fc=SLATE_BG, ec=APPLE_BLUE, lw=1.15, alpha=0.96),
        zorder=7, parse_math=False,
    )
    ax1.legend(loc="lower right", frameon=True, fontsize=9.4)

    # Bottom Panel: Drawdowns
    ax2.fill_between(daily["date"], daily["drawdown_pct"], 0, color=APPLE_RED, alpha=0.25, zorder=2)
    ax2.plot(daily["date"], daily["drawdown_pct"], color=APPLE_RED, linewidth=1.1, zorder=3)
    ax2.axhline(0, color=TEXT_SECONDARY, linewidth=0.8, alpha=0.7)
    ax2.set_ylim(-96, 6)
    ax2.set_ylabel("Drawdown (%)", fontsize=10.5, fontweight="bold")
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))

    dd_callouts = [
        ("1997-12-23", "1990s Trough\n-81.2%", (-32, -8), "right"),
        ("2003-04-17", "Dot-Com Bust\n-81.8%", (16, -2), "left"),
        ("2009-01-20", "2008 GFC\n-60.9%", (14, -12), "left"),
        ("2020-03-23", "COVID\n-31.4%", (-14, -28), "center"),
        ("2025-04-08", "2025\n-33.4%", (-18, -28), "right"),
    ]
    for dt_str, txt, offset, ha in dd_callouts:
        idx = (daily["date"] - pd.Timestamp(dt_str)).abs().idxmin()
        x_pt, y_pt = daily.loc[idx, "date"], daily.loc[idx, "drawdown_pct"]
        ax2.scatter([x_pt], [y_pt], color=RED_BRIGHT, s=26, zorder=5)
        ax2.annotate(
            txt, xy=(x_pt, y_pt), xytext=offset, textcoords="offset points",
            ha=ha, va="center", fontsize=8.4, fontweight="bold", color=RED_BRIGHT,
            arrowprops=dict(arrowstyle="-", color=RED_BRIGHT, lw=0.85, alpha=0.85),
            zorder=6,
        )

    ax2.xaxis.set_major_locator(mdates.YearLocator(5))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_xlim(pd.Timestamp("1980-06-01"), pd.Timestamp("2026-08-01"))

    fig.suptitle(
        "Apple Inc. (AAPL): 45-Year Compounding Trajectory & Historical Drawdowns (1980–2026)",
        fontsize=15, fontweight="bold", y=0.972, color=TEXT_DARK_PRIMARY,
    )
    fig.text(
        0.5, 0.930,
        "Split- and dividend-adjusted daily closing price (log scale) across strategic product eras, paired with peak-to-trough drawdowns",
        ha="center", fontsize=10.3, color=MUTED_GRAY, parse_math=False,
    )
    fig.text(
        0.015, 0.012,
        f"Source: Processed Apple Daily Market Dataset (aapl_daily_clean.csv, n = {da['daily_rows']:,} trading days, Dec 12, 1980 – Jan 23, 2026).",
        fontsize=8.5, color=MUTED_GRAY, parse_math=False,
    )

    fig.subplots_adjust(left=0.075, right=0.97, top=0.895, bottom=0.075)
    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# CHART 02: ANNUAL REVENUE BY SEGMENT ($B) & 100% REVENUE MIX SHIFT
# ---------------------------------------------------------------------------
def plot_revenue_by_segment_evolution(
    annual: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Plot stacked FY2018-FY2025 revenue ($B + YoY%) and 100% mix share evolution."""
    apply_institutional_dark_style()
    rs = metrics["revenue_segments"]
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.8), facecolor=SLATE_BG, gridspec_kw={"wspace": 0.19})
    _style_ax(ax1)
    _style_ax(ax2)

    fy_labels = [f"FY{int(y)}" for y in rev["fiscal_year"]]
    x = np.arange(len(fy_labels))
    width = 0.62

    # Left Panel: Stacked Annual Revenue ($B)
    bottom_b = np.zeros(len(rev))
    for seg_name, rcol, _ in SEGMENT_SPECS:
        vals_b = rev[rcol].to_numpy() / 1e3
        ax1.bar(x, vals_b, width=width, bottom=bottom_b, color=SEGMENT_COLORS[seg_name], edgecolor=CARD_BG, linewidth=0.9, label=seg_name, zorder=3)
        bottom_b += vals_b

    for i, row in rev.iterrows():
        tot_b = row["revenue_total_musd"] / 1e3
        yoy = row["revenue_total_yoy_pct"]
        ax1.text(i, tot_b + 7, f"${tot_b:.1f}B", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=TEXT_DARK_PRIMARY)
        if pd.notna(yoy):
            yoy_col = GREEN_BRIGHT if yoy >= 0 else RED_BRIGHT
            ax1.text(i, tot_b + 25, f"{yoy:+.1f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=yoy_col)

    ax1.set_title("Annual Revenue Scale & YoY Growth ($B)", pad=12)
    ax1.set_xticks(x)
    ax1.set_xticklabels(fy_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax1.set_ylabel("Annual Revenue (USD Billions)", fontsize=10.3, fontweight="bold")
    ax1.set_ylim(0, 488)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}B"))

    # Right Panel: 100% Stacked Revenue Mix Share
    bottom_pct = np.zeros(len(rev))
    for seg_name, _, scol in SEGMENT_SPECS:
        vals_p = rev[scol].to_numpy()
        ax2.bar(x, vals_p, width=width, bottom=bottom_pct, color=SEGMENT_COLORS[seg_name], edgecolor=CARD_BG, linewidth=0.9, zorder=3)
        for i, vp in enumerate(vals_p):
            if seg_name in ("iPhone", "Services"):
                ax2.text(i, bottom_pct[i] + vp / 2.0, f"{vp:.1f}%", ha="center", va="center", fontsize=8.6, fontweight="bold", color=TEXT_DARK_PRIMARY)
            elif vp >= 8.5 and i in (0, 3, 7):
                txt_col = SLATE_BG if seg_name == "Wearables" else TEXT_DARK_PRIMARY
                ax2.text(i, bottom_pct[i] + vp / 2.0, f"{vp:.1f}%", ha="center", va="center", fontsize=7.9, fontweight="bold", color=txt_col)
        bottom_pct += vals_p

    ax2.set_title("Revenue Mix Shift: iPhone vs. Services Diversification", pad=12)
    ax2.set_xticks(x)
    ax2.set_xticklabels(fy_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax2.set_ylabel("Share of Total Revenue (%)", fontsize=10.3, fontweight="bold")
    ax2.set_ylim(0, 115)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))

    ax2.text(
        0.5, 0.942,
        "iPhone: 62.1% → 50.4% (-11.7 pp)  |  Services: 15.0% → 26.2% (+11.3 pp)  |  Services/iPhone: 0.24x → 0.52x",
        transform=ax2.transAxes, ha="center", va="center", fontsize=8.4, fontweight="bold", color=TEXT_DARK_PRIMARY,
        bbox=dict(boxstyle="round,pad=0.35", fc=SLATE_BG, ec=CARD_BORDER, lw=0.9), parse_math=False,
    )

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.892), ncol=5, frameon=False, fontsize=10.0, handlelength=1.4, columnspacing=1.8)

    fig.suptitle("Apple Product Segment Evolution & Ecosystem Mix Shift (FY2018–FY2025)", fontsize=15, fontweight="bold", y=0.972, color=TEXT_DARK_PRIMARY)
    fig.text(
        0.5, 0.922,
        f"Reconciled official 10-K annual grain ($0.00 segment sum diff): Total revenue grew +${rs['total_dollar_growth_musd']/1e3:.1f}B (+{rs['total_pct_growth']:.1f}%, {rs['total_7yr_cagr_pct']:.2f}% CAGR)",
        ha="center", fontsize=10.2, color=MUTED_GRAY, parse_math=False,
    )
    fig.text(
        0.015, 0.015,
        "Source: Processed Apple Annual 10-K Dataset (aapl_annual_clean.csv, FY2018–FY2025). Wearables = Wearables, Home & Accessories.",
        fontsize=8.5, color=MUTED_GRAY, parse_math=False,
    )

    fig.subplots_adjust(left=0.065, right=0.975, top=0.805, bottom=0.105)
    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# CHART 03: SERVICES TRANSFORMATION — INDEXED GROWTH & 7-YR CAGR CONTRIBUTION
# ---------------------------------------------------------------------------
def plot_services_transformation_cagr(
    annual: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Plot indexed segment expansion (FY2018=100) and 7-year CAGR / dollar growth share."""
    apply_institutional_dark_style()
    rs = metrics["revenue_segments"]
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)
    seg_summary_df = pd.DataFrame(rs["segment_breakdown"])
    tot_cagr = rs["total_7yr_cagr_pct"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.6), facecolor=SLATE_BG, gridspec_kw={"width_ratios": [1.14, 1.0], "wspace": 0.21})
    _style_ax(ax1)
    _style_ax(ax2)

    years_x = rev["fiscal_year"].to_numpy()
    tot_idx = (rev["revenue_total_musd"] / rev["revenue_total_musd"].iloc[0]) * 100.0
    ax1.plot(years_x, tot_idx, color=TEXT_DARK_PRIMARY, linestyle="--", linewidth=2.0, marker="s", markersize=4.5, label="Total Revenue", zorder=3)

    label_color_map = {
        "iPhone": BLUE_BRIGHT,
        "Services": GREEN_BRIGHT,
        "Wearables": APPLE_AMBER,
        "Mac": PURPLE_BRIGHT,
        "iPad": RED_BRIGHT,
        "Total": TEXT_DARK_PRIMARY,
    }

    end_labels_info = []
    for seg_name, rcol, _ in SEGMENT_SPECS:
        idx_series = (rev[rcol] / rev[rcol].iloc[0]) * 100.0
        lw = 2.8 if seg_name in ("Services", "iPhone") else 2.1
        ax1.plot(years_x, idx_series, color=SEGMENT_COLORS[seg_name], linewidth=lw, marker="o", markersize=5.2, label=seg_name, zorder=4 if seg_name == "Services" else 3)
        end_labels_info.append((seg_name, float(idx_series.iloc[-1]), label_color_map[seg_name]))

    end_labels_info.append(("Total", float(tot_idx.iloc[-1]), TEXT_DARK_PRIMARY))
    end_labels_info.sort(key=lambda t: t[1])

    placed_y: list[float] = []
    min_gap = 14.0
    for name, val, col in end_labels_info:
        y_pos = val
        for prev_y in placed_y:
            if abs(y_pos - prev_y) < min_gap:
                y_pos = prev_y + min_gap
        placed_y.append(y_pos)
        pct_gain = val - 100.0
        ax1.text(2025.16, y_pos, f"{name}: {val:.0f} ({pct_gain:+.0f}%)", va="center", ha="left", fontsize=9.1, fontweight="bold", color=col)

    ax1.axhline(100, color=MUTED_GRAY, linestyle=":", linewidth=1.0, alpha=0.8)
    ax1.set_title("Indexed Segment Growth (FY2018 = 100)", pad=12)
    ax1.set_xticks(years_x)
    ax1.set_xticklabels([f"FY{int(y)}" for y in years_x], fontweight="bold", color=TEXT_SECONDARY)
    ax1.set_xlim(2017.7, 2027.45)
    ax1.set_ylim(80, 298)
    ax1.set_ylabel("Revenue Index (FY2018 = 100)", fontsize=10.3, fontweight="bold")

    # Right Panel: Horizontal 7-Yr CAGR & Dollar Growth Contribution
    seg_sorted = seg_summary_df.sort_values("7-Yr CAGR (%)", ascending=True).reset_index(drop=True)
    y_pos = np.arange(len(seg_sorted))
    bar_colors = [SEGMENT_COLORS[s] for s in seg_sorted["Segment"]]

    ax2.barh(y_pos, seg_sorted["7-Yr CAGR (%)"], height=0.58, color=bar_colors, edgecolor=CARD_BG, linewidth=0.9, zorder=3)
    ax2.axvline(tot_cagr, color=TEXT_SECONDARY, linestyle="--", linewidth=1.3, alpha=0.85, zorder=2)
    ax2.text(
        tot_cagr + 0.35, 4.58, f"Total Apple CAGR: {tot_cagr:.2f}%",
        fontsize=8.8, fontweight="bold", color=TEXT_DARK_PRIMARY, va="center", ha="left",
        bbox=dict(boxstyle="round,pad=0.25", fc=SLATE_BG, ec=CARD_BORDER, lw=0.85), zorder=6,
    )

    for i, row in seg_sorted.iterrows():
        cagr_val = row["7-Yr CAGR (%)"]
        add_b = row["7-Yr Growth ($M)"] / 1e3
        contrib = row["Share of Total Growth (%)"]
        ax2.text(
            cagr_val + 0.42, i,
            f"{cagr_val:.2f}%  |  +${add_b:.1f}B ({contrib:.1f}% of growth)",
            va="center", ha="left", fontsize=9.0, fontweight="bold", color=TEXT_DARK_PRIMARY,
            bbox=dict(boxstyle="square,pad=0.14", fc=CARD_BG, ec="none", alpha=0.92),
            zorder=5, parse_math=False,
        )

    ax2.set_title("7-Year CAGR & Dollar Growth Contribution (FY18–FY25)", pad=12)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(seg_sorted["Segment"], fontsize=10.5, fontweight="bold", color=TEXT_DARK_PRIMARY)
    ax2.set_xlabel("7-Year Compound Annual Growth Rate (CAGR, %)", fontsize=10.3, fontweight="bold")
    ax2.set_xlim(0, 31.5)
    ax2.set_ylim(-0.55, 4.95)
    ax2.xaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))

    fig.suptitle("The Services Engine: Indexed Expansion, 7-Year CAGRs & Dollar Growth Share", fontsize=15, fontweight="bold", y=0.972, color=TEXT_DARK_PRIMARY)
    fig.text(
        0.5, 0.923,
        "Services compounded at 15.53% annually (+$69.4B), generating 46.1% of Apple's entire 7-year top-line expansion",
        ha="center", fontsize=10.2, color=MUTED_GRAY, parse_math=False,
    )
    fig.text(
        0.015, 0.015,
        f"Source: Processed Apple Annual 10-K Dataset (aapl_annual_clean.csv, FY2018–FY2025). Total 7-year incremental revenue = +${rs['total_dollar_growth_musd']/1e3:.1f}B.",
        fontsize=8.5, color=MUTED_GRAY, parse_math=False,
    )

    fig.subplots_adjust(left=0.065, right=0.975, top=0.855, bottom=0.11)
    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# CHART 04: FISCAL QUARTER SEASONALITY ACROSS 180 COMPLETE QUARTERS
# ---------------------------------------------------------------------------
def plot_fiscal_seasonality_market(
    quarterly: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Plot Q1-Q4 return distributions and win rate vs. annualized volatility."""
    apply_institutional_dark_style()
    seas = metrics["seasonality"]
    season_df = pd.DataFrame(seas["by_quarter"])
    qc = quarterly[quarterly["is_complete_quarter"] == 1].copy()

    q_order = ["Q1", "Q2", "Q3", "Q4"]
    q_tick_labels = ["Q1\n(Oct–Dec)", "Q2\n(Jan–Mar)", "Q3\n(Apr–Jun)", "Q4\n(Jul–Sep)"]
    groups = [qc.loc[qc["fiscal_quarter"] == q, "qtr_return_pct"].dropna().to_numpy() for q in q_order]
    q_colors = [APPLE_GREEN, APPLE_BLUE, APPLE_PURPLE, APPLE_AMBER]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.7), facecolor=SLATE_BG, gridspec_kw={"wspace": 0.24})
    _style_ax(ax1)
    _style_ax(ax2, hide_right=False)

    x_pos = np.arange(len(q_order))

    # Left Panel: Boxplot + Jittered Individual Quarters + Mean Diamonds
    bp = ax1.boxplot(
        groups, positions=x_pos, widths=0.46, patch_artist=True, showfliers=False,
        medianprops=dict(color=TEXT_DARK_PRIMARY, linewidth=2.2),
        whiskerprops=dict(color=TEXT_SECONDARY, linewidth=1.2),
        capprops=dict(color=TEXT_SECONDARY, linewidth=1.2),
        boxprops=dict(linewidth=1.1, edgecolor=TEXT_SECONDARY),
        zorder=3,
    )
    for patch, col in zip(bp["boxes"], q_colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.32)

    rng = np.random.default_rng(42)
    for i, (vals, col) in enumerate(zip(groups, q_colors)):
        jitter = rng.uniform(-0.14, 0.14, size=len(vals))
        ax1.scatter(np.full(len(vals), i) + jitter, vals, color=col, alpha=0.58, s=22, edgecolor="none", zorder=2)

    means = [float(np.mean(g)) for g in groups]
    medians = [float(np.median(g)) for g in groups]
    ax1.scatter(x_pos, means, marker="D", s=68, color=TEXT_DARK_PRIMARY, edgecolor=SLATE_BG, linewidth=1.1, zorder=5, label="Mean Return")

    for i, (m_val, med_val) in enumerate(zip(means, medians)):
        ax1.text(
            i, 94, f"Mean: {m_val:+.1f}%\nMed: {med_val:+.1f}%",
            ha="center", va="top", fontsize=8.8, fontweight="bold", color=TEXT_DARK_PRIMARY,
            bbox=dict(boxstyle="round,pad=0.30", fc=SLATE_BG, ec=CARD_BORDER, lw=0.85), zorder=6,
        )

    ax1.axhline(0, color=TEXT_SECONDARY, linestyle="--", linewidth=1.0, alpha=0.65)
    ax1.set_title("Quarterly Return Distribution (Q1–Q4, n = 45 each)", pad=12)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(q_tick_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax1.set_ylabel("Quarterly Stock Return (%)", fontsize=10.3, fontweight="bold")
    ax1.set_ylim(-68, 104)
    ax1.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax1.legend(loc="lower right", frameon=True, fontsize=9.0)

    # Right Panel: Separated vertical bands — Win Rate bars + Volatility line cleanly above
    win_rates = season_df["Win Rate (%)"].to_numpy()
    vol_means = season_df["Mean Ann. Volatility (%)"].to_numpy()

    bar_colors_wr = [APPLE_GREEN if w == win_rates.max() else APPLE_BLUE for w in win_rates]
    ax2.bar(x_pos, win_rates, width=0.52, color=bar_colors_wr, alpha=0.90, edgecolor=CARD_BG, linewidth=0.9, label="Win Rate (% Positive Quarters)", zorder=3)
    ax2.axhline(50, color=MUTED_GRAY, linestyle="--", linewidth=1.1, zorder=2)
    ax2.text(
        1.5, 51.6, "50% Breakeven", ha="center", va="bottom", fontsize=8.4, color=TEXT_SECONDARY, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.20", fc=CARD_BG, ec="none", alpha=0.95), zorder=4,
    )

    for i, wr in enumerate(win_rates):
        ax2.text(i, wr - 4.5, f"{wr:.1f}%", ha="center", va="top", fontsize=9.8, fontweight="bold", color=TEXT_DARK_PRIMARY, zorder=5)

    ax2.set_title("Win Rate vs. Mean Annualized Volatility by Quarter", pad=12)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(q_tick_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax2.set_ylabel("Win Rate — % Positive Quarters", fontsize=10.3, fontweight="bold", color=BLUE_BRIGHT)
    ax2.set_ylim(0, 118)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))

    ax2_twin = ax2.twinx()
    ax2_twin.grid(False)
    ax2_twin.spines["top"].set_visible(False)
    ax2_twin.spines["right"].set_color(CARD_BORDER)
    ax2_twin.plot(
        x_pos, vol_means, color=APPLE_AMBER, linewidth=2.6, marker="o",
        markersize=8, markeredgecolor=SLATE_BG, markeredgewidth=1.2, label="Mean Ann. Volatility (%)", zorder=6,
    )
    for i, vm in enumerate(vol_means):
        ax2_twin.text(
            i, vm + 2.6, f"{vm:.1f}%", ha="center", va="bottom", fontsize=9.1, fontweight="bold", color=AMBER_BRIGHT,
            bbox=dict(boxstyle="round,pad=0.18", fc=SLATE_BG, ec=APPLE_AMBER, lw=0.8), zorder=7,
        )
    ax2_twin.set_ylabel("Mean Annualized Volatility (%)", fontsize=10.3, fontweight="bold", color=AMBER_BRIGHT)
    ax2_twin.set_ylim(0, 56)
    ax2_twin.set_yticks([10, 20, 30, 40, 50])
    ax2_twin.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax2_twin.tick_params(colors=AMBER_BRIGHT, length=4, width=0.8)

    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper center", ncol=2, frameon=True, fontsize=8.4)

    kw = seas["kruskal_wallis_return"]
    anv = seas["anova_return"]
    fig.suptitle(
        f"Fiscal Quarter Market Seasonality Across {seas['complete_quarters_count']} Complete Quarters ({seas['period_start']} – {seas['period_end']})",
        fontsize=15, fontweight="bold", y=0.972, color=TEXT_DARK_PRIMARY,
    )
    fig.text(
        0.5, 0.922,
        f"Q1 (Holiday) leads descriptively (+11.5% mean, 71.1% win rate), but dispersion is high — Kruskal-Wallis H = {kw['H']:.2f} (p = {kw['p_value']:.3f}) | ANOVA F = {anv['F']:.2f} (p = {anv['p_value']:.3f}): Not Significant",
        ha="center", fontsize=9.7, color=MUTED_GRAY, parse_math=False,
    )
    fig.text(
        0.015, 0.015,
        "Source: Processed Apple Quarterly Dataset (aapl_quarterly_clean.csv, is_complete_quarter = 1; excludes partial FY1981-Q1 [13d] & FY2026-Q2 [15d]).",
        fontsize=8.5, color=MUTED_GRAY, parse_math=False,
    )

    fig.subplots_adjust(left=0.065, right=0.935, top=0.855, bottom=0.125)
    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# CHART 05: FUNDAMENTALS VS. MARKET VALUATION (OLS + MULTIPLE EXPANSION)
# ---------------------------------------------------------------------------
def plot_fundamental_vs_market_correlation(
    annual: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Plot annual revenue vs. FY-end close OLS scatter and return vs. rev growth bars."""
    apply_institutional_dark_style()
    fm = metrics["fundamental_vs_market"]
    corr_df = pd.DataFrame(fm["correlations"])
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.7), facecolor=SLATE_BG, gridspec_kw={"wspace": 0.21})
    _style_ax(ax1)
    _style_ax(ax2)

    # Left Panel: Annual Revenue ($B) vs FY-End Close ($) with OLS + 95% CI
    x_rev_b = rev["revenue_total_musd"].to_numpy() / 1e3
    y_close = rev["close_end"].to_numpy()

    slope, intercept, r_val, _, _ = stats.linregress(x_rev_b, y_close)
    x_grid = np.linspace(x_rev_b.min() - 12, x_rev_b.max() + 12, 100)
    y_hat = intercept + slope * x_grid

    n_pts = len(x_rev_b)
    t_crit = stats.t.ppf(0.975, df=n_pts - 2)
    resid = y_close - (intercept + slope * x_rev_b)
    s_err = np.sqrt(np.sum(resid**2) / (n_pts - 2))
    ci = t_crit * s_err * np.sqrt(1.0 / n_pts + (x_grid - x_rev_b.mean()) ** 2 / np.sum((x_rev_b - x_rev_b.mean()) ** 2))

    ax1.fill_between(x_grid, y_hat - ci, y_hat + ci, color=APPLE_BLUE, alpha=0.18, label="95% Confidence Band", zorder=1)
    ax1.plot(x_grid, y_hat, color=BLUE_BRIGHT, linewidth=2.1, linestyle="--", label=f"OLS Trend ($R^2 = {r_val**2:.2f}$)", zorder=2)
    ax1.scatter(x_rev_b, y_close, s=95, color=TEXT_DARK_PRIMARY, edgecolor=APPLE_BLUE, linewidth=1.6, zorder=4)

    fy_offsets = {
        2018: (14, -14),
        2019: (-16, 14),
        2020: (-10, 14),
        2021: (-14, -16),
        2022: (12, -14),
        2023: (20, -10),
        2024: (-16, 13),
        2025: (-14, -18),
    }
    for _, row in rev.iterrows():
        fy = int(row["fiscal_year"])
        dx, dy = fy_offsets[fy]
        ax1.annotate(
            f"FY{str(fy)[2:]}",
            xy=(row["revenue_total_musd"] / 1e3, row["close_end"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=9.2,
            fontweight="bold",
            color=TEXT_DARK_PRIMARY,
            ha="center",
            va="center",
            zorder=5,
        )

    pr_tot, pp_tot = corr_df.loc[0, "Pearson r"], corr_df.loc[0, "Pearson p-value"]
    sr_tot = corr_df.loc[0, "Spearman rho"]
    pr_srv, sr_srv = corr_df.loc[2, "Pearson r"], corr_df.loc[2, "Spearman rho"]
    pr_iph = corr_df.loc[3, "Pearson r"]

    stat_box = (
        f"Level Correlations vs. FY-End Close (n = 8)\n"
        f"• Services Rev:  r = {pr_srv:.3f}, ρ = {sr_srv:.3f}\n"
        f"• Total Rev:     r = {pr_tot:.3f}, ρ = {sr_tot:.3f} (p = {pp_tot:.4f})\n"
        f"• iPhone Rev:    r = {pr_iph:.3f}\n"
        f"Note: Small sample (n = 8); shared trend inflates level r."
    )
    ax1.text(
        0.03, 0.96, stat_box, transform=ax1.transAxes, va="top", ha="left", fontsize=8.6, color=TEXT_DARK_PRIMARY,
        bbox=dict(boxstyle="round,pad=0.45", fc=SLATE_BG, ec=APPLE_BLUE, lw=1.05, alpha=0.96), zorder=6, parse_math=False,
    )

    ax1.set_title("Annual Revenue vs. FY-End Stock Price (FY2018–FY2025)", pad=12)
    ax1.set_xlabel("Official 10-K Annual Total Revenue (USD Billions)", fontsize=10.3, fontweight="bold")
    ax1.set_ylabel("FY-End Adjusted Close Price (USD)", fontsize=10.3, fontweight="bold")
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}B"))
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax1.set_xlim(245, 435)
    ax1.set_ylim(0, 315)
    ax1.legend(loc="lower right", frameon=True, fontsize=9.0)

    # Right Panel: Stock Return vs Revenue YoY Growth (Multiple Expansion)
    rev_yoy = rev.dropna(subset=["revenue_total_yoy_pct"]).reset_index(drop=True)
    x2 = np.arange(len(rev_yoy))
    w = 0.36

    ax2.bar(x2 - w / 2, rev_yoy["annual_return_pct"], width=w, color=APPLE_BLUE, edgecolor=CARD_BG, linewidth=0.9, label="Annual Stock Return (%)", zorder=3)
    ax2.bar(x2 + w / 2, rev_yoy["revenue_total_yoy_pct"], width=w, color=APPLE_GREEN, edgecolor=CARD_BG, linewidth=0.9, label="Total Revenue YoY Growth (%)", zorder=3)
    ax2.axhline(0, color=TEXT_SECONDARY, linewidth=0.9, alpha=0.8)

    for i, row in rev_yoy.iterrows():
        sr_v = row["annual_return_pct"]
        rv_v = row["revenue_total_yoy_pct"]
        ax2.text(
            i - w / 2 - 0.03, sr_v + (2.4 if sr_v >= 0 else -4.0),
            f"{sr_v:+.1f}%", ha="center", va="bottom" if sr_v >= 0 else "top",
            fontsize=8.1, fontweight="bold", color=BLUE_BRIGHT,
        )
        ax2.text(
            i + w / 2 + 0.03, rv_v + (2.4 if rv_v >= 0 else -4.0),
            f"{rv_v:+.1f}%", ha="center", va="bottom" if rv_v >= 0 else "top",
            fontsize=8.1, fontweight="bold", color=GREEN_BRIGHT,
        )

    ax2.annotate(
        "FY20 Multiple Expansion\nSpread: +103.4 pp",
        xy=(1 - w / 2, 108.9), xytext=(2.45, 96),
        fontsize=8.6, fontweight="bold", color=TEXT_DARK_PRIMARY, ha="left",
        bbox=dict(boxstyle="round,pad=0.32", fc=SLATE_BG, ec=APPLE_BLUE, lw=0.95),
        arrowprops=dict(arrowstyle="->", color=BLUE_BRIGHT, lw=1.15), zorder=6,
    )
    ax2.annotate(
        "FY21 Fundamentals Catch Up\nRev +33.3% vs Stock +23.0%",
        xy=(2 + w / 2, 33.3), xytext=(2.85, 58),
        fontsize=8.4, fontweight="bold", color=TEXT_DARK_PRIMARY, ha="left",
        bbox=dict(boxstyle="round,pad=0.32", fc=SLATE_BG, ec=APPLE_GREEN, lw=0.95),
        arrowprops=dict(arrowstyle="->", color=GREEN_BRIGHT, lw=1.15), zorder=6,
    )

    pr_g, pp_g = corr_df.loc[4, "Pearson r"], corr_df.loc[4, "Pearson p-value"]
    ax2.text(
        0.5, 0.025,
        f"YoY Growth vs. Stock Return (n = 7): r = {pr_g:.2f} (p = {pp_g:.2f}) — Markets price future growth ahead of 10-K prints",
        transform=ax2.transAxes, ha="center", fontsize=8.2, fontweight="bold", color=TEXT_SECONDARY,
        bbox=dict(boxstyle="round,pad=0.22", fc=SLATE_BG, ec=CARD_BORDER, lw=0.75, alpha=0.95), parse_math=False,
    )

    ax2.set_title("Stock Return vs. Revenue Growth: Multiple Expansion Effect", pad=12)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"FY{int(y)}" for y in rev_yoy["fiscal_year"]], fontweight="bold", color=TEXT_SECONDARY)
    ax2.set_ylabel("Annual Percentage Change (%)", fontsize=10.3, fontweight="bold")
    ax2.set_ylim(-27, 126)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax2.legend(loc="upper right", frameon=True, fontsize=9.0)

    fig.suptitle("Fundamentals vs. Market Valuation: Services Alignment & Multiple Expansion (FY2018–FY2025)", fontsize=15, fontweight="bold", y=0.972, color=TEXT_DARK_PRIMARY)
    fig.text(
        0.5, 0.922,
        "Share price tracks recurring Services revenue (r = 0.975) far tighter than iPhone (r = 0.764), while YoY returns front-run revenue growth",
        ha="center", fontsize=10.1, color=MUTED_GRAY, parse_math=False,
    )
    fig.text(
        0.015, 0.015,
        "Source: Processed Apple Annual Dataset (aapl_annual_clean.csv, annual grain, n = 8 FYs for levels, n = 7 FYs for YoY growth).",
        fontsize=8.5, color=MUTED_GRAY, parse_math=False,
    )

    fig.subplots_adjust(left=0.065, right=0.975, top=0.855, bottom=0.11)
    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# CHART 06: DECADE RISK-RETURN MATURATION & SMA-200 TECHNICAL TREND REGIMES
# ---------------------------------------------------------------------------
def plot_risk_volatility_technical_regimes(
    daily: pd.DataFrame,
    metrics: dict[str, Any],
    save_path: Path | None = None,
) -> plt.Figure:
    """Plot decade volatility/Sharpe maturation and SMA-200 forward trend regimes."""
    apply_institutional_dark_style()
    decade_df = pd.DataFrame(metrics["market_trajectory"]["decades"])
    rr = metrics["risk_and_regimes"]
    regime_df = pd.DataFrame(rr["sma200_regimes"])
    rsi_summary = rr["rsi_14"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.7), facecolor=SLATE_BG, gridspec_kw={"wspace": 0.28})
    _style_ax(ax1, hide_right=False)
    _style_ax(ax2)

    # Left Panel: Decade Annualized Volatility & Sharpe Proxy
    dec_labels = decade_df["Decade"].tolist()
    xd = np.arange(len(dec_labels))
    vols = decade_df["Ann. Volatility (%)"].to_numpy()
    sharpes = decade_df["Sharpe Proxy"].to_numpy()
    cagrs = decade_df["CAGR (%)"].to_numpy()

    bar_cols_dec = ["#484F58", "#484F58", "#484F58", APPLE_BLUE, APPLE_BLUE]
    ax1.bar(xd, vols, width=0.54, color=bar_cols_dec, alpha=0.92, edgecolor=CARD_BG, linewidth=0.9, label="Annualized Volatility (%)", zorder=3)

    for i, (v, c) in enumerate(zip(vols, cagrs)):
        ax1.text(i, v - 3.2, f"{v:.1f}%\nVol", ha="center", va="top", fontsize=8.8, fontweight="bold", color=TEXT_DARK_PRIMARY, zorder=5)
        ax1.text(i, 3.2, f"CAGR\n{c:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=TEXT_DARK_PRIMARY, alpha=0.95, zorder=5)

    ax1.set_title("Decade Risk Maturation: Volatility Halved, Sharpe Doubled", pad=12)
    ax1.set_xticks(xd)
    ax1.set_xticklabels(dec_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax1.set_ylabel("Annualized Daily Return Volatility (%)", fontsize=10.3, fontweight="bold", color=BLUE_BRIGHT)
    ax1.set_ylim(0, 68)
    ax1.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))

    ax1_twin = ax1.twinx()
    ax1_twin.grid(False)
    ax1_twin.spines["top"].set_visible(False)
    ax1_twin.spines["right"].set_color(CARD_BORDER)
    ax1_twin.plot(
        xd, sharpes, color=APPLE_AMBER, linewidth=2.8, marker="o",
        markersize=8.5, markeredgecolor=SLATE_BG, markeredgewidth=1.2, label="Sharpe Proxy (Return / Vol)", zorder=6,
    )
    for i, s in enumerate(sharpes):
        ax1_twin.text(
            i, s + 0.085, f"{s:.2f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=AMBER_BRIGHT,
            bbox=dict(boxstyle="round,pad=0.18", fc=SLATE_BG, ec=APPLE_AMBER, lw=0.8), zorder=7,
        )
    ax1_twin.set_ylabel("Annualized Sharpe Proxy", fontsize=10.3, fontweight="bold", color=AMBER_BRIGHT)
    ax1_twin.set_ylim(0, 1.38)
    ax1_twin.tick_params(colors=AMBER_BRIGHT, length=4, width=0.8)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1_twin.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, fontsize=8.7)

    # Right Panel: SMA-200 Technical Trend Regimes
    above_row = regime_df.iloc[0]
    below_row = regime_df.iloc[1]

    metrics_labels = ["Fwd 1-Day\nAnn. Return", "Fwd 1-Day\nAnn. Volatility", "Fwd 20-Day\nWin Rate"]
    above_vals = [above_row["Fwd 1-Day Ann. Return (%)"], above_row["Fwd 1-Day Ann. Vol (%)"], above_row["Fwd 20-Day Win Rate (%)"]]
    below_vals = [below_row["Fwd 1-Day Ann. Return (%)"], below_row["Fwd 1-Day Ann. Vol (%)"], below_row["Fwd 20-Day Win Rate (%)"]]

    xm = np.arange(len(metrics_labels))
    w2 = 0.34
    ax2.bar(xm - w2 / 2, above_vals, width=w2, color=APPLE_GREEN, edgecolor=CARD_BG, linewidth=0.9, label=f"Above SMA-200 ({above_row['Share of Time (%)']:.1f}% of days)", zorder=3)
    ax2.bar(xm + w2 / 2, below_vals, width=w2, color=APPLE_RED, edgecolor=CARD_BG, linewidth=0.9, label=f"Below SMA-200 ({below_row['Share of Time (%)']:.1f}% of days)", zorder=3)

    for i, (av, bv) in enumerate(zip(above_vals, below_vals)):
        ax2.text(i - w2 / 2, av + 1.5, f"{av:.1f}%", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=GREEN_BRIGHT)
        ax2.text(i + w2 / 2, bv + 1.5, f"{bv:.1f}%", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=RED_BRIGHT)

    sharpe_ratio_adv = above_row["Fwd Sharpe Proxy"] / below_row["Fwd Sharpe Proxy"]
    regime_callout = (
        f"Forward Sharpe Proxy:  {above_row['Fwd Sharpe Proxy']:.2f} (Above) vs. {below_row['Fwd Sharpe Proxy']:.2f} (Below) — ~{sharpe_ratio_adv:.1f}x Risk-Adjusted Advantage\n"
        f"RSI-14 Profile (n = {rsi_summary['valid_days']:,}):  Mean {rsi_summary['mean']:.1f}  |  Overbought (>70): {rsi_summary['pct_overbought_gt_70']:.1f}%  |  Oversold (<30): {rsi_summary['pct_oversold_lt_30']:.1f}%"
    )
    ax2.text(
        0.5, 0.96, regime_callout, transform=ax2.transAxes, ha="center", va="top",
        fontsize=8.4, fontweight="bold", color=TEXT_DARK_PRIMARY,
        bbox=dict(boxstyle="round,pad=0.38", fc=SLATE_BG, ec=CARD_BORDER, lw=0.9), zorder=6, parse_math=False,
    )

    ax2.set_title(f"SMA-200 Technical Trend Regimes (n = {rr['sma200_valid_days']:,} Days)", pad=12)
    ax2.set_xticks(xm)
    ax2.set_xticklabels(metrics_labels, fontweight="bold", color=TEXT_SECONDARY)
    ax2.set_ylabel("Percentage (%)", fontsize=10.3, fontweight="bold")
    ax2.set_ylim(0, 83)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.835), ncol=2, frameon=True, fontsize=8.6)

    fig.suptitle("Apple Risk Profile: Multi-Decade Volatility Maturation & SMA-200 Trend Regimes", fontsize=15, fontweight="bold", y=0.972, color=TEXT_DARK_PRIMARY)
    fig.text(
        0.5, 0.922,
        "True annualized return volatility dropped from ~50% (1980s–2000s) to 25.8%–31.7% (2010s–2020s), while above-SMA-200 days cut volatility by ~13 pp",
        ha="center", fontsize=10.0, color=MUTED_GRAY, parse_math=False,
    )
    fig.text(
        0.015, 0.015,
        "Source: Processed Apple Daily Dataset (aapl_daily_clean.csv, 1980–2026). Forward returns shifted t+1 to prevent look-ahead bias.",
        fontsize=8.5, color=MUTED_GRAY, parse_math=False,
    )

    fig.subplots_adjust(left=0.065, right=0.965, top=0.855, bottom=0.115)
    _save_fig(fig, save_path)
    return fig


# ---------------------------------------------------------------------------
# BATCH GENERATOR
# ---------------------------------------------------------------------------
def generate_all_static_charts(
    processed_dir: Path = DATA_PROCESSED_DIR,
    charts_dir: Path = CHARTS_DIR,
    raw_path: Path | None = RAW_CSV_PATH,
    save: bool = True,
    close: bool = True,
) -> dict[str, Path]:
    """Generate and persist all 7 300-DPI executive dark-slate PNG charts."""
    charts_dir = Path(charts_dir)
    charts_dir.mkdir(parents=True, exist_ok=True)

    daily, quarterly, annual = load_processed_data(processed_dir)
    metrics = compute_all_metrics(processed_dir=processed_dir, raw_path=raw_path)

    builders = [
        ("00_executive_dashboard_overview.png", lambda p: plot_executive_dashboard_overview(daily, annual, metrics, p)),
        ("01_stock_price_history_eras.png", lambda p: plot_stock_price_history_eras(daily, metrics, p)),
        ("02_revenue_by_segment_evolution.png", lambda p: plot_revenue_by_segment_evolution(annual, metrics, p)),
        ("03_services_transformation_cagr.png", lambda p: plot_services_transformation_cagr(annual, metrics, p)),
        ("04_fiscal_seasonality_market.png", lambda p: plot_fiscal_seasonality_market(quarterly, metrics, p)),
        ("05_fundamental_vs_market_correlation.png", lambda p: plot_fundamental_vs_market_correlation(annual, metrics, p)),
        ("06_risk_volatility_technical_regimes.png", lambda p: plot_risk_volatility_technical_regimes(daily, metrics, p)),
    ]

    outputs: dict[str, Path] = {}
    for fname, fn in builders:
        out_path = charts_dir / fname if save else None
        fig = fn(out_path)
        if close:
            plt.close(fig)
        if out_path is not None:
            outputs[fname] = out_path
    return outputs


if __name__ == "__main__":
    paths = generate_all_static_charts(save=True, close=True)
    print(f"Generated {len(paths)} institutional 300-DPI charts in {CHARTS_DIR}:")
    for name, path in paths.items():
        print(f"  [OK] {name} ({path.stat().st_size / 1024:,.1f} KB)")
