"""Apple Inc. (AAPL) Financial Analysis — Modular Python & ANSI SQL Analytics Package."""

from apple_analytics import config, etl, metrics, sql_runner

__version__ = "2.0.0"

__all__ = [
    "__version__",
    "config",
    "etl",
    "metrics",
    "sql_runner",
]
