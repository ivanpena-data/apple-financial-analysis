"""
Pytest verification suite for the Apple Financial Analysis interactive dashboards:
- Plotly 6.3 chart factory (`apple_analytics.charts`)
- Standalone HTML executive dashboard builder (`src/build_dashboard.py`)
- Interactive Streamlit app smoke test (`streamlit.testing.v1.AppTest`)
- Zero-Excel / zero-openpyxl compliance guardrails
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import plotly.graph_objects as go
import pytest
from streamlit.testing.v1 import AppTest

from apple_analytics.charts import (
    fig_data_integrity_audit,
    fig_fiscal_seasonality,
    fig_fundamental_vs_market,
    fig_price_and_drawdown,
    fig_risk_and_regimes,
    fig_segment_revenue_mix,
    fig_services_transformation,
)
from apple_analytics.config import (
    DATA_PROCESSED_DIR,
    KEY_METRICS_PATH,
    OUTPUTS_DIR,
    ROOT_DIR,
)
from apple_analytics.metrics import compute_all_metrics, load_processed_data

# Ensure `src/` is importable for `build_dashboard`
_SRC_DIR = ROOT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from build_dashboard import DEFAULT_HTML_OUTPUT, build_executive_dashboard


@pytest.fixture(scope="module")
def processed_tables():
    return load_processed_data(DATA_PROCESSED_DIR)


@pytest.fixture(scope="module")
def metrics_dict():
    if KEY_METRICS_PATH.exists():
        return json.loads(KEY_METRICS_PATH.read_text(encoding="utf-8"))
    return compute_all_metrics(processed_dir=DATA_PROCESSED_DIR)


def test_all_plotly_chart_builders_return_non_empty_figures(processed_tables, metrics_dict):
    """Every chart builder in `charts.py` must return a populated `go.Figure`."""
    daily, quarterly, annual = processed_tables

    figures = [
        ("price_and_drawdown_default", fig_price_and_drawdown(daily)),
        (
            "price_and_drawdown_linear_minimal",
            fig_price_and_drawdown(
                daily, log_scale=False, show_sma200=False, show_milestones=False
            ),
        ),
        ("segment_revenue_mix_all", fig_segment_revenue_mix(annual)),
        (
            "segment_revenue_mix_subset",
            fig_segment_revenue_mix(annual, selected_segments=["iPhone", "Services"]),
        ),
        (
            "segment_revenue_mix_empty_fallback",
            fig_segment_revenue_mix(annual, selected_segments=[]),
        ),
        ("services_transformation", fig_services_transformation(annual)),
        ("fiscal_seasonality", fig_fiscal_seasonality(quarterly)),
        ("fundamental_vs_market", fig_fundamental_vs_market(annual)),
        ("risk_and_regimes", fig_risk_and_regimes(daily, annual)),
        ("data_integrity_audit", fig_data_integrity_audit(metrics_dict)),
    ]

    for name, fig in figures:
        assert isinstance(fig, go.Figure), f"{name} did not return a go.Figure"
        assert len(fig.data) > 0, f"{name} has zero traces"
        assert fig.layout.title.text, f"{name} is missing a chart title"


def test_build_standalone_html_dashboard(tmp_path):
    """`build_executive_dashboard` must emit a lightweight, valid interactive HTML file."""
    tmp_html = tmp_path / "apple_test_dashboard.html"
    generated = build_executive_dashboard(output_path=tmp_html)

    assert generated.exists()
    size_bytes = generated.stat().st_size
    assert size_bytes > 10_000, f"Generated HTML unexpectedly small ({size_bytes} bytes)"
    assert size_bytes < 1_048_576, f"Generated HTML exceeds 1 MB hygiene budget ({size_bytes} bytes)"

    html_text = generated.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html_text
    assert "cdn.plot.ly/plotly" in html_text

    # All 7 Plotly chart containers must be present
    for div_id in [
        "chart-overview",
        "chart-segments",
        "chart-services",
        "chart-seasonality",
        "chart-valuation",
        "chart-risk",
        "chart-audit",
    ]:
        assert div_id in html_text, f"Missing Plotly container '{div_id}' in HTML dashboard"

    # Key verified executive KPIs must appear verbatim
    for token in ["$416.2B", "6.63%", "$109.2B", "2,521x", "$286.19", "$0.00"]:
        assert token in html_text, f"Missing verified metric '{token}' in HTML dashboard"


def test_committed_html_dashboard_artifact_exists_and_valid():
    """The built artifact at `outputs/dashboard/apple_executive_dashboard.html` must be fresh & valid."""
    if not DEFAULT_HTML_OUTPUT.exists():
        build_executive_dashboard(output_path=DEFAULT_HTML_OUTPUT)

    assert DEFAULT_HTML_OUTPUT.exists()
    size_bytes = DEFAULT_HTML_OUTPUT.stat().st_size
    assert 10_000 < size_bytes < 1_048_576
    content = DEFAULT_HTML_OUTPUT.read_text(encoding="utf-8")
    assert "plotly-graph-div" in content
    assert "$416.2B" in content


def test_streamlit_app_smoke_test_no_exceptions():
    """Streamlit `AppTest` must execute `app/dashboard.py` cleanly with zero exceptions."""
    app_path = ROOT_DIR / "app" / "dashboard.py"
    assert app_path.exists()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        at = AppTest.from_file(str(app_path))
        at.run(timeout=30)

    assert not at.exception, f"Streamlit AppTest raised exceptions: {at.exception}"
    assert not at.error, f"Streamlit AppTest rendered error blocks: {at.error}"
    assert len(at.tabs) == 6, f"Expected 6 dashboard tabs, got {len(at.tabs)}"

    st_deprecations = [
        str(w.message)
        for w in caught
        if "use_container_width" in str(w.message) or "streamlit" in str(w.filename).lower()
    ]
    assert not st_deprecations, f"Streamlit deprecation warnings detected: {st_deprecations}"


def test_zero_excel_or_openpyxl_references_in_dashboard_layer():
    """Dashboard modules, config, and HTML artifact must contain zero Excel/openpyxl references."""
    forbidden = ("openpyxl", "excel", "dashboard_apple", ".xlsx")
    targets = [
        ROOT_DIR / "src" / "apple_analytics" / "charts.py",
        ROOT_DIR / ".streamlit" / "config.toml",
        ROOT_DIR / "app" / "dashboard.py",
        ROOT_DIR / "src" / "build_dashboard.py",
        OUTPUTS_DIR / "dashboard" / "apple_executive_dashboard.html",
    ]

    for path in targets:
        assert path.exists(), f"Expected deliverable missing: {path}"
        lower_text = path.read_text(encoding="utf-8").lower()
        for word in forbidden:
            assert word not in lower_text, f"Forbidden token '{word}' found in {path}"
