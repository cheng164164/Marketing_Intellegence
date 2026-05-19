"""
pages/dashboard.py
------------------
Tab 1: Executive Dashboard — widget-grid layout.
Each section is a styled card. Supports named per-user views.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.blob_storage import BlobStorageClient
from core.trend_engine import (
    TRACKED_METRICS,
    build_dataframe,
    build_scorecard,
    get_latest_insights,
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

DEFAULT_VIEW = {
    "metrics": TRACKED_METRICS,
    "show_summary": True,
    "show_scorecard": True,
    "show_charts": True,
    "show_warnings": True,
    "show_actions": True,
}

# ------------------------------------------------------------------
# Card HTML helpers
# ------------------------------------------------------------------

def _card_open(title: str, icon: str = "") -> str:
    label = f"{icon}&nbsp;&nbsp;{title}" if icon else title
    return f"""
<div class="widget-card">
  <div class="widget-header">{label}</div>
  <div class="widget-body">
"""

def _card_close() -> str:
    return "</div></div>"

def _card(title: str, icon: str, body_html: str) -> str:
    return _card_open(title, icon) + body_html + _card_close()


# ------------------------------------------------------------------
# Main render
# ------------------------------------------------------------------

def render():
    # Page title row
    col_title, col_view, col_refresh = st.columns([4, 3, 1])
    col_title.markdown(
        "<h2 style='margin:0; color:#1a1f2e;'>Executive Dashboard</h2>",
        unsafe_allow_html=True,
    )
    if col_refresh.button("🔄", help="Refresh data"):
        st.rerun()

    try:
        _render_content(col_view)
    except Exception as e:
        st.error(f"Dashboard error: {e}")
        import traceback
        st.code(traceback.format_exc())


def _render_content(col_view):
    storage = BlobStorageClient()
    records = _load_records(storage)
    if not records:
        st.markdown(
            _card("No Data", "📭",
                  "<p style='color:#9ca3af;'>Upload a report in <b>Upload</b> to populate this dashboard.</p>"),
            unsafe_allow_html=True,
        )
        return

    df = build_dataframe(records)
    all_available_metrics = [m for m in TRACKED_METRICS if m in df.columns and df[m].notna().any()]

    # View selector lives in the title row
    view_config = _render_view_selector(col_view, storage, all_available_metrics)
    selected_metrics = [m for m in view_config.get("metrics", all_available_metrics) if m in all_available_metrics]

    # Date range filter
    df = _apply_date_filter(df)

    full_scorecard = build_scorecard(df)
    scorecard = [s for s in full_scorecard if s["metric"] in selected_metrics]
    insights = get_latest_insights(records)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # Row 1: KPI metric cards (one card per metric)
    # ------------------------------------------------------------------
    if scorecard:
        n = len(scorecard)
        cols = st.columns(min(n, 4))
        for i, item in enumerate(scorecard[:4]):
            with cols[i]:
                _render_kpi_widget(item)
        if n > 4:
            cols2 = st.columns(min(n - 4, 4))
            for i, item in enumerate(scorecard[4:]):
                with cols2[i]:
                    _render_kpi_widget(item)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # Row 2: Executive Summary (left 2/3) | Actions (right 1/3)
    # ------------------------------------------------------------------
    if view_config.get("show_summary") or view_config.get("show_actions"):
        col_summary, col_actions = st.columns([2, 1])

        if view_config.get("show_summary"):
            with col_summary:
                summary_html = ""
                if insights.get("executive_summary"):
                    summary_html += f"<p style='color:#e8eaf0; line-height:1.7;'>{insights['executive_summary']}</p>"
                if insights.get("trend_commentary"):
                    summary_html += f"<p style='color:#9ca3af; font-size:0.9rem; line-height:1.6; margin-top:0.5rem;'>{insights['trend_commentary']}</p>"
                st.markdown(_card("Executive Summary", "📋", summary_html or "<p style='color:#6b7280;'>No summary available.</p>"), unsafe_allow_html=True)

        if view_config.get("show_actions"):
            with col_actions:
                actions = insights.get("recommended_actions", [])
                actions_html = "".join(
                    f"<div class='action-item'><span class='action-num'>{i}</span>{a}</div>"
                    for i, a in enumerate(actions, 1)
                ) if actions else "<p style='color:#6b7280;'>No actions available.</p>"
                st.markdown(_card("Recommended Actions", "✅", actions_html), unsafe_allow_html=True)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # Row 3: Scorecard (left) | Warnings + Opportunities (right)
    # ------------------------------------------------------------------
    col_score, col_risks = st.columns([1, 1])

    if view_config.get("show_scorecard") and scorecard:
        with col_score:
            rows_html = ""
            for item in scorecard:
                qoq = f"{item['qoq_pct']:+.1f}%" if item["qoq_pct"] is not None else "—"
                clr = "#ef4444" if item["signal"] == "🔴" else ("#f59e0b" if item["signal"] == "🟡" else "#10b981")
                rows_html += f"""
                <div class='score-row'>
                    <span class='score-signal' style='color:{clr}'>{item['signal']}</span>
                    <span class='score-label'>{item['label']}</span>
                    <span class='score-val'>{_fmt(item['current_value'])}</span>
                    <span class='score-delta' style='color:{clr}'>{qoq}</span>
                </div>"""
            st.markdown(_card("Traffic Light Scorecard", "🚦", rows_html), unsafe_allow_html=True)

    if view_config.get("show_warnings"):
        with col_risks:
            warn_html = "".join(
                f"<div class='risk-item warn'>{w}</div>"
                for w in insights.get("warnings", [])
            ) or "<p style='color:#6b7280;'>No warnings.</p>"
            opp_html = "".join(
                f"<div class='risk-item opp'>{o}</div>"
                for o in insights.get("opportunities", [])
            ) or "<p style='color:#6b7280;'>No opportunities.</p>"
            combined = (
                "<div class='risk-section-title'>⚠️ Warnings</div>" + warn_html +
                "<div class='risk-section-title' style='margin-top:1rem;'>🌱 Opportunities</div>" + opp_html
            )
            st.markdown(_card("Risks & Opportunities", "🔍", combined), unsafe_allow_html=True)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # Row 4: Trend charts (2-up grid)
    # ------------------------------------------------------------------
    if view_config.get("show_charts"):
        _render_chart_widgets(df, selected_metrics)

    # ------------------------------------------------------------------
    # Raw data expander (bottom)
    # ------------------------------------------------------------------
    with st.expander("🗃️ Raw Dataset"):
        st.dataframe(df, width="stretch")

    # ------------------------------------------------------------------
    # View manager (bottom expander)
    # ------------------------------------------------------------------
    _render_view_manager(storage, all_available_metrics)


# ------------------------------------------------------------------
# KPI widget card
# ------------------------------------------------------------------

def _render_kpi_widget(item: dict):
    current = item["current_value"]
    display_value = f"{float(current):,.1f}" if current is not None else "—"
    qoq = item["qoq_pct"]
    signal = item["signal"]

    if signal == "🔴":
        accent = "#ef4444"
        bar_color = "#ef444433"
    elif signal == "🟡":
        accent = "#f59e0b"
        bar_color = "#f59e0b33"
    else:
        accent = "#10b981"
        bar_color = "#10b98133"

    delta_html = ""
    if qoq is not None:
        arrow = "▲" if qoq >= 0 else "▼"
        delta_html = f"<div class='kpi-delta' style='color:{accent}'>{arrow} {abs(qoq):.1f}% QoQ</div>"

    html = f"""
<div class="kpi-card" style="border-top: 3px solid {accent}; background: linear-gradient(135deg, #1a1f2e 60%, {bar_color} 100%);">
  <div class="kpi-label">{item['label']}</div>
  <div class="kpi-value">{display_value}</div>
  {delta_html}
  <div class="kpi-signal">{signal}</div>
</div>"""
    st.markdown(html, unsafe_allow_html=True)


# ------------------------------------------------------------------
# Trend chart widgets — 2 per row
# ------------------------------------------------------------------

def _render_chart_widgets(df: pd.DataFrame, selected_metrics: list[str]):
    available = [m for m in selected_metrics if m in df.columns and df[m].notna().any()]
    if not available:
        return
    if len(df) < 2:
        st.markdown(
            _card("KPI Trends", "📈", "<p style='color:#6b7280;'>Upload at least 2 reports to display trends.</p>"),
            unsafe_allow_html=True,
        )
        return

    pairs = [available[i:i+2] for i in range(0, len(available), 2)]
    for pair in pairs:
        cols = st.columns(len(pair))
        for col, metric in zip(cols, pair):
            with col:
                chart_df = df[["date", metric]].dropna()
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=chart_df["date"],
                    y=chart_df[metric],
                    mode="lines+markers",
                    line=dict(color="#c9a84c", width=2),
                    marker=dict(color="#c9a84c", size=7),
                    fill="tozeroy",
                    fillcolor="rgba(201,168,76,0.08)",
                ))
                fig.update_layout(
                    title=dict(text=METRIC_LABELS.get(metric, metric), font=dict(color="#1a1f2e", size=13)),
                    paper_bgcolor="#ffffff",
                    plot_bgcolor="#ffffff",
                    font=dict(color="#6b7280"),
                    margin=dict(l=10, r=10, t=40, b=10),
                    height=220,
                    xaxis=dict(showgrid=False, color="#9ca3af"),
                    yaxis=dict(showgrid=True, gridcolor="#f3f4f6", color="#9ca3af"),
                )
                st.markdown(
                    "<div class='widget-card' style='padding:0; overflow:hidden;'>",
                    unsafe_allow_html=True,
                )
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
                st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------
# View selector (compact — lives in title bar)
# ------------------------------------------------------------------

def _render_view_selector(col, storage: BlobStorageClient, available_metrics: list[str]) -> dict:
    views = storage.load_dashboard_views()
    view_names = list(views.keys())
    options = ["— Default (all KPIs) —"] + view_names
    with col:
        selected = st.selectbox(
            "View",
            options=options,
            key="active_view_select",
            label_visibility="collapsed",
        )
    if selected and selected != "— Default (all KPIs) —":
        return views[selected]
    return DEFAULT_VIEW

def _apply_date_filter(df: pd.DataFrame) -> pd.DataFrame:
    """Render a date range selector in the sidebar and filter the DataFrame."""
    if df.empty:
        return df
    dates = sorted(df["date"].dropna().unique().tolist())
    if len(dates) < 2:
        return df
    with st.sidebar:
        st.markdown(
            "<div style='color:#c8ccd8; font-size:0.75rem; font-weight:600; "
            "letter-spacing:0.07em; text-transform:uppercase; margin: 1rem 0 0.4rem 0;'>Date Range</div>",
            unsafe_allow_html=True,
        )
        start, end = st.select_slider(
            "Period",
            options=dates,
            value=(dates[0], dates[-1]),
            label_visibility="collapsed",
        )
    return df[(df["date"] >= start) & (df["date"] <= end)]

def _render_view_manager(storage: BlobStorageClient, available_metrics: list[str]):
    views = storage.load_dashboard_views()
    view_names = list(views.keys())

    with st.expander("📐 Manage Views"):
        tab_create, tab_delete = st.tabs(["Create / Edit View", "Delete View"])

        with tab_create:
            edit_existing = st.selectbox(
                "Edit existing (or leave blank for new)",
                options=[""] + view_names,
                key="edit_view_select",
            )
            prefill = views.get(edit_existing, DEFAULT_VIEW) if edit_existing else DEFAULT_VIEW
            new_name = st.text_input(
                "View name",
                value=edit_existing or "",
                placeholder="e.g. CFO View, Sales View",
            )
            sel_metrics = st.multiselect(
                "KPIs to display",
                options=available_metrics,
                default=[m for m in prefill.get("metrics", available_metrics) if m in available_metrics],
                format_func=lambda m: METRIC_LABELS.get(m, m),
            )
            c1, c2 = st.columns(2)
            show_summary   = c1.checkbox("Executive Summary",        value=prefill.get("show_summary", True))
            show_scorecard = c1.checkbox("Traffic Light Scorecard",   value=prefill.get("show_scorecard", True))
            show_charts    = c2.checkbox("Trend Charts",              value=prefill.get("show_charts", True))
            show_warnings  = c2.checkbox("Warnings & Opportunities",  value=prefill.get("show_warnings", True))
            show_actions   = c1.checkbox("Recommended Actions",       value=prefill.get("show_actions", True))
            if st.button("💾 Save View", type="primary", disabled=not new_name or not sel_metrics):
                storage.upsert_dashboard_view(new_name, {
                    "metrics": sel_metrics,
                    "show_summary": show_summary,
                    "show_scorecard": show_scorecard,
                    "show_charts": show_charts,
                    "show_warnings": show_warnings,
                    "show_actions": show_actions,
                })
                st.success(f"View **{new_name}** saved!")
                st.rerun()

        with tab_delete:
            if not view_names:
                st.caption("No views to delete.")
            else:
                del_name = st.selectbox("Select view to delete", options=view_names, key="del_view_select")
                if st.button("🗑️ Delete View", type="secondary"):
                    storage.delete_dashboard_view(del_name)
                    st.success(f"Deleted.")
                    st.rerun()


# ------------------------------------------------------------------
# Utilities
# ------------------------------------------------------------------

def _load_records(storage: BlobStorageClient) -> list[dict]:
    try:
        return storage.load_master_dataset()
    except Exception as e:
        st.error(f"Could not load data from Blob Storage: {e}")
        return []


def _fmt(val) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return "—"
    if isinstance(val, float):
        return f"{val:,.1f}"
    return f"{val:,}"

