"""Overview Dashboard page for AdFusion."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

import plotly.graph_objects as go
import streamlit as st

from frontend.components.cards import render_metric_card
from frontend.components.charts import (
    create_category_pie,
    create_ctr_chart,
    create_revenue_chart,
    create_revenue_trend,
)

# ── Mock data generators (used when backend is unavailable) ────────────


def _mock_campaigns() -> list[dict]:
    """Return realistic mock campaign data for the dashboard."""
    random.seed(42)
    categories = ["Technology", "Fashion", "Health", "Finance", "Food", "Automotive"]
    objectives = ["awareness", "consideration", "conversion", "retention"]
    statuses = ["active", "active", "active", "paused", "completed"]
    campaigns = []
    for i in range(12):
        impressions = random.randint(50_000, 500_000)
        clicks = int(impressions * random.uniform(0.01, 0.06))
        spend = round(random.uniform(1000, 25000), 2)
        revenue = round(spend * random.uniform(0.8, 4.5), 2)
        campaigns.append(
            {
                "campaign_id": f"camp_{i + 1:03d}",
                "campaign_name": f"Campaign {chr(65 + i)} - {random.choice(categories)}",
                "impressions": impressions,
                "clicks": clicks,
                "conversions": int(clicks * random.uniform(0.02, 0.12)),
                "spend": spend,
                "revenue": revenue,
                "ctr": round(clicks / impressions, 4) if impressions else 0,
                "roas": round(revenue / spend, 2) if spend else 0,
                "category": random.choice(categories),
                "objective": random.choice(objectives),
                "status": random.choice(statuses),
                "budget_remaining": round(random.uniform(500, 15000), 2),
            }
        )
    return campaigns


def _mock_recent_decisions() -> list[dict]:
    """Return mock recent ad decisions."""
    now = datetime.utcnow()
    decisions = []
    for i in range(8):
        decisions.append(
            {
                "timestamp": (now - timedelta(minutes=random.randint(1, 120))).strftime(
                    "%Y-%m-%d %H:%M"
                ),
                "ad_id": f"ad_{random.randint(100, 999)}",
                "campaign": f"Campaign {chr(65 + random.randint(0, 11))}",
                "score": round(random.uniform(0.6, 0.98), 3),
                "latency_ms": round(random.uniform(8, 45), 1),
                "revenue": round(random.uniform(0.05, 2.50), 2),
            }
        )
    decisions.sort(key=lambda d: d["timestamp"], reverse=True)
    return decisions


def render() -> None:
    """Render the Overview Dashboard page."""
    # ── Page Header ────────────────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-page-title">Overview Dashboard</div>'
        '<div class="adfusion-page-subtitle">Real-time insights across all AdFusion campaigns and decisions.</div>',
        unsafe_allow_html=True,
    )

    campaigns = _mock_campaigns()
    recent = _mock_recent_decisions()

    total_revenue = sum(c["revenue"] for c in campaigns)
    avg_ctr = sum(c["ctr"] for c in campaigns) / len(campaigns)
    avg_latency = random.uniform(18, 35)
    active_campaigns = sum(1 for c in campaigns if c["status"] == "active")

    # ── Top KPI Row ────────────────────────────────────────────────────
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    with k1:
        render_metric_card("Total Campaigns", str(len(campaigns)), "+2 this week", "📋")
    with k2:
        render_metric_card("Total Revenue", f"${total_revenue:,.0f}", "+14.3%", "💰")
    with k3:
        render_metric_card("Avg CTR", f"{avg_ctr * 100:.2f}%", "+0.8%", "🖱️")
    with k4:
        render_metric_card("Avg Latency", f"{avg_latency:.1f}ms", "-3.2ms", "⚡")
    with k5:
        render_metric_card("Active Ads", str(active_campaigns), f"of {len(campaigns)}", "📢")
    with k6:
        render_metric_card("Model Accuracy", "94.7%", "+1.2%", "🎯")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts Row ─────────────────────────────────────────────────────
    chart_left, chart_right = st.columns(2)

    with chart_left:
        with st.container(border=True):
            st.markdown("**Campaign Performance**")
            fig_revenue = create_revenue_chart(
                sorted(campaigns, key=lambda c: c["revenue"], reverse=True)[:8]
            )
            st.plotly_chart(fig_revenue, use_container_width=True, key="overview_rev_bar")

    with chart_right:
        with st.container(border=True):
            st.markdown("**Revenue Trend**")
            random.seed(42)
            base_date = datetime.utcnow() - timedelta(days=30)
            dates = [(base_date + timedelta(days=i)).strftime("%b %d") for i in range(30)]
            base_rev = 3000
            trend_revenues = [
                base_rev + i * 50 + random.uniform(-300, 300) for i in range(30)
            ]
            fig_trend = create_revenue_trend(dates, trend_revenues)
            st.plotly_chart(fig_trend, use_container_width=True, key="overview_rev_trend")

    # ── Second Charts Row ──────────────────────────────────────────────
    chart2_left, chart2_right = st.columns(2)

    with chart2_left:
        with st.container(border=True):
            st.markdown("**Campaign Categories**")
            cats: dict[str, int] = {}
            for c in campaigns:
                cats[c["category"]] = cats.get(c["category"], 0) + 1
            fig_cat = create_category_pie(cats)
            st.plotly_chart(fig_cat, use_container_width=True, key="overview_cat_pie")

    with chart2_right:
        with st.container(border=True):
            st.markdown("**CTR by Campaign**")
            fig_ctr = create_ctr_chart(
                sorted(campaigns, key=lambda c: c["ctr"], reverse=True)[:8]
            )
            st.plotly_chart(fig_ctr, use_container_width=True, key="overview_ctr_bar")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Recent Decisions Table ─────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">🕐</span> Recent Decisions</div>',
        unsafe_allow_html=True,
    )

    st.dataframe(
        recent,
        column_config={
            "timestamp": st.column_config.TextColumn("Time"),
            "ad_id": st.column_config.TextColumn("Ad ID"),
            "campaign": st.column_config.TextColumn("Campaign"),
            "score": st.column_config.NumberColumn("Score", format="%.3f"),
            "latency_ms": st.column_config.NumberColumn("Latency (ms)", format="%.1f"),
            "revenue": st.column_config.NumberColumn("Revenue", format="$%.2f"),
        },
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── System Health ──────────────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">🩺</span> System Health</div>',
        unsafe_allow_html=True,
    )

    h1, h2, h3, h4 = st.columns(4)
    with h1:
        st.metric(label="SLM Latency", value="12.3ms", delta="-1.2ms")
    with h2:
        st.metric(label="LLM Latency", value="28.7ms", delta="+0.5ms")
    with h3:
        st.metric(label="Budget Engine", value="Healthy", delta=None)
    with h4:
        st.metric(label="Uptime", value="99.97%", delta="+0.01%")
