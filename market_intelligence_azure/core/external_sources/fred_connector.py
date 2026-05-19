"""
core/external_sources/fred_connector.py
---------------------------------------
Pulls economic indicator data from the FRED API (Federal Reserve Economic Data)
and converts it into the master_dataset.json record format.

Relevant series for Komatsu market intelligence:
  TTLCONS   — Total Construction Spending (USD millions, monthly)
  INDPRO    — Industrial Production Index (monthly)
  NAPM      — ISM Manufacturing PMI (monthly)
  PCU333120333120 — PPI: Construction Machinery & Equipment (monthly)
  WPU101    — PPI: Iron & Steel (monthly)
  DCOILWTICO — Crude Oil Price WTI (daily → resampled monthly)
  UNRATE    — US Unemployment Rate (monthly, macro context)

Free API key registration: https://fred.stlouisfed.org/docs/api/api_key.html
"""

import os
from datetime import datetime, date
from dotenv import load_dotenv

load_dotenv()

# ------------------------------------------------------------------
# Series to pull — maps FRED series_id → human label + KPI field
# ------------------------------------------------------------------
SERIES_CONFIG = {
    "TTLCONS": {
        "label": "Total Construction Spending",
        "unit": "USD millions",
        "kpi_field": "demand_index",   # proxy for construction demand
    },
    "INDPRO": {
        "label": "Industrial Production Index",
        "unit": "Index 2017=100",
        "kpi_field": "demand_index",
    },
    "NAPM": {
        "label": "ISM Manufacturing PMI",
        "unit": "Index",
        "kpi_field": "demand_index",
    },
    "PCU333120333120": {
        "label": "PPI: Construction Machinery & Equipment",
        "unit": "Index 1982=100",
        "kpi_field": "cost_index",
    },
    "WPU101": {
        "label": "PPI: Iron & Steel",
        "unit": "Index 1982=100",
        "kpi_field": "cost_index",
    },
    "DCOILWTICO": {
        "label": "Crude Oil Price (WTI)",
        "unit": "USD per barrel",
        "kpi_field": "cost_index",
    },
}

# Which series to pull by default (keep focused for POC)
DEFAULT_SERIES = ["TTLCONS", "INDPRO", "NAPM", "PCU333120333120"]


def fetch_series(
    series_ids: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict]:
    """
    Fetch one or more FRED series and return a list of master_dataset records,
    one per series per observation period (monthly).

    Args:
        series_ids:  List of FRED series IDs. Defaults to DEFAULT_SERIES.
        start_date:  ISO date string e.g. "2023-01-01". Defaults to 2 years ago.
        end_date:    ISO date string e.g. "2026-04-01". Defaults to today.

    Returns:
        List of record dicts compatible with BlobStorageClient.upsert_report_record()
    """
    try:
        from fredapi import Fred
    except ImportError:
        raise ImportError("fredapi is required. Run: pip install fredapi")

    api_key = os.getenv("FRED_API_KEY")
    if not api_key or api_key == "your_fred_api_key_here":
        raise ValueError("FRED_API_KEY not set in .env — get a free key at https://fred.stlouisfed.org/docs/api/api_key.html")

    fred = Fred(api_key=api_key)
    series_ids = series_ids or DEFAULT_SERIES

    if start_date is None:
        from dateutil.relativedelta import relativedelta
        start_date = (date.today() - relativedelta(years=2)).strftime("%Y-%m-%d")
    if end_date is None:
        end_date = date.today().strftime("%Y-%m-%d")

    records = []
    for series_id in series_ids:
        try:
            records.extend(_series_to_records(fred, series_id, start_date, end_date))
        except Exception as e:
            # Don't fail the whole batch if one series errors
            print(f"[FRED] Warning: could not fetch {series_id}: {e}")

    return records


def _series_to_records(fred, series_id: str, start_date: str, end_date: str) -> list[dict]:
    """Convert a single FRED series into a list of monthly master_dataset records."""
    import pandas as pd

    config = SERIES_CONFIG.get(series_id, {"label": series_id, "unit": "", "kpi_field": "demand_index"})

    data = fred.get_series(series_id, observation_start=start_date, observation_end=end_date)
    if data is None or data.empty:
        return []

    # Resample to monthly if needed (e.g. daily oil prices)
    data = data.resample("ME").last().dropna()

    records = []
    for obs_date, value in data.items():
        period = obs_date.strftime("%Y-%m")
        report_id = f"fred_{series_id.lower()}_{period}"

        record = {
            "report_id": report_id,
            "date": period,
            "region": "United States",
            "report_title": f"{config['label']} ({period})",
            "source": "FRED",
            "series_id": series_id,
            "metrics": {
                "revenue": None,
                "revenue_unit": None,
                "market_share": None,
                "demand_index": None,
                "cost_index": None,
                "units_sold": None,
                "operating_margin": None,
                "yoy_growth": None,
                config["kpi_field"]: round(float(value), 2),
            },
            "key_themes": [f"{config['label']}: {round(float(value), 2)} {config['unit']}"],
            "risks": [],
            "opportunities": [],
            "insights": {},
        }
        records.append(record)

    return records


def available_series() -> dict:
    """Return the dict of all configured series (for UI display)."""
    return {sid: cfg["label"] for sid, cfg in SERIES_CONFIG.items()}
