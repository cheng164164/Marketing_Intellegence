"""
core/trend_engine.py
--------------------
Loads master_dataset.json, computes QoQ/YoY changes,
and applies traffic light logic for the dashboard.
"""

import pandas as pd


# ------------------------------------------------------------------
# Metrics that we track for trends and traffic lights
# ------------------------------------------------------------------
TRACKED_METRICS = [
    "revenue",
    "market_share",
    "demand_index",
    "cost_index",
    "units_sold",
    "operating_margin",
    "yoy_growth",
]

# Traffic light thresholds (applied to QoQ % change)
# Positive metrics: growth is good
POSITIVE_METRICS = {"revenue", "market_share", "demand_index", "units_sold", "operating_margin", "yoy_growth"}
# Cost metrics: growth is bad
NEGATIVE_METRICS = {"cost_index"}

RED_THRESHOLD = -5.0    # % change worse than this → 🔴
AMBER_THRESHOLD = 0.0   # % change between red and this → 🟡
# Above amber → 🟢


def build_dataframe(records: list[dict]) -> pd.DataFrame:
    """
    Flatten a list of KPI records into a tidy DataFrame.
    Each row = one report, columns = date + all tracked metrics.
    """
    rows = []
    for r in records:
        row = {
            "report_id": r.get("report_id", ""),
            "date": r.get("date", ""),
            "region": r.get("region", ""),
            "report_title": r.get("report_title", ""),
        }
        metrics = r.get("metrics", {})
        for m in TRACKED_METRICS:
            row[m] = metrics.get(m)
        rows.append(row)

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df = df.sort_values("date").reset_index(drop=True)
    return df


def compute_changes(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add QoQ (quarter-on-quarter) percentage change columns for each tracked metric.
    New columns are named: <metric>_qoq_pct
    """
    if df.empty or len(df) < 2:
        for m in TRACKED_METRICS:
            df[f"{m}_qoq_pct"] = None
        return df

    for m in TRACKED_METRICS:
        if m in df.columns:
            df[f"{m}_qoq_pct"] = df[m].pct_change(fill_method=None) * 100
    return df


def traffic_light(metric_name: str, qoq_pct: float | None) -> str:
    """
    Return a traffic light emoji for a metric given its QoQ % change.
    Returns "⚪" when data is unavailable.
    """
    if qoq_pct is None or pd.isna(qoq_pct):
        return "⚪"

    if metric_name in NEGATIVE_METRICS:
        # For cost: increase is bad
        if qoq_pct > abs(RED_THRESHOLD):
            return "🔴"
        elif qoq_pct > 0:
            return "🟡"
        else:
            return "🟢"
    else:
        # For positive metrics: decrease is bad
        if qoq_pct < RED_THRESHOLD:
            return "🔴"
        elif qoq_pct < AMBER_THRESHOLD:
            return "🟡"
        else:
            return "🟢"


def build_scorecard(df: pd.DataFrame) -> list[dict]:
    """
    Build a scorecard list for the latest report period.
    Each entry: { metric, label, current_value, previous_value, qoq_pct, signal }
    """
    if df.empty:
        return []

    df = compute_changes(df)
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else None

    labels = {
        "revenue": "Revenue",
        "market_share": "Market Share (%)",
        "demand_index": "Demand Index",
        "cost_index": "Cost Index",
        "units_sold": "Units Sold",
        "operating_margin": "Operating Margin (%)",
        "yoy_growth": "YoY Growth (%)",
    }

    scorecard = []
    for m in TRACKED_METRICS:
        current_val = latest.get(m)
        if pd.isna(current_val) if current_val is not None else True:
            continue  # skip metrics with no data in latest period

        qoq_pct = latest.get(f"{m}_qoq_pct")
        prev_val = prev[m] if prev is not None else None

        scorecard.append({
            "metric": m,
            "label": labels.get(m, m),
            "current_value": current_val,
            "previous_value": prev_val if prev_val is not None and not pd.isna(prev_val) else None,
            "qoq_pct": round(float(qoq_pct), 1) if qoq_pct is not None and not pd.isna(qoq_pct) else None,
            "signal": traffic_light(m, qoq_pct if qoq_pct is not None else None),
        })

    return scorecard


def get_latest_insights(records: list[dict]) -> dict:
    """Return the insights dict from the most recent record, or empty dict."""
    if not records:
        return {}
    # Records are sorted by date; take the last one
    return records[-1].get("insights", {})
