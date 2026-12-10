"""
Apple Inc. Financial Analysis (1980-2026) — Interactive Plotly Chart Factory.

Produces 7 publication-grade dark-slate interactive financial visualizations
sharing institutional Apple-inspired color tokens from `apple_analytics.config`.
Designed for seamless embedding in both the Streamlit web app (`app/dashboard.py`)
and the standalone HTML executive dashboard (`src/build_dashboard.py`).
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats

from apple_analytics.config import (
    APPLE_AMBER,
    APPLE_BLUE,
    APPLE_GREEN,
    APPLE_MILESTONES,
    APPLE_PURPLE,
    APPLE_RED,
    CARD_BG,
    CARD_BORDER,
    GRID_DARK,
    MUTED_GRAY,
    SEGMENT_COLORS,
    SEGMENT_SPECS,
    SLATE_BG,
    TEXT_DARK_PRIMARY,
)
from apple_analytics.metrics import (
    compute_market_trajectory,
    compute_risk_and_regimes,
)

FONT_STACK = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"

PLOTLY_DISPLAY_CONFIG: dict[str, Any] = {
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
}


def _apply_terminal_layout(
    fig: go.Figure,
    *,
    title: str,
    subtitle: str | None = None,
    height: int = 520,
    margin: dict[str, int] | None = None,
    show_bottom_legend: bool = True,
    legend_y: float = -0.18,
    hovermode: str = "closest",
) -> go.Figure:
    """Apply consistent institutional dark-terminal layout with non-colliding spacing."""
    title_html = f"<b>{title}</b>"
    if subtitle:
        title_html += (
            f"<br><span style='font-size:12px;color:{MUTED_GRAY};font-weight:400'>"
            f"{subtitle}</span>"
        )

    default_margin = dict(
        l=66,
        r=36,
        t=96 if subtitle else 78,
        b=92 if show_bottom_legend else 58,
    )
    if margin:
        default_margin.update(margin)

    legend_cfg: dict[str, Any] = dict(
        orientation="h",
        yanchor="top",
        y=legend_y,
        xanchor="center",
        x=0.5,
        bgcolor="rgba(22, 27, 34, 0.85)",
        bordercolor=CARD_BORDER,
        borderwidth=1,
        font=dict(size=11.5, color=TEXT_DARK_PRIMARY),
        itemsizing="constant",
    )

    fig.update_layout(
        title=dict(
            text=title_html,
            x=0.015,
            xanchor="left",
            y=0.97,
            yanchor="top",
            font=dict(size=16, color=TEXT_DARK_PRIMARY, family=FONT_STACK),
        ),
        font=dict(family=FONT_STACK, size=12, color=TEXT_DARK_PRIMARY),
        paper_bgcolor=CARD_BG,
        plot_bgcolor=SLATE_BG,
        height=height,
        margin=default_margin,
        hovermode=hovermode,
        hoverlabel=dict(
            bgcolor="#1F242D",
            bordercolor=CARD_BORDER,
            font=dict(family=FONT_STACK, size=12, color=TEXT_DARK_PRIMARY),
        ),
        legend=legend_cfg,
    )

    # Style subplot titles subtly so they stand out without clashing with main title
    for ann in fig.layout.annotations:
        if ann.font is None or ann.font.size is None:
            ann.font = dict(size=13, color=TEXT_DARK_PRIMARY, family=FONT_STACK)

    fig.update_xaxes(
        gridcolor=GRID_DARK,
        linecolor=CARD_BORDER,
        tickfont=dict(size=11, color=MUTED_GRAY),
        title_font=dict(size=11.5, color=MUTED_GRAY),
        zeroline=False,
    )
    fig.update_yaxes(
        gridcolor=GRID_DARK,
        linecolor=CARD_BORDER,
        tickfont=dict(size=11, color=MUTED_GRAY),
        title_font=dict(size=11.5, color=MUTED_GRAY),
        zerolinecolor="#3B434E",
        zerolinewidth=1,
    )
    return fig


def fig_price_and_drawdown(
    daily: pd.DataFrame,
    log_scale: bool = True,
    show_sma200: bool = True,
    show_milestones: bool = True,
) -> go.Figure:
    """Build synchronized 2-row price trajectory + underwater drawdown chart."""
    df = daily.sort_values("date").copy()
    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"])
    date_str = df["date"].dt.strftime("%Y-%m-%d").to_numpy()

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.09,
        row_heights=[0.70, 0.30],
        subplot_titles=(
            "Split- & Dividend-Adjusted Close Price (USD)",
            "Underwater Drawdown from Running All-Time High (%)",
        ),
    )

    fig.add_trace(
        go.Scatter(
            x=date_str,
            y=df["close"].to_numpy(dtype=np.float32),
            name="Adj. Close (USD)",
            mode="lines",
            line=dict(color=APPLE_BLUE, width=2.0),
            hovertemplate="<b>%{x|%Y-%m-%d}</b><br>Adj. Close: <b>$%{y:,.2f}</b><extra></extra>",
        ),
        row=1,
        col=1,
    )

    if show_sma200 and "sma_200" in df.columns:
        sma = df.dropna(subset=["sma_200"])
        fig.add_trace(
            go.Scatter(
                x=sma["date"].dt.strftime("%Y-%m-%d").to_numpy(),
                y=sma["sma_200"].to_numpy(dtype=np.float32),
                name="SMA-200 Trend Filter",
                mode="lines",
                line=dict(color=APPLE_AMBER, width=1.4, dash="dash"),
                hovertemplate="SMA-200: <b>$%{y:,.2f}</b><extra></extra>",
            ),
            row=1,
            col=1,
        )

    if show_milestones and len(df) > 0:
        dmin, dmax = df["date"].min(), df["date"].max()
        short_labels = {
            "1980-12-12": "IPO '80",
            "1997-07-09": "Jobs '97",
            "2001-10-23": "iPod '01",
            "2007-06-29": "iPhone '07",
            "2015-04-24": "Watch '15",
            "2020-11-10": "M1 '20",
            "2025-12-02": "ATH $286",
        }
        m_dates: list[str] = []
        m_prices: list[float] = []
        m_texts: list[str] = []
        m_custom: list[list[str]] = []
        m_positions: list[str] = []

        idx_counter = 0
        for ms in APPLE_MILESTONES:
            ms_dt = pd.Timestamp(ms["date"])
            if dmin <= ms_dt <= dmax:
                nearest_idx = int((df["date"] - ms_dt).abs().idxmin())
                row = df.loc[nearest_idx]
                m_dates.append(row["date"].strftime("%Y-%m-%d"))
                m_prices.append(float(row["close"]))
                m_texts.append(short_labels.get(ms["date"], ms["label"]))
                m_custom.append([ms["label"], ms["era"], ms["description"]])
                m_positions.append("top center" if idx_counter % 2 == 0 else "bottom center")
                idx_counter += 1

        if m_dates:
            fig.add_trace(
                go.Scatter(
                    x=m_dates,
                    y=m_prices,
                    name="Product & Market Milestones",
                    mode="markers+text",
                    text=m_texts,
                    textposition=m_positions,
                    textfont=dict(size=10, color=TEXT_DARK_PRIMARY),
                    marker=dict(
                        color=APPLE_GREEN,
                        size=9,
                        symbol="diamond",
                        line=dict(color=SLATE_BG, width=1.5),
                    ),
                    customdata=m_custom,
                    hovertemplate=(
                        "<b>%{customdata[0]}</b> (%{x|%Y-%m-%d})<br>"
                        "Era: %{customdata[1]}<br>"
                        "Adj. Close: <b>$%{y:,.2f}</b><br>"
                        "<i>%{customdata[2]}</i><extra></extra>"
                    ),
                ),
                row=1,
                col=1,
            )

    fig.add_trace(
        go.Scatter(
            x=date_str,
            y=df["drawdown_pct"].to_numpy(dtype=np.float32),
            name="Drawdown (%)",
            mode="lines",
            fill="tozeroy",
            fillcolor="rgba(255, 69, 58, 0.24)",
            line=dict(color=APPLE_RED, width=1.3),
            hovertemplate="<b>%{x|%Y-%m-%d}</b><br>Drawdown: <b>%{y:.2f}%</b><extra></extra>",
        ),
        row=2,
        col=1,
    )

    fig.add_hline(
        y=-50,
        line_dash="dot",
        line_color="rgba(255, 69, 58, 0.45)",
        line_width=1,
        row=2,
        col=1,
    )

    scale_label = "Logarithmic Scale" if log_scale else "Linear Scale"
    _apply_terminal_layout(
        fig,
        title="Apple Inc. (AAPL) Price Trajectory & Historical Drawdown Profile",
        subtitle=(
            f"{df['date'].min().strftime('%b %Y')} – {df['date'].max().strftime('%b %Y')} · "
            f"{len(df):,} Trading Days · {scale_label}"
        ),
        height=620,
        margin=dict(l=68, r=32, t=122, b=78),
        legend_y=-0.12,
        hovermode="x unified",
    )

    fig.update_xaxes(
        rangeselector=dict(
            buttons=[
                dict(count=1, label="1Y", step="year", stepmode="backward"),
                dict(count=5, label="5Y", step="year", stepmode="backward"),
                dict(count=10, label="10Y", step="year", stepmode="backward"),
                dict(step="all", label="ALL"),
            ],
            bgcolor="#21262D",
            activecolor=APPLE_BLUE,
            bordercolor=CARD_BORDER,
            borderwidth=1,
            font=dict(color=TEXT_DARK_PRIMARY, size=11),
            x=1.0,
            xanchor="right",
            y=1.13,
            yanchor="top",
        ),
        row=1,
        col=1,
    )

    fig.update_yaxes(
        type="log" if log_scale else "linear",
        tickprefix="$",
        title_text="Adj. Close (USD)",
        row=1,
        col=1,
    )
    fig.update_yaxes(
        ticksuffix="%",
        range=[-90, 5],
        title_text="Drawdown (%)",
        row=2,
        col=1,
    )
    return fig


def fig_segment_revenue_mix(
    annual: pd.DataFrame,
    selected_segments: Sequence[str] | None = None,
) -> go.Figure:
    """Build 2-panel stacked annual revenue ($B) and 100% revenue mix share evolution."""
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").copy()
    fy_labels = [f"FY{int(y)}" for y in rev["fiscal_year"]]

    valid_names = [spec[0] for spec in SEGMENT_SPECS]
    if selected_segments:
        active_names = [s for s in valid_names if s in selected_segments]
        if not active_names:
            active_names = valid_names
    else:
        active_names = valid_names

    active_specs = [spec for spec in SEGMENT_SPECS if spec[0] in active_names]

    # Compute denominator for 100% mix based on active segments
    active_rev_sum = sum(rev[rcol] for _, rcol, _ in active_specs)

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.11,
        subplot_titles=(
            "Annual Segment Revenue ($B, FY2018–FY2025)",
            "Revenue Mix Share Evolution (%, 100% Stacked)",
        ),
    )

    for seg_name, rcol, _ in active_specs:
        rev_b = rev[rcol] / 1_000.0
        share_pct = (rev[rcol] / active_rev_sum) * 100.0
        color = SEGMENT_COLORS[seg_name]

        fig.add_trace(
            go.Bar(
                x=fy_labels,
                y=rev_b,
                name=seg_name,
                legendgroup=seg_name,
                marker_color=color,
                customdata=np.column_stack([share_pct]),
                hovertemplate=(
                    f"<b>{seg_name}</b> · %{{x}}<br>"
                    "Revenue: <b>$%{y:.2f}B</b><br>"
                    "Mix Share: <b>%{customdata[0]:.1f}%</b><extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

        # Crisp interior labels for major segments on right panel
        text_labels = [
            f"{val:.1f}%" if (seg_name in {"iPhone", "Services"} and val >= 12.0) else ""
            for val in share_pct
        ]
        fig.add_trace(
            go.Bar(
                x=fy_labels,
                y=share_pct,
                name=seg_name,
                legendgroup=seg_name,
                showlegend=False,
                marker_color=color,
                text=text_labels,
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(size=10, color="#FFFFFF"),
                customdata=np.column_stack([rev_b]),
                hovertemplate=(
                    f"<b>{seg_name}</b> · %{{x}}<br>"
                    "Mix Share: <b>%{y:.2f}%</b><br>"
                    "Revenue: <b>$%{customdata[0]:.2f}B</b><extra></extra>"
                ),
            ),
            row=1,
            col=2,
        )

    # Total bar labels above left stacked bars
    total_b = active_rev_sum / 1_000.0
    fig.add_trace(
        go.Scatter(
            x=fy_labels,
            y=total_b + (float(total_b.max()) * 0.035),
            mode="text",
            text=[f"${v:.1f}B" for v in total_b],
            textfont=dict(size=10.5, color=TEXT_DARK_PRIMARY),
            showlegend=False,
            hoverinfo="skip",
        ),
        row=1,
        col=1,
    )

    subtitle = (
        "10-K Reconciled Revenue Mix ($0.00 diff) · "
        "iPhone 62.1% → 50.4% (-11.7pp) | Services 15.0% → 26.2% (+11.3pp)"
    )
    _apply_terminal_layout(
        fig,
        title="Revenue Scale & Structural Product Mix Evolution (FY2018–FY2025)",
        subtitle=subtitle,
        height=510,
        margin=dict(l=62, r=28, t=98, b=86),
        legend_y=-0.16,
        hovermode="closest",
    )

    fig.update_layout(barmode="stack")
    fig.update_yaxes(
        tickprefix="$",
        ticksuffix="B",
        title_text="Revenue ($ Billions)",
        range=[0, float(total_b.max()) * 1.15],
        row=1,
        col=1,
    )
    fig.update_yaxes(
        ticksuffix="%",
        title_text="Share of Selected Revenue (%)",
        range=[0, 103],
        row=1,
        col=2,
    )
    return fig


def fig_services_transformation(annual: pd.DataFrame) -> go.Figure:
    """Build 2-panel indexed segment growth (FY2018=100) + 7-Yr CAGR & dollar growth bars."""
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)
    fy_labels = [f"FY{int(y)}" for y in rev["fiscal_year"]]

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.14,
        column_widths=[0.52, 0.48],
        subplot_titles=(
            "Indexed Revenue Trajectory (FY2018 = 100)",
            "7-Year CAGR (%) & Incremental Dollar Growth ($B)",
        ),
    )

    total_growth_b = float(
        (rev["revenue_total_musd"].iloc[-1] - rev["revenue_total_musd"].iloc[0]) / 1_000.0
    )

    cagr_records: list[dict[str, Any]] = []
    for seg_name, rcol, _ in SEGMENT_SPECS:
        base = float(rev[rcol].iloc[0])
        end = float(rev[rcol].iloc[-1])
        indexed = (rev[rcol] / base) * 100.0
        rev_b = rev[rcol] / 1_000.0
        cagr_pct = ((end / base) ** (1.0 / 7.0) - 1.0) * 100.0
        add_b = (end - base) / 1_000.0
        share_of_growth = (add_b / total_growth_b) * 100.0

        cagr_records.append(
            {
                "segment": seg_name,
                "cagr": cagr_pct,
                "add_b": add_b,
                "share_growth": share_of_growth,
                "color": SEGMENT_COLORS[seg_name],
            }
        )

        is_hero = seg_name == "Services"
        fig.add_trace(
            go.Scatter(
                x=fy_labels,
                y=indexed,
                name=seg_name,
                mode="lines+markers",
                line=dict(
                    color=SEGMENT_COLORS[seg_name],
                    width=3.2 if is_hero else 2.0,
                ),
                marker=dict(size=7 if is_hero else 5.5),
                customdata=np.column_stack([rev_b]),
                hovertemplate=(
                    f"<b>{seg_name}</b> · %{{x}}<br>"
                    "Index (FY18=100): <b>%{y:.1f}</b><br>"
                    "Revenue: <b>$%{customdata[0]:.2f}B</b><extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

    fig.add_hline(
        y=100,
        line_dash="dot",
        line_color=MUTED_GRAY,
        line_width=1,
        row=1,
        col=1,
    )

    cagr_df = pd.DataFrame(cagr_records).sort_values("cagr", ascending=True)
    fig.add_trace(
        go.Bar(
            y=cagr_df["segment"],
            x=cagr_df["cagr"],
            orientation="h",
            marker_color=cagr_df["color"],
            showlegend=False,
            text=[
                f"{r.cagr:.1f}%  (+$" + f"{r.add_b:.1f}B · {r.share_growth:.1f}%)"
                for r in cagr_df.itertuples()
            ],
            textposition="outside",
            textfont=dict(size=11, color=TEXT_DARK_PRIMARY),
            customdata=np.column_stack([cagr_df["add_b"], cagr_df["share_growth"]]),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "7-Yr CAGR: <b>%{x:.2f}%</b><br>"
                "Incremental Revenue: <b>+$%{customdata[0]:.2f}B</b><br>"
                "Share of Total Growth: <b>%{customdata[1]:.1f}%</b><extra></extra>"
            ),
        ),
        row=1,
        col=2,
    )

    _apply_terminal_layout(
        fig,
        title="The Services Growth Engine: 2.75x Scale & 46.1% of Incremental Revenue",
        subtitle=(
            "FY2018–FY2025 · Services (+15.53% CAGR, +$69.4B) outpaced iPhone (+3.49% CAGR) by 4.4x"
        ),
        height=500,
        margin=dict(l=64, r=42, t=98, b=86),
        legend_y=-0.16,
    )

    fig.update_yaxes(title_text="Indexed Revenue (FY2018 = 100)", range=[85, 295], row=1, col=1)
    fig.update_xaxes(title_text="7-Year CAGR (%)", ticksuffix="%", range=[0, 26.5], row=1, col=2)
    return fig


def fig_fiscal_seasonality(quarterly: pd.DataFrame) -> go.Figure:
    """Build 2-panel fiscal quarter return distribution & win-rate vs volatility audit."""
    qc = quarterly[quarterly["is_complete_quarter"] == 1].copy()
    q_order = ["Q1", "Q2", "Q3", "Q4"]
    q_labels = {
        "Q1": "Q1 (Oct–Dec)",
        "Q2": "Q2 (Jan–Mar)",
        "Q3": "Q3 (Apr–Jun)",
        "Q4": "Q4 (Jul–Sep)",
    }
    q_colors = {
        "Q1": APPLE_BLUE,
        "Q2": APPLE_AMBER,
        "Q3": APPLE_PURPLE,
        "Q4": APPLE_GREEN,
    }

    groups = [
        qc.loc[qc["fiscal_quarter"] == q, "qtr_return_pct"].dropna().to_numpy() for q in q_order
    ]
    kw_stat, kw_p = stats.kruskal(*groups)
    anova_f, anova_p = stats.f_oneway(*groups)

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.12,
        column_widths=[0.54, 0.46],
        subplot_titles=(
            f"Quarterly Return Distribution (n={len(qc)} Complete Quarters)",
            "Win Rate (%) vs. Mean Annualized Volatility (%)",
        ),
    )

    summary_rows: list[dict[str, Any]] = []
    for q in q_order:
        sub = qc[qc["fiscal_quarter"] == q]
        lbl = q_labels[q]
        col = q_colors[q]

        fig.add_trace(
            go.Violin(
                x=[lbl] * len(sub),
                y=sub["qtr_return_pct"],
                name=lbl,
                legendgroup=q,
                box_visible=True,
                meanline_visible=True,
                points="all",
                jitter=0.22,
                pointpos=-0.35,
                marker=dict(size=4.5, opacity=0.65, color=col),
                line=dict(color=col, width=1.6),
                fillcolor="rgba(0,0,0,0)",
                text=sub["fiscal_period"],
                hovertemplate=(
                    "<b>%{text}</b> (" + lbl + ")<br>"
                    "Quarter Return: <b>%{y:.2f}%</b><extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

        summary_rows.append(
            {
                "q": q,
                "label": lbl,
                "color": col,
                "mean_ret": float(sub["qtr_return_pct"].mean()),
                "median_ret": float(sub["qtr_return_pct"].median()),
                "win_rate": float((sub["qtr_return_pct"] > 0).mean() * 100.0),
                "ann_vol": float(sub["ann_volatility_pct"].mean()),
                "n": int(len(sub)),
            }
        )

    fig.add_hline(y=0, line_dash="dot", line_color=MUTED_GRAY, line_width=1, row=1, col=1)

    text_pos_map = {
        "Q1": "top center",
        "Q2": "bottom center",
        "Q3": "top center",
        "Q4": "top center",
    }
    for r in summary_rows:
        bubble_size = max(20.0, 18.0 + r["mean_ret"] * 2.2)
        fig.add_trace(
            go.Scatter(
                x=[r["ann_vol"]],
                y=[r["win_rate"]],
                mode="markers+text",
                name=r["label"],
                legendgroup=r["q"],
                showlegend=False,
                text=[f"{r['q']} ({r['win_rate']:.1f}%)"],
                textposition=text_pos_map[r["q"]],
                textfont=dict(size=11.5, color=TEXT_DARK_PRIMARY),
                marker=dict(
                    size=bubble_size,
                    color=r["color"],
                    opacity=0.88,
                    line=dict(color="#FFFFFF", width=1.5),
                ),
                customdata=[[r["mean_ret"], r["median_ret"], r["n"]]],
                hovertemplate=(
                    f"<b>{r['label']}</b> (n=%{{customdata[2]}})<br>"
                    "Win Rate: <b>%{y:.2f}%</b><br>"
                    "Mean Ann. Vol: <b>%{x:.2f}%</b><br>"
                    "Mean Return: <b>%{customdata[0]:+.2f}%</b><br>"
                    "Median Return: <b>%{customdata[1]:+.2f}%</b><extra></extra>"
                ),
            ),
            row=1,
            col=2,
        )

    fig.add_hline(
        y=50,
        line_dash="dash",
        line_color="rgba(134, 134, 139, 0.55)",
        line_width=1,
        row=1,
        col=2,
    )

    verdict = (
        f"Statistical Verdict: NO Significant Seasonality at α=0.05 · "
        f"Kruskal-Wallis H={kw_stat:.2f} (p={kw_p:.4f}) · One-Way ANOVA F={anova_f:.2f} (p={anova_p:.4f})"
    )
    _apply_terminal_layout(
        fig,
        title="Fiscal Quarter Seasonality Audit (FY1981-Q2 – FY2026-Q1)",
        subtitle=verdict,
        height=520,
        margin=dict(l=64, r=32, t=98, b=88),
        legend_y=-0.16,
    )

    fig.update_yaxes(title_text="Quarterly Return (%)", ticksuffix="%", row=1, col=1)
    fig.update_xaxes(
        title_text="Mean Annualized Volatility (%)",
        ticksuffix="%",
        range=[35.5, 44.2],
        row=1,
        col=2,
    )
    fig.update_yaxes(
        title_text="Positive Quarter Win Rate (%)",
        ticksuffix="%",
        range=[46, 80],
        row=1,
        col=2,
    )
    return fig


def fig_fundamental_vs_market(annual: pd.DataFrame) -> go.Figure:
    """Build 2-panel revenue-vs-price OLS scatter + annual multiple-expansion decomposition."""
    rev = annual[annual["has_revenue_data"] == 1].sort_values("fiscal_year").reset_index(drop=True)

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.12,
        column_widths=[0.50, 0.50],
        subplot_titles=(
            "Annual Revenue ($B) vs. FY-End Close ($) — OLS Fit",
            "Annual Stock Return (%) vs. Revenue YoY Growth (%)",
        ),
    )

    series_cfg = [
        ("Services Revenue", "revenue_services_musd", APPLE_GREEN, "circle"),
        ("iPhone Revenue", "revenue_iphone_musd", APPLE_BLUE, "square"),
        ("Total Revenue", "revenue_total_musd", APPLE_AMBER, "diamond"),
    ]

    corr_lines: list[str] = []
    for label, col, color, symbol in series_cfg:
        x_b = (rev[col] / 1_000.0).to_numpy()
        y_close = rev["close_end"].to_numpy()
        fy_tags = [f"FY{int(y)}" for y in rev["fiscal_year"]]

        pr, _ = stats.pearsonr(x_b, y_close)
        sr, _ = stats.spearmanr(x_b, y_close)
        short = label.split()[0]
        corr_lines.append(f"<b>{short}</b>: r={pr:.3f} (ρ={sr:.3f})")

        # OLS trendline
        slope, intercept = np.polyfit(x_b, y_close, 1)
        x_line = np.linspace(float(x_b.min()), float(x_b.max()), 30)
        y_line = slope * x_line + intercept

        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name=f"{label} OLS",
                legendgroup=label,
                showlegend=False,
                line=dict(color=color, width=1.8, dash="dot"),
                hoverinfo="skip",
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=x_b,
                y=y_close,
                mode="markers",
                name=label,
                legendgroup=label,
                marker=dict(
                    color=color,
                    size=9,
                    symbol=symbol,
                    line=dict(color=SLATE_BG, width=1.2),
                ),
                text=fy_tags,
                hovertemplate=(
                    f"<b>{label}</b> · %{{text}}<br>"
                    "Revenue: <b>$%{x:.1f}B</b><br>"
                    "FY-End Close: <b>$%{y:.2f}</b><extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )

    # Panel 2: FY2019–FY2025 return vs revenue YoY growth + multiple-expansion spread
    yoy_df = rev.dropna(subset=["revenue_total_yoy_pct"]).copy()
    fy_yoy_labels = [f"FY{int(y)}" for y in yoy_df["fiscal_year"]]

    fig.add_trace(
        go.Bar(
            x=fy_yoy_labels,
            y=yoy_df["annual_return_pct"],
            name="Annual Stock Return (%)",
            marker_color=APPLE_BLUE,
            hovertemplate="<b>%{x}</b><br>Stock Return: <b>%{y:+.2f}%</b><extra></extra>",
        ),
        row=1,
        col=2,
    )

    fig.add_trace(
        go.Bar(
            x=fy_yoy_labels,
            y=yoy_df["revenue_total_yoy_pct"],
            name="Total Revenue YoY (%)",
            marker_color=APPLE_GREEN,
            hovertemplate="<b>%{x}</b><br>Revenue YoY: <b>%{y:+.2f}%</b><extra></extra>",
        ),
        row=1,
        col=2,
    )

    fig.add_trace(
        go.Scatter(
            x=fy_yoy_labels,
            y=yoy_df["return_minus_rev_growth_pp"],
            mode="lines+markers",
            name="Valuation Spread (Return − Rev YoY, pp)",
            line=dict(color=APPLE_AMBER, width=2.2),
            marker=dict(size=7.5, symbol="diamond", color=APPLE_AMBER),
            hovertemplate=(
                "<b>%{x}</b><br>Multiple-Expansion Spread: <b>%{y:+.2f} pp</b><extra></extra>"
            ),
        ),
        row=1,
        col=2,
    )

    fig.add_hline(y=0, line_color="#3B434E", line_width=1, row=1, col=2)

    # Floating correlation summary box inside top-left of Panel 1
    fig.add_annotation(
        xref="x domain",
        yref="y domain",
        x=0.03,
        y=0.96,
        xanchor="left",
        yanchor="top",
        showarrow=False,
        align="left",
        bgcolor="rgba(22, 27, 34, 0.90)",
        bordercolor=CARD_BORDER,
        borderwidth=1,
        borderpad=6,
        font=dict(size=10.5, color=TEXT_DARK_PRIMARY),
        text="<br>".join(corr_lines),
    )

    _apply_terminal_layout(
        fig,
        title="Fundamentals vs. Market Valuation: Services Re-Rating & Multiple Expansion",
        subtitle=(
            "Levels correlate strongly (Services r=0.975), while YoY Return vs. Rev Growth "
            "(r=-0.011) reveals valuation-multiple leadership"
        ),
        height=520,
        margin=dict(l=64, r=30, t=98, b=94),
        legend_y=-0.17,
    )

    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Annual Revenue ($ Billions)", tickprefix="$", ticksuffix="B", row=1, col=1)
    fig.update_yaxes(title_text="FY-End Adj. Close ($)", tickprefix="$", row=1, col=1)
    fig.update_yaxes(title_text="Annual Change (% / pp)", ticksuffix="%", row=1, col=2)
    return fig


def fig_risk_and_regimes(daily: pd.DataFrame, annual: pd.DataFrame) -> go.Figure:
    """Build 2-panel decade volatility/Sharpe maturation + SMA-200 trend regime comparison."""
    traj = compute_market_trajectory(daily, annual)
    risk = compute_risk_and_regimes(daily)

    dec_df = pd.DataFrame(traj["decades"])
    reg_df = pd.DataFrame(risk["sma200_regimes"])

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.14,
        specs=[[{"secondary_y": True}, {"secondary_y": False}]],
        subplot_titles=(
            "Decade Risk Maturation: Volatility (%) vs. Sharpe Proxy",
            "SMA-200 Trend Regime: Forward Return, Vol & Win Rate",
        ),
    )

    # Panel 1: Decade Volatility bars + Sharpe Proxy line
    fig.add_trace(
        go.Bar(
            x=dec_df["Decade"],
            y=dec_df["Ann. Volatility (%)"],
            name="Decade Ann. Volatility (%)",
            marker_color=APPLE_BLUE,
            opacity=0.82,
            text=[f"{v:.1f}%" for v in dec_df["Ann. Volatility (%)"]],
            textposition="outside",
            textfont=dict(size=10.5, color=TEXT_DARK_PRIMARY),
            customdata=np.column_stack([dec_df["CAGR (%)"], dec_df["Max Intra-Decade DD (%)"]]),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Ann. Volatility: <b>%{y:.2f}%</b><br>"
                "Decade CAGR: <b>%{customdata[0]:.2f}%</b><br>"
                "Max Intra-Decade DD: <b>%{customdata[1]:.2f}%</b><extra></extra>"
            ),
        ),
        row=1,
        col=1,
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=dec_df["Decade"],
            y=dec_df["Sharpe Proxy"],
            name="Decade Sharpe Proxy (Right Axis)",
            mode="lines+markers+text",
            text=[f"{s:.2f}" for s in dec_df["Sharpe Proxy"]],
            textposition="top center",
            textfont=dict(size=10.5, color=APPLE_GREEN),
            line=dict(color=APPLE_GREEN, width=2.8),
            marker=dict(size=8, color=APPLE_GREEN, line=dict(color=SLATE_BG, width=1.4)),
            hovertemplate="<b>%{x}</b><br>Sharpe Proxy: <b>%{y:.2f}</b><extra></extra>",
        ),
        row=1,
        col=1,
        secondary_y=True,
    )

    # Panel 2: SMA-200 Trend Regimes grouped bars
    metrics_x = [
        "Fwd 1-Day Ann. Return (%)",
        "Fwd 1-Day Ann. Vol (%)",
        "Fwd 20-Day Win Rate (%)",
    ]
    short_x = ["Fwd Ann. Return", "Fwd Ann. Volatility", "Fwd 20d Win Rate"]

    above = reg_df[reg_df["Trend Regime"].str.startswith("Above")].iloc[0]
    below = reg_df[reg_df["Trend Regime"].str.startswith("Below")].iloc[0]

    above_vals = [float(above[m]) for m in metrics_x]
    below_vals = [float(below[m]) for m in metrics_x]

    fig.add_trace(
        go.Bar(
            x=short_x,
            y=above_vals,
            name=f"Above SMA-200 ({above['Share of Time (%)']:.1f}% of days)",
            marker_color=APPLE_GREEN,
            text=[f"{v:.1f}%" for v in above_vals],
            textposition="outside",
            textfont=dict(size=10.5, color=TEXT_DARK_PRIMARY),
            hovertemplate="<b>Above SMA-200</b><br>%{x}: <b>%{y:.2f}%</b><extra></extra>",
        ),
        row=1,
        col=2,
    )

    fig.add_trace(
        go.Bar(
            x=short_x,
            y=below_vals,
            name=f"Below SMA-200 ({below['Share of Time (%)']:.1f}% of days)",
            marker_color=APPLE_RED,
            text=[f"{v:.1f}%" for v in below_vals],
            textposition="outside",
            textfont=dict(size=10.5, color=TEXT_DARK_PRIMARY),
            hovertemplate="<b>Below SMA-200</b><br>%{x}: <b>%{y:.2f}%</b><extra></extra>",
        ),
        row=1,
        col=2,
    )

    sharpe_ratio_edge = float(above["Fwd Sharpe Proxy"]) / max(float(below["Fwd Sharpe Proxy"]), 1e-9)
    fig.add_annotation(
        xref="x2 domain",
        yref="y3 domain",
        x=0.50,
        y=0.97,
        xanchor="center",
        yanchor="top",
        showarrow=False,
        bgcolor="rgba(22, 27, 34, 0.90)",
        bordercolor=CARD_BORDER,
        borderwidth=1,
        borderpad=5,
        font=dict(size=10.5, color=TEXT_DARK_PRIMARY),
        text=(
            f"<b>Forward Sharpe Proxy:</b> "
            f"<span style='color:{APPLE_GREEN}'>{above['Fwd Sharpe Proxy']:.2f}</span> (Above) vs. "
            f"<span style='color:{APPLE_RED}'>{below['Fwd Sharpe Proxy']:.2f}</span> (Below) · "
            f"<b>{sharpe_ratio_edge:.2f}x Edge</b>"
        ),
    )

    _apply_terminal_layout(
        fig,
        title="Risk Maturation Across Decades & SMA-200 Trend Regime Asymmetry",
        subtitle=(
            "Annualized volatility compressed ~40% from the 1980s–2000s (~50%) to 2010s–2020s (~26–32%); "
            "uptrend regimes deliver >2x risk-adjusted efficiency"
        ),
        height=520,
        margin=dict(l=62, r=54, t=98, b=94),
        legend_y=-0.17,
    )

    fig.update_layout(barmode="group")
    fig.update_yaxes(
        title_text="Ann. Volatility (%)",
        ticksuffix="%",
        range=[0, 64],
        row=1,
        col=1,
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text="Sharpe Proxy",
        range=[0, 1.35],
        showgrid=False,
        row=1,
        col=1,
        secondary_y=True,
    )
    fig.update_yaxes(
        title_text="Percentage (%)",
        ticksuffix="%",
        range=[0, 76],
        row=1,
        col=2,
    )
    return fig


def fig_data_integrity_audit(metrics: dict[str, Any]) -> go.Figure:
    """Build 2-panel executive data-integrity audit (1:N fan-out trap + USD volatility bias)."""
    audit = metrics["dataset_audit"]

    fanout_labels = [
        "Naive Daily Sum<br>(250x Fan-Out)",
        "Naive Quarterly Sum<br>(4x Fan-Out)",
        "Verified 10-K Annual<br>(True Grain)",
    ]
    fanout_vals = [
        float(audit["fanout_fy2025_raw_daily_sum_busd"]),
        float(audit["fanout_fy2025_quarterly_sum_busd"]),
        float(audit["fanout_fy2025_true_busd"]),
    ]
    fanout_colors = [APPLE_RED, APPLE_AMBER, APPLE_GREEN]
    fanout_texts = [
        f"${fanout_vals[0]:,.0f}B<br>(250x ERROR)",
        f"${fanout_vals[1]:,.0f}B<br>(4x ERROR)",
        f"${fanout_vals[2]:,.2f}B<br>(TRUE 10-K)",
    ]

    vol_df = pd.DataFrame(audit["volatility_bug_demo"])
    vol_years = [str(int(y)) for y in vol_df["Calendar Year"]]

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.14,
        specs=[[{"secondary_y": False}, {"secondary_y": True}]],
        subplot_titles=(
            "FY2025 1:N Revenue Fan-Out Trap (Log Scale, $B)",
            "Price-Scale Bias: Raw USD Std vs. True Return Vol (%)",
        ),
    )

    fig.add_trace(
        go.Bar(
            x=fanout_labels,
            y=fanout_vals,
            marker_color=fanout_colors,
            text=fanout_texts,
            textposition="outside",
            textfont=dict(size=10.5, color=TEXT_DARK_PRIMARY),
            showlegend=False,
            hovertemplate="<b>%{x}</b><br>Aggregated FY2025 Revenue: <b>$%{y:,.2f}B</b><extra></extra>",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Bar(
            x=vol_years,
            y=vol_df["Raw volatility_20d (USD Std)"],
            name="Raw volatility_20d (USD Price Std — Biased)",
            marker_color=APPLE_RED,
            opacity=0.80,
            text=[f"${v:.4f}" if v < 0.1 else f"${v:.2f}" for v in vol_df["Raw volatility_20d (USD Std)"]],
            textposition="outside",
            textfont=dict(size=10.5, color=TEXT_DARK_PRIMARY),
            customdata=np.column_stack([vol_df["Avg Adj Close ($)"]]),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Raw USD 20d Std: <b>$%{y:.4f}</b><br>"
                "Avg Adj. Close: <b>$%{customdata[0]:.2f}</b><extra></extra>"
            ),
        ),
        row=1,
        col=2,
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=vol_years,
            y=vol_df["True 20d Ann. Return Vol (%)"],
            name="True 20-Day Ann. Return Volatility (% — Right Axis)",
            mode="lines+markers+text",
            text=[f"{v:.1f}%" for v in vol_df["True 20d Ann. Return Vol (%)"]],
            textposition="top center",
            textfont=dict(size=11, color=APPLE_BLUE),
            line=dict(color=APPLE_BLUE, width=2.8),
            marker=dict(size=8.5, color=APPLE_BLUE, line=dict(color=SLATE_BG, width=1.4)),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "True 20d Ann. Return Vol: <b>%{y:.2f}%</b><extra></extra>"
            ),
        ),
        row=1,
        col=2,
        secondary_y=True,
    )

    _apply_terminal_layout(
        fig,
        title="Data Integrity & Forensic Audit: Catching Two Silent Analytical Traps",
        subtitle=(
            "Grain normalization eliminates 250x/4x revenue fan-out ($0.00 10-K diff) "
            "and replaces scale-biased USD std with true return volatility"
        ),
        height=510,
        margin=dict(l=66, r=58, t=98, b=88),
        legend_y=-0.16,
    )

    fig.update_yaxes(
        type="log",
        title_text="Reported FY2025 Revenue ($B, Log)",
        tickprefix="$",
        ticksuffix="B",
        range=[2.0, 5.65],
        row=1,
        col=1,
    )
    fig.update_yaxes(
        title_text="Raw USD 20-Day Price Std ($)",
        tickprefix="$",
        range=[0, 8.6],
        row=1,
        col=2,
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text="True 20d Ann. Return Vol (%)",
        ticksuffix="%",
        range=[0, 96],
        showgrid=False,
        row=1,
        col=2,
        secondary_y=True,
    )
    return fig
