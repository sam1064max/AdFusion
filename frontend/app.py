"""AdFusion – AI-powered Federated Ad Decision Engine Dashboard.

Main Streamlit application entry point.
Run with: streamlit run frontend/app.py
"""

import sys
from pathlib import Path

import streamlit as st

# Ensure the project root is on sys.path so backend modules can be imported.
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from frontend.components.styles import COMPACT_LAYOUT_CSS, DARK_THEME_CSS  # noqa: E402
from frontend.pages import ad_decision, campaign_analytics, overview, pipeline_explorer, revenue_analysis  # noqa: E402

# ── Page config ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AdFusion",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject global CSS ──────────────────────────────────────────────────
st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)
st.markdown(COMPACT_LAYOUT_CSS, unsafe_allow_html=True)


# ── Sidebar ────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center;padding:10px 0 20px 0;">
            <span style="font-size:36px;">⚡</span>
            <div style="font-size:22px;font-weight:800;
                        background:linear-gradient(135deg,#58a6ff,#bc8cff);
                        -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                        background-clip:text;">
                AdFusion
            </div>
            <div style="font-size:11px;color:#8b949e;letter-spacing:2px;text-transform:uppercase;">
                AI Ad Decision Engine
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    page = st.radio(
        "Navigation",
        [
            "📊 Overview Dashboard",
            "🎯 Ad Decision",
            "📈 Campaign Analytics",
            "💰 Revenue Analysis",
            "🔬 Pipeline Explorer",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")

    st.markdown(
        """
        <div style="padding:10px 0;">
            <div style="font-size:11px;color:#6e7681;text-transform:uppercase;
                        letter-spacing:1px;margin-bottom:8px;font-weight:600;">
                System Status
            </div>
            <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">
                <span class="health-dot healthy"></span>
                <span style="font-size:12px;color:#8b949e;">SLM Service</span>
            </div>
            <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">
                <span class="health-dot healthy"></span>
                <span style="font-size:12px;color:#8b949e;">LLM Service</span>
            </div>
            <div style="display:flex;align-items:center;gap:6px;">
                <span class="health-dot healthy"></span>
                <span style="font-size:12px;color:#8b949e;">Budget Engine</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown(
        '<div style="text-align:center;font-size:11px;color:#6e7681;">AdFusion v1.0.0</div>',
        unsafe_allow_html=True,
    )


# ── Page router ────────────────────────────────────────────────────────
if page == "📊 Overview Dashboard":
    overview.render()
elif page == "🎯 Ad Decision":
    ad_decision.render()
elif page == "📈 Campaign Analytics":
    campaign_analytics.render()
elif page == "💰 Revenue Analysis":
    revenue_analysis.render()
elif page == "🔬 Pipeline Explorer":
    pipeline_explorer.render()

# ── Footer ─────────────────────────────────────────────────────────────
st.markdown(
    '<div class="adfusion-footer">AdFusion &mdash; AI-powered Federated Ad Decision Engine</div>',
    unsafe_allow_html=True,
)
