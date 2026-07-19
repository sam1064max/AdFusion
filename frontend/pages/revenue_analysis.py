"""Revenue Analysis page for AdFusion."""

from __future__ import annotations

import random
from datetime import datetime, timedelta

import streamlit as st

from frontend.components.cards import render_metric_card
from frontend.components.charts import (
    create_revenue_chart,
    create_revenue_trend,
    create_roas_chart,
)


def _mock_campaigns() -> list[dict]:
    """Generate mock campaign data focused on revenue metrics."""
    random.seed(77)
    categories = ["Technology", "Fashion", "Health", "Finance", "Food", "Automotive", "Travel"]
    campaigns = []
    for i in range(10):
        spend = round(random.uniform(1500, 30000), 2)
        revenue = round(spend * random.uniform(0.8, 5.5), 2)
        impressions = random.randint(50_000, 600_000)
        clicks = int(impressions * random.uniform(0.015, 0.06))
        cat = random.choice(categories)
        campaigns.append(
            {
                "campaign_id": f"camp_{i + 1:03d}",
                "campaign_name": f"Campaign {chr(65 + i)} — {cat}",
                "category": cat,
                "impressions": impressions,
                "clicks": clicks,
                "spend": spend,
                "revenue": revenue,
                "roas": round(revenue / spend, 2) if spend else 0,
                "ctr": round(clicks / impressions, 4) if impressions else 0,
                "budget_remaining": round(random.uniform(500, 15000), 2),
                "revenue_lift": round(random.uniform(-5, 35), 1),
            }
        )
    return campaigns


def _mock_revenue_trend() -> tuple[list[str], list[float]]:
    """Generate a 30-day revenue trend."""
    random.seed(55)
    base_date = datetime.utcnow() - timedelta(days=30)
    dates = [(base_date + timedelta(days=i)).strftime("%b %d") for i in range(30)]
    base = 2800
    revenues = [base + i * 60 + random.uniform(-400, 400) for i in range(30)]
    return dates, revenues


def render() -> None:
    """Render the Revenue Analysis page."""
    st.markdown(
        '<div class="adfusion-page-title">Revenue Analysis</div>'
        '<div class="adfusion-page-subtitle">Revenue performance, ROAS trends, and budget efficiency metrics.</div>',
        unsafe_allow_html=True,
    )

    campaigns = _mock_campaigns()
    total_revenue = sum(c["revenue"] for c in campaigns)
    total_spend = sum(c["spend"] for c in campaigns)
    avg_roas = total_revenue / total_spend if total_spend else 0
    avg_lift = sum(c.get("revenue_lift", 0) for c in campaigns) / len(campaigns)

    # ── Top KPIs ───────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card("Total Revenue", f"${total_revenue:,.0f}", "+18.2%", "💰")
    with k2:
        render_metric_card("Total Spend", f"${total_spend:,.0f}", "+5.1%", "💸")
    with k3:
        render_metric_card("Avg ROAS", f"{avg_roas:.2f}x", "+0.3x", "📈")
    with k4:
        render_metric_card("Avg Revenue Lift", f"{avg_lift:+.1f}%", "", "🚀")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Revenue by Campaign ────────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">📊</span> Revenue Breakdown</div>',
        unsafe_allow_html=True,
    )

    rev_col, roas_col = st.columns(2)

    with rev_col:
        with st.container(border=True):
            st.markdown("**Revenue by Campaign**")
            sorted_by_rev = sorted(campaigns, key=lambda c: c["revenue"], reverse=True)
            fig_rev = create_revenue_chart(sorted_by_rev)
            st.plotly_chart(fig_rev, use_container_width=True, key="rev_by_campaign")

    with roas_col:
        with st.container(border=True):
            st.markdown("**ROAS by Campaign**")
            sorted_by_roas = sorted(campaigns, key=lambda c: c["roas"], reverse=True)
            fig_roas = create_roas_chart(sorted_by_roas)
            st.plotly_chart(fig_roas, use_container_width=True, key="roas_chart")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Revenue Trend ──────────────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">📈</span> Revenue Trend (30 Days)</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        dates, revenues = _mock_revenue_trend()
        fig_trend = create_revenue_trend(dates, revenues)
        st.plotly_chart(fig_trend, use_container_width=True, key="rev_trend")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Revenue Lift Analysis ──────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">🚀</span> Revenue Lift Analysis</div>',
        unsafe_allow_html=True,
    )

    lift_data = []
    for c in sorted(campaigns, key=lambda x: x.get("revenue_lift", 0), reverse=True):
        lift_data.append(
            {
                "Campaign": c["campaign_name"],
                "Spend": f"${c['spend']:,.2f}",
                "Revenue": f"${c['revenue']:,.2f}",
                "ROAS": f"{c['roas']:.2f}x",
                "Revenue Lift": f"{c.get('revenue_lift', 0):+.1f}%",
            }
        )

    st.dataframe(
        lift_data,
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Budget Efficiency Metrics ──────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">⚙️</span> Budget Efficiency</div>',
        unsafe_allow_html=True,
    )

    eff1, eff2, eff3, eff4 = st.columns(4)

    with eff1:
        st.metric(
            label="Cost per Click",
            value=f"${total_spend / sum(c['clicks'] for c in campaigns):.2f}",
            delta="-$0.12",
        )
    with eff2:
        st.metric(
            label="Cost per Conversion",
            value=f"${total_spend / max(1, sum(int(c['clicks'] * 0.08) for c in campaigns)):.2f}",
            delta="-$2.40",
        )
    with eff3:
        st.metric(
            label="Revenue per Impression",
            value=f"${total_revenue / max(1, sum(c['impressions'] for c in campaigns)) * 1000:.4f}",
            delta="+$0.0012",
        )
    with eff4:
        st.metric(
            label="Budget Utilization",
            value=f"{sum(c['spend'] for c in campaigns) / max(1, sum(c['spend'] + c['budget_remaining'] for c in campaigns)) * 100:.1f}%",
            delta="+3.2%",
        )
