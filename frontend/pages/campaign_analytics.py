"""Campaign Analytics page for AdFusion."""

from __future__ import annotations

import random

import streamlit as st

from frontend.components.charts import (
    create_budget_utilization_chart,
    create_category_pie,
    create_ctr_chart,
    create_device_donut,
)


def _mock_campaigns() -> list[dict]:
    """Generate mock campaign data for analytics."""
    random.seed(99)
    categories = ["Technology", "Fashion", "Health", "Finance", "Food", "Automotive", "Travel", "Gaming"]
    objectives = ["awareness", "consideration", "conversion", "retention"]
    statuses = ["active", "active", "active", "active", "paused", "completed"]
    campaigns = []
    for i in range(15):
        impressions = random.randint(30_000, 800_000)
        clicks = int(impressions * random.uniform(0.012, 0.065))
        conversions = int(clicks * random.uniform(0.03, 0.15))
        spend = round(random.uniform(800, 35000), 2)
        revenue = round(spend * random.uniform(0.7, 5.0), 2)
        cat = random.choice(categories)
        campaigns.append(
            {
                "campaign_id": f"camp_{i + 1:03d}",
                "campaign_name": f"Campaign {chr(65 + i)} — {cat}",
                "category": cat,
                "objective": random.choice(objectives),
                "status": random.choice(statuses),
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
                "spend": spend,
                "revenue": revenue,
                "ctr": round(clicks / impressions, 4) if impressions else 0,
                "roas": round(revenue / spend, 2) if spend else 0,
                "budget_remaining": round(random.uniform(200, 20000), 2),
                "device_split": {
                    "mobile": random.randint(30, 60),
                    "desktop": random.randint(20, 45),
                    "tablet": random.randint(5, 20),
                },
            }
        )
    return campaigns


def render() -> None:
    """Render the Campaign Analytics page."""
    st.markdown(
        '<div class="adfusion-page-title">Campaign Analytics</div>'
        '<div class="adfusion-page-subtitle">Deep-dive into campaign performance, distribution, and budget efficiency.</div>',
        unsafe_allow_html=True,
    )

    campaigns = _mock_campaigns()

    # ── Performance Table ──────────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">📋</span> Campaign Performance</div>',
        unsafe_allow_html=True,
    )

    table_data = []
    for c in campaigns:
        table_data.append(
            {
                "Campaign": c["campaign_name"],
                "Status": c["status"],
                "Category": c["category"],
                "Objective": c["objective"],
                "Impressions": c["impressions"],
                "Clicks": c["clicks"],
                "Conversions": c["conversions"],
                "CTR": c["ctr"],
                "Spend": c["spend"],
                "Revenue": c["revenue"],
                "ROAS": c["roas"],
            }
        )

    st.dataframe(
        table_data,
        column_config={
            "Impressions": st.column_config.NumberColumn("Impressions", format="%d"),
            "Clicks": st.column_config.NumberColumn("Clicks", format="%d"),
            "Conversions": st.column_config.NumberColumn("Conversions", format="%d"),
            "CTR": st.column_config.NumberColumn("CTR", format="%.2f%%"),
            "Spend": st.column_config.NumberColumn("Spend", format="$%.2f"),
            "Revenue": st.column_config.NumberColumn("Revenue", format="$%.2f"),
            "ROAS": st.column_config.NumberColumn("ROAS", format="%.2fx"),
        },
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts Row 1: CTR + Category ──────────────────────────────────
    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            st.markdown("**CTR Distribution**")
            sorted_by_ctr = sorted(campaigns, key=lambda c: c["ctr"], reverse=True)
            fig_ctr = create_ctr_chart(sorted_by_ctr[:10])
            st.plotly_chart(fig_ctr, use_container_width=True, key="analytics_ctr")

    with c2:
        with st.container(border=True):
            st.markdown("**Campaign Category Breakdown**")
            cats: dict[str, int] = {}
            for c in campaigns:
                cats[c["category"]] = cats.get(c["category"], 0) + 1
            fig_cat = create_category_pie(cats)
            st.plotly_chart(fig_cat, use_container_width=True, key="analytics_cat")

    # ── Charts Row 2: Budget + Device ─────────────────────────────────
    c3, c4 = st.columns(2)

    with c3:
        with st.container(border=True):
            st.markdown("**Budget Utilization**")
            fig_budget = create_budget_utilization_chart(
                sorted(campaigns, key=lambda c: c["spend"], reverse=True)[:10]
            )
            st.plotly_chart(fig_budget, use_container_width=True, key="analytics_budget")

    with c4:
        with st.container(border=True):
            st.markdown("**Device Distribution**")
            total_devices: dict[str, int] = {}
            for c in campaigns:
                for dev, count in c.get("device_split", {}).items():
                    total_devices[dev] = total_devices.get(dev, 0) + count
            fig_device = create_device_donut(total_devices)
            st.plotly_chart(fig_device, use_container_width=True, key="analytics_device")

    # ── Summary Metrics ────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">📊</span> Summary Metrics</div>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    total_impressions = sum(c["impressions"] for c in campaigns)
    total_clicks = sum(c["clicks"] for c in campaigns)
    total_spend = sum(c["spend"] for c in campaigns)
    total_rev = sum(c["revenue"] for c in campaigns)
    avg_ctr = total_clicks / total_impressions if total_impressions else 0

    with m1:
        st.metric("Total Impressions", f"{total_impressions:,}")
    with m2:
        st.metric("Total Clicks", f"{total_clicks:,}")
    with m3:
        st.metric("Total Spend", f"${total_spend:,.0f}")
    with m4:
        st.metric("Total Revenue", f"${total_rev:,.0f}")
    with m5:
        st.metric("Avg CTR", f"{avg_ctr * 100:.2f}%")
