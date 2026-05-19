"""
app.py
------
Main Streamlit application — sidebar navigation with executive styling.
Pages: Dashboard | Upload | Chatbot
"""

import streamlit as st

st.set_page_config(
    page_title="Market Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# Custom CSS — executive styling
# ------------------------------------------------------------------
st.markdown("""
<style>
/* Sidebar — navy stays dark for contrast */
[data-testid="stSidebar"] {
    background-color: #1a1f2e;
    border-right: 1px solid #c9a84c33;
}

/* Nav button base */
div[data-testid="stSidebar"] .stButton button {
    width: 100%;
    text-align: left;
    background-color: transparent;
    color: #c8ccd8;
    border: none;
    border-radius: 6px;
    padding: 0.55rem 1rem;
    font-size: 0.95rem;
    font-weight: 400;
    letter-spacing: 0.02em;
    margin-bottom: 2px;
    transition: background 0.15s;
}

/* Hover */
div[data-testid="stSidebar"] .stButton button:hover {
    background-color: #c9a84c22;
    color: #f0e6c8;
}

/* Active page highlight */
div[data-testid="stSidebar"] .stButton button[kind="primary"] {
    background-color: #c9a84c22;
    color: #c9a84c;
    border-left: 3px solid #c9a84c;
    font-weight: 600;
}

/* Divider lines */
hr {
    border-color: #dde1ea !important;
}

/* Metric cards */
[data-testid="metric-container"] {
    background-color: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 1rem;
}

/* Dataframe header */
[data-testid="stDataFrame"] th {
    background-color: #f3f4f6 !important;
    color: #1a1f2e !important;
}

/* Plotly chart background transparency */
.js-plotly-plot .plotly .bg {
    fill: transparent !important;
}

/* ---- Widget cards ---- */
.widget-card {
    background-color: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    padding: 0;
    margin-bottom: 8px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.widget-header {
    background-color: #f3f4f6;
    color: #b8932a;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.55rem 1rem;
    border-bottom: 1px solid #e5e7eb;
}
.widget-body {
    padding: 1rem;
    color: #1a1f2e;
    font-size: 0.9rem;
    line-height: 1.6;
}

/* ---- KPI cards ---- */
.kpi-card {
    background-color: #ffffff;
    border-radius: 10px;
    border: 1px solid #e5e7eb;
    padding: 1rem 1rem 0.75rem 1rem;
    margin-bottom: 8px;
    min-height: 110px;
    position: relative;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.kpi-label {
    color: #6b7280;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    margin-bottom: 0.35rem;
}
.kpi-value {
    color: #1a1f2e;
    font-size: 1.7rem;
    font-weight: 700;
    line-height: 1.1;
}
.kpi-delta {
    font-size: 0.8rem;
    font-weight: 500;
    margin-top: 0.35rem;
}
.kpi-signal {
    position: absolute;
    top: 0.75rem;
    right: 0.85rem;
    font-size: 1.1rem;
}

/* ---- Scorecard rows ---- */
.score-row {
    display: flex;
    align-items: center;
    padding: 0.45rem 0;
    border-bottom: 1px solid #f3f4f6;
    gap: 0.6rem;
}
.score-row:last-child { border-bottom: none; }
.score-signal { font-size: 1rem; width: 1.4rem; flex-shrink: 0; }
.score-label  { flex: 1; color: #374151; font-size: 0.88rem; }
.score-val    { color: #1a1f2e; font-weight: 600; font-size: 0.9rem; min-width: 4rem; text-align: right; }
.score-delta  { font-size: 0.8rem; font-weight: 500; min-width: 4.5rem; text-align: right; }

/* ---- Risks & Opportunities ---- */
.risk-section-title {
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #9ca3af;
    margin-bottom: 0.4rem;
}
.risk-item {
    padding: 0.4rem 0.7rem;
    border-radius: 5px;
    font-size: 0.85rem;
    margin-bottom: 0.35rem;
    line-height: 1.4;
}
.risk-item.warn { background: #fef2f2; color: #b91c1c; border-left: 3px solid #ef4444; }
.risk-item.opp  { background: #f0fdf4; color: #166534; border-left: 3px solid #22c55e; }

/* ---- Action items ---- */
.action-item {
    display: flex;
    align-items: flex-start;
    gap: 0.7rem;
    padding: 0.45rem 0;
    border-bottom: 1px solid #f3f4f6;
    font-size: 0.88rem;
    color: #374151;
    line-height: 1.5;
}
.action-item:last-child { border-bottom: none; }
.action-num {
    background: #fef9ec;
    color: #b8932a;
    font-weight: 700;
    font-size: 0.78rem;
    border-radius: 50%;
    width: 1.4rem;
    height: 1.4rem;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 1px;
}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# Sidebar — logo + navigation
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        "<div style='padding: 1rem 0 0.5rem 0;'>"
        "<span style='color:#c9a84c; font-size:1.3rem; font-weight:700; letter-spacing:0.05em;'>MARKET</span>"
        "<span style='color:#e8eaf0; font-size:1.3rem; font-weight:300;'> INTELLIGENCE</span>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='color:#6b7280; font-size:0.75rem; margin-bottom:1.5rem;'>Komatsu — Executive POC</div>",
        unsafe_allow_html=True,
    )

    st.markdown("---")

    # Navigation state
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"

    nav_items = [
        ("📊", "Dashboard"),
        ("�", "Insight Analyzer"),
        ("💬", "Chatbot"),
    ]

    for icon, label in nav_items:
        is_active = st.session_state.page == label
        if st.button(
            f"{icon}  {label}",
            key=f"nav_{label}",
            type="primary" if is_active else "secondary",
        ):
            st.session_state.page = label
            st.rerun()

    st.markdown("---")
    st.markdown(
        "<div style='color:#4b5563; font-size:0.7rem; padding-top:0.5rem;'>v0.1 · POC</div>",
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------
# Page routing
# ------------------------------------------------------------------
page = st.session_state.page

if page == "Dashboard":
    from pages.dashboard import render
    render()
elif page == "Insight Analyzer":
    from pages.upload import render
    render()
elif page == "Chatbot":
    from pages.chatbot import render
    render()

