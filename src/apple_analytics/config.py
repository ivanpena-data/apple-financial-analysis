"""Centralized paths, institutional visual tokens, and analytical constants."""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Repository & Artifact Paths
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
SQL_DIR = ROOT_DIR / "sql"
OUTPUTS_DIR = ROOT_DIR / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"
DASHBOARD_DIR = ROOT_DIR / "app"

RAW_CSV_PATH = DATA_RAW_DIR / "aapl_master_enriched.csv"
DAILY_CSV_PATH = DATA_PROCESSED_DIR / "aapl_daily_clean.csv"
QUARTERLY_CSV_PATH = DATA_PROCESSED_DIR / "aapl_quarterly_clean.csv"
ANNUAL_CSV_PATH = DATA_PROCESSED_DIR / "aapl_annual_clean.csv"
KEY_METRICS_PATH = OUTPUTS_DIR / "key_metrics.json"
SQL_SUMMARY_PATH = OUTPUTS_DIR / "sql_verification_summary.json"

# ---------------------------------------------------------------------------
# Financial & Unit Constants
# ---------------------------------------------------------------------------
TRADING_DAYS_PER_YEAR = 252
USD_TO_MILLIONS = 1_000_000.0

# ---------------------------------------------------------------------------
# Institutional Apple-Inspired Color Tokens (Dark & Light Themes)
# ---------------------------------------------------------------------------
SLATE_BG = "#0E1117"
CARD_BG = "#161B22"
CARD_BORDER = "#30363D"
LIGHT_BG = "#FFFFFF"
SURFACE_LIGHT = "#F5F5F7"
GRID_LIGHT = "#E5E5EA"
GRID_DARK = "#262C36"
TEXT_DARK_PRIMARY = "#F5F5F7"

APPLE_SLATE = "#1D1D1F"
APPLE_BLUE = "#0071E3"
APPLE_GREEN = "#34C759"
APPLE_AMBER = "#FF9F0A"
APPLE_PURPLE = "#AF52DE"
APPLE_RED = "#FF453A"
APPLE_RED_LIGHT = "#FF3B30"
MUTED_GRAY = "#86868B"
MUTED_SLATE = "#6E6E73"

PALETTE: dict[str, str] = {
    "slate_bg": SLATE_BG,
    "card_bg": CARD_BG,
    "card_border": CARD_BORDER,
    "light_bg": LIGHT_BG,
    "surface": SURFACE_LIGHT,
    "grid": GRID_LIGHT,
    "grid_dark": GRID_DARK,
    "text_dark": TEXT_DARK_PRIMARY,
    "slate": APPLE_SLATE,
    "blue": APPLE_BLUE,
    "green": APPLE_GREEN,
    "amber": APPLE_AMBER,
    "orange": APPLE_AMBER,
    "purple": APPLE_PURPLE,
    "red": APPLE_RED,
    "red_light": APPLE_RED_LIGHT,
    "muted": MUTED_GRAY,
    "muted_slate": MUTED_SLATE,
}

# ---------------------------------------------------------------------------
# Product Segment Metadata & Color Maps
# ---------------------------------------------------------------------------
SEGMENT_SPECS: list[tuple[str, str, str]] = [
    ("iPhone", "revenue_iphone_musd", "share_iphone_pct"),
    ("Services", "revenue_services_musd", "share_services_pct"),
    ("Wearables", "revenue_wearables_musd", "share_wearables_pct"),
    ("Mac", "revenue_mac_musd", "share_mac_pct"),
    ("iPad", "revenue_ipad_musd", "share_ipad_pct"),
]

SEGMENT_DISPLAY_NAMES: dict[str, str] = {
    "iPhone": "iPhone",
    "Services": "Services",
    "Wearables": "Wearables, Home & Accessories",
    "Mac": "Mac",
    "iPad": "iPad",
}

SEGMENT_COLORS: dict[str, str] = {
    "iPhone": APPLE_BLUE,
    "Services": APPLE_GREEN,
    "Wearables": APPLE_AMBER,
    "Mac": APPLE_PURPLE,
    "iPad": APPLE_RED,
}

SEGMENT_COLORS_LIGHT: dict[str, str] = {
    "iPhone": APPLE_BLUE,
    "Services": APPLE_GREEN,
    "Wearables": APPLE_AMBER,
    "Mac": APPLE_PURPLE,
    "iPad": APPLE_RED_LIGHT,
}

# ---------------------------------------------------------------------------
# Historical Product Milestones & Crisis Drawdown Windows
# ---------------------------------------------------------------------------
APPLE_MILESTONES: list[dict[str, str]] = [
    {
        "date": "1980-12-12",
        "label": "IPO ($0.10 adj.)",
        "era": "PC Pioneer",
        "description": "Apple Computer goes public on NASDAQ.",
    },
    {
        "date": "1997-07-09",
        "label": "Steve Jobs Returns (1997)",
        "era": "Turnaround",
        "description": "Steve Jobs returns to lead Apple's product and balance-sheet turnaround.",
    },
    {
        "date": "2001-10-23",
        "label": "iPod Launch (2001)",
        "era": "Digital Hub",
        "description": "iPod and iTunes establish Apple's consumer ecosystem flywheel.",
    },
    {
        "date": "2007-06-29",
        "label": "iPhone Launch (2007)",
        "era": "Mobile Computing",
        "description": "Original iPhone launches, catalyzing two decades of scale expansion.",
    },
    {
        "date": "2015-04-24",
        "label": "Apple Watch & Services Push (2015)",
        "era": "Ecosystem & Services",
        "description": "Wearables category launch alongside accelerating recurring Services mix.",
    },
    {
        "date": "2020-11-10",
        "label": "Apple Silicon M1 (2020)",
        "era": "Apple Silicon & AI",
        "description": "Transition to custom in-house ARM silicon across Mac and iPad lines.",
    },
    {
        "date": "2025-12-02",
        "label": "All-Time High Close ($286.19)",
        "era": "Apple Silicon & AI",
        "description": "Peak split- and dividend-adjusted closing price in dataset window.",
    },
]

CRISIS_WINDOWS: list[tuple[str, str, str]] = [
    ("1987 Black Monday", "1987-01-01", "1988-06-30"),
    ("1990s Pre-Jobs Crisis", "1991-01-01", "1998-06-30"),
    ("Dot-Com Bust (2000–2003)", "2000-01-01", "2003-12-31"),
    ("2008 Global Financial Crisis", "2007-10-01", "2009-06-30"),
    ("2012–2013 Hardware Cycle", "2012-09-01", "2013-12-31"),
    ("2018 Q4 Market Selloff", "2018-09-01", "2019-06-30"),
    ("2020 COVID-19 Shock", "2020-01-01", "2020-06-30"),
    ("2022–2023 Rate-Hike Cycle", "2022-01-01", "2023-06-30"),
    ("2025 Macro/Tariff Pullback", "2024-12-01", "2026-01-23"),
]

SQL_FILES: list[str] = [
    "01_schema_and_quality_checks.sql",
    "02_executive_kpis_and_segments.sql",
    "03_seasonality_and_risk.sql",
    "04_fundamental_vs_market.sql",
]
