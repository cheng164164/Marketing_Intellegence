"""
pages/upload.py
---------------
Insight Analyzer — upload reports, then explore per-report KPIs,
trends, themes, risks and opportunities in one place.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from core.blob_storage import BlobStorageClient
from core.external_sources import fred_connector
from core.processor import process_report
from core.trend_engine import (
    TRACKED_METRICS,
    build_dataframe,
    build_scorecard,
    compute_changes,
)

METRIC_LABELS = {
    "revenue": "Revenue",
    "market_share": "Market Share (%)",
    "demand_index": "Demand Index",
    "cost_index": "Cost Index",
    "units_sold": "Units Sold",
    "operating_margin": "Operating Margin (%)",
    "yoy_growth": "YoY Growth (%)",
}


def render():
    st.markdown(
        "<h2 style='margin:0 0 0.25rem 0;'>Insight Analyzer</h2>"
        "<p style='color:#6b7280; margin-bottom:1.5rem;'>Upload a report to extract KPIs and insights, then explore trends across all reports.</p>",
        unsafe_allow_html=True,
    )

    storage = BlobStorageClient()
    records = _load_records(storage)

    # Two-column layout: upload panel left, report list right
    col_upload, col_history = st.columns([1, 1], gap="large")

    with col_upload:
        _render_upload_panel()

    with col_history:
        _render_report_list(records)

    # External data sources section
    st.divider()
    _render_fred_panel(storage)

    # If records exist, show the deep-dive section below
    if records:
        st.divider()
        _render_deep_dive(records)


# ------------------------------------------------------------------
# FRED external data panel
# ------------------------------------------------------------------

def _render_fred_panel(storage: BlobStorageClient):
    """Card for pulling FRED economic indicators into the dataset."""
    with st.expander("&#127757;&nbsp;&nbsp;External Data Sources — FRED (Federal Reserve)", expanded=False):
        st.markdown(
            "<p style='color:#6b7280; font-size:0.9rem; margin-bottom:1rem;'>"
            "Pull macroeconomic indicators from the Federal Reserve's FRED database directly into your dataset."
            "</p>",
            unsafe_allow_html=True,
        )

        all_series = fred_connector.available_series()
        selected_ids = st.multiselect(
            "Series to pull",
            options=list(all_series.keys()),
            default=fred_connector.DEFAULT_SERIES,
            format_func=lambda s: f"{s} — {all_series[s]}",
        )

        c_start, c_end = st.columns(2)
        with c_start:
            start_date = st.date_input("Start date", value=None, help="Leave blank to default to 2 years ago")
        with c_end:
            end_date = st.date_input("End date", value=None, help="Leave blank to default to today")

        if st.button("Pull Latest FRED Data", type="primary", disabled=not selected_ids):
            with st.spinner("Fetching from FRED..."):
                try:
                    records = fred_connector.fetch_series(
                        series_ids=selected_ids,
                        start_date=start_date.strftime("%Y-%m-%d") if start_date else None,
                        end_date=end_date.strftime("%Y-%m-%d") if end_date else None,
                    )
                    if not records:
                        st.warning("No data returned. Check your date range or API key.")
                    else:
                        for rec in records:
                            storage.upsert_report_record(rec)
                        st.success(f"Pulled {len(records)} observations across {len(selected_ids)} series.")
                        st.rerun()
                except ValueError as e:
                    st.error(str(e))
                    st.markdown(
                        "Get a free FRED API key at [fred.stlouisfed.org](https://fred.stlouisfed.org/docs/api/api_key.html), "
                        "then add it to your `.env` file as `FRED_API_KEY=<your_key>`."
                    )
                except Exception as e:
                    st.error(f"FRED pull failed: {e}")


# ------------------------------------------------------------------
# Upload panel
# ------------------------------------------------------------------

def _render_upload_panel():
    st.markdown(
        "<div class='widget-card'>"
        "<div class='widget-header'>&#128196;&nbsp;&nbsp;Upload New Report</div>"
        "<div class='widget-body'>",
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["pdf", "csv", "pptx"],
        help="Supported: PDF, CSV, PPTX",
        label_visibility="collapsed",
    )
    report_id_input = st.text_input(
        "Report ID (optional)",
        placeholder="e.g. 2026_Q1 — leave blank to auto-generate",
    )

    if uploaded_file:
        st.caption(f"Ready: **{uploaded_file.name}** — {uploaded_file.size:,} bytes")
        if st.button("Analyze Report", type="primary"):
            report_id = report_id_input.strip() or None
            with st.spinner("Extracting KPIs and generating insights..."):
                try:
                    record = process_report(
                        file_bytes=uploaded_file.getvalue(),
                        file_name=uploaded_file.name,
                        report_id=report_id,
                    )
                    st.success(f"Done! Report ID: `{record['report_id']}`")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed: {e}")

    st.markdown("</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------
# Report history list
# ------------------------------------------------------------------

def _render_report_list(records: list[dict]):
    st.markdown(
        "<div class='widget-card'>"
        "<div class='widget-header'>&#128203;&nbsp;&nbsp;Processed Reports</div>"
        "<div class='widget-body'>",
        unsafe_allow_html=True,
    )

    if not records:
        st.caption("No reports processed yet.")
        st.markdown("</div></div>", unsafe_allow_html=True)
        return

    for r in reversed(records):  # newest first
        metrics = r.get("metrics", {})
        has_revenue = metrics.get("revenue") is not None
        rev_str = f"  ·  Revenue: {metrics['revenue']:,.1f}" if has_revenue else ""
        st.markdown(
            f"<div style='padding:0.5rem 0; border-bottom:1px solid #f3f4f6;'>"
            f"<div style='font-weight:600; color:#1a1f2e; font-size:0.9rem;'>{r.get('report_title', r.get('report_id', ''))}</div>"
            f"<div style='color:#6b7280; font-size:0.8rem;'>{r.get('date','—')}  ·  {r.get('region','—')}{rev_str}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("</div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------
# Deep-dive: per-report explorer + cross-report trends
# ------------------------------------------------------------------

def _render_deep_dive(records: list[dict]):
    st.markdown(
        "<h3 style='margin-bottom:0.25rem;'>Explore Reports</h3>"
        "<p style='color:#6b7280; margin-bottom:1rem; font-size:0.9rem;'>Select a report to review extracted KPIs, themes and insights — or view cross-report trends below.</p>",
        unsafe_allow_html=True,
    )

    report_options = {f"{r.get('date','—')} — {r.get('report_title', r.get('report_id',''))}": r for r in reversed(records)}
    selected_label = st.selectbox("Select report", options=list(report_options.keys()))
    selected = report_options[selected_label]

    tab_kpis, tab_themes, tab_insights, tab_trends = st.tabs(
        ["📊 KPIs", "🔑 Themes & Risks", "💡 Insights", "📈 Trends"]
    )

    # ---- KPIs tab ----
    with tab_kpis:
        metrics = selected.get("metrics", {})
        available = [(m, v) for m, v in metrics.items() if v is not None and m in METRIC_LABELS]
        if available:
            cols = st.columns(min(len(available), 4))
            for i, (m, v) in enumerate(available):
                cols[i % 4].metric(METRIC_LABELS[m], f"{v:,.1f}" if isinstance(v, float) else f"{v:,}")
        else:
            st.info("No numeric metrics were extracted from this report.")

        with st.expander("Raw extracted data"):
            st.json(selected)

    # ---- Themes & Risks tab ----
    with tab_themes:
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Key Themes**")
            for t in selected.get("key_themes", []):
                st.markdown(f"- {t}")
        with c2:
            st.markdown("**Risks**")
            for r in selected.get("risks", []):
                st.markdown(
                    f"<div class='risk-item warn'>{r}</div>",
                    unsafe_allow_html=True,
                )
        with c3:
            st.markdown("**Opportunities**")
            for o in selected.get("opportunities", []):
                st.markdown(
                    f"<div class='risk-item opp'>{o}</div>",
                    unsafe_allow_html=True,
                )

    # ---- Insights tab ----
    with tab_insights:
        insights = selected.get("insights", {})
        if not insights:
            st.info("No insights available for this report.")
        else:
            st.info(insights.get("executive_summary", ""))
            st.write(insights.get("trend_commentary", ""))
            actions = insights.get("recommended_actions", [])
            if actions:
                st.markdown("**Recommended Actions**")
                for i, a in enumerate(actions, 1):
                    st.markdown(f"**{i}.** {a}")

    # ---- Trends tab ----
    with tab_trends:
        if len(records) < 2:
            st.info("Upload at least 2 reports to see cross-report trends.")
        else:
            df = build_dataframe(records)
            df = compute_changes(df)
            available_metrics = [m for m in TRACKED_METRICS if m in df.columns and df[m].notna().any()]
            if not available_metrics:
                st.info("No shared numeric metrics across reports yet.")
            else:
                selected_metrics = st.multiselect(
                    "Metrics to chart",
                    options=available_metrics,
                    default=available_metrics[:2],
                    format_func=lambda m: METRIC_LABELS.get(m, m),
                )
                for metric in selected_metrics:
                    chart_df = df[["date", metric]].dropna()
                    if chart_df.empty:
                        continue
                    fig = px.line(
                        chart_df,
                        x="date",
                        y=metric,
                        markers=True,
                        title=METRIC_LABELS.get(metric, metric),
                        labels={"date": "Period", metric: METRIC_LABELS.get(metric, metric)},
                    )
                    fig.update_layout(
                        paper_bgcolor="#ffffff",
                        plot_bgcolor="#ffffff",
                        font=dict(color="#6b7280"),
                        margin=dict(l=10, r=10, t=40, b=10),
                        height=280,
                        xaxis=dict(showgrid=False, color="#9ca3af"),
                        yaxis=dict(showgrid=True, gridcolor="#f3f4f6", color="#9ca3af"),
                    )
                    st.plotly_chart(fig, width="stretch")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _load_records(storage: BlobStorageClient) -> list[dict]:
    try:
        return storage.load_master_dataset()
    except Exception as e:
        st.error(f"Could not load records: {e}")
        return []

    if "insights" in record:
        st.divider()
        st.subheader("Generated Insights")
        insights = record["insights"]
        st.write("**Executive Summary**")
        st.info(insights.get("executive_summary", ""))
        st.write("**Trend Commentary**")
        st.write(insights.get("trend_commentary", ""))
