"""Pipeline Explorer page for AdFusion."""

from __future__ import annotations

import random

import plotly.graph_objects as go
import streamlit as st

from frontend.components.cards import render_pipeline_stage
from frontend.components.charts import (
    create_latency_chart,
    create_rules_heatmap,
    create_score_comparison,
)


def _mock_pipeline_data() -> dict:
    """Generate mock pipeline exploration data."""
    random.seed(33)

    stage_latencies = {
        "candidate_generation": round(random.uniform(1.5, 4.0), 1),
        "slm_filtering": round(random.uniform(8.0, 18.0), 1),
        "business_rules": round(random.uniform(2.0, 6.0), 1),
        "llm_reranking": round(random.uniform(15.0, 32.0), 1),
        "budget_optimization": round(random.uniform(1.0, 3.5), 1),
        "final_selection": round(random.uniform(0.5, 2.0), 1),
    }

    model_usage = {
        "SLM Calls": random.randint(800, 1500),
        "LLM Calls": random.randint(200, 500),
        "Cache Hits": random.randint(100, 400),
        "Rule Evaluations": random.randint(2000, 5000),
    }

    # Ads for rule heatmap
    ad_ids = [f"ad_{i:03d}" for i in range(1, 9)]
    rule_names = [
        "budget_threshold",
        "quality_gate",
        "frequency_cap",
        "status_check",
        "target_audience",
        "brand_safety",
    ]
    rules_data = []
    for aid in ad_ids:
        rules = {}
        for rn in rule_names:
            rules[rn] = random.random() > 0.2
        rules_data.append({"ad_id": aid, "rules": rules})

    # SLM vs LLM score comparison
    score_comparison = []
    for i in range(8):
        slm = round(random.uniform(0.3, 0.95), 3)
        llm = round(slm * random.uniform(0.7, 1.3), 3)
        llm = min(1.0, max(0.0, llm))
        combined = round(slm * 0.4 + llm * 0.6, 3)
        score_comparison.append(
            {
                "ad_id": f"ad_{i + 1:03d}",
                "slm_score": slm,
                "llm_score": llm,
                "combined_score": combined,
            }
        )

    return {
        "stage_latencies": stage_latencies,
        "model_usage": model_usage,
        "rules_data": rules_data,
        "score_comparison": score_comparison,
    }


def _create_pipeline_sankey() -> go.Figure:
    """Create a Sankey diagram showing the ad decision pipeline flow."""
    fig = go.Figure(
        go.Sankey(
            arrangement="snap",
            node=dict(
                pad=20,
                thickness=25,
                line=dict(color="#30363d", width=1),
                label=[
                    "Candidates (8)",
                    "SLM Filter",
                    "Business Rules",
                    "LLM Rerank",
                    "Budget Opt",
                    "Winner",
                    "Eliminated (SLM)",
                    "Eliminated (Rules)",
                ],
                color=["#58a6ff", "#bc8cff", "#d29922", "#58a6ff", "#39d2c0", "#3fb950", "#f85149", "#f85149"],
            ),
            link=dict(
                source=[0, 0, 1, 1, 2, 2, 3, 3, 4],
                target=[1, 6, 2, 7, 3, 7, 4, 5, 5],
                value=[5, 3, 4, 1, 4, 0, 4, 1, 4],
                color=[
                    "rgba(88,166,255,0.3)",
                    "rgba(248,81,73,0.2)",
                    "rgba(188,140,255,0.3)",
                    "rgba(248,81,73,0.2)",
                    "rgba(210,153,34,0.3)",
                    "rgba(248,81,73,0.1)",
                    "rgba(88,166,255,0.3)",
                    "rgba(63,185,80,0.4)",
                    "rgba(57,210,192,0.3)",
                ],
            ),
        )
    )
    dark_layout = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e6edf3", size=13, family="Inter, sans-serif"),
        margin=dict(l=20, r=20, t=40, b=20),
    )
    fig.update_layout(**dark_layout)
    fig.update_layout(title=dict(text="Pipeline Flow Diagram", font=dict(size=16)))
    return fig


def render() -> None:
    """Render the Pipeline Explorer page."""
    st.markdown(
        '<div class="adfusion-page-title">Pipeline Explorer</div>'
        '<div class="adfusion-page-subtitle">Visualize the ad decision pipeline flow, latency, and model performance.</div>',
        unsafe_allow_html=True,
    )

    data = _mock_pipeline_data()

    # ── Pipeline Flow Diagram ──────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">🔀</span> Pipeline Flow</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        fig_sankey = _create_pipeline_sankey()
        st.plotly_chart(fig_sankey, use_container_width=True, key="pipeline_sankey")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Stage-by-Stage Latency ─────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">⏱️</span> Stage Latency Breakdown</div>',
        unsafe_allow_html=True,
    )

    latency_cols = st.columns(6)
    stage_order = [
        "candidate_generation",
        "slm_filtering",
        "business_rules",
        "llm_reranking",
        "budget_optimization",
        "final_selection",
    ]
    total_latency = sum(data["stage_latencies"].values())

    for i, stage in enumerate(stage_order):
        latency = data["stage_latencies"].get(stage, 0)
        pct = (latency / total_latency * 100) if total_latency else 0
        status = "warning" if latency > 25 else "success"
        with latency_cols[i]:
            render_pipeline_stage(stage, latency, status)

    st.markdown(
        f'<div style="text-align:center;margin-top:10px;font-size:14px;color:#8b949e;">'
        f'Total: <span style="color:#58a6ff;font-weight:700;">{total_latency:.1f} ms</span></div>',
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    chart_cols = st.columns(2)

    with chart_cols[0]:
        with st.container(border=True):
            st.markdown("**Latency Distribution**")
            fig_latency = create_latency_chart(data["stage_latencies"])
            st.plotly_chart(fig_latency, use_container_width=True, key="pipeline_latency")

    with chart_cols[1]:
        with st.container(border=True):
            st.markdown("**SLM vs LLM Scores**")
            fig_scores = create_score_comparison(data["score_comparison"])
            st.plotly_chart(fig_scores, use_container_width=True, key="pipeline_scores")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Model Usage Statistics ─────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">🤖</span> Model Usage Statistics</div>',
        unsafe_allow_html=True,
    )

    usage_cols = st.columns(4)
    for i, (label, count) in enumerate(data["model_usage"].items()):
        with usage_cols[i]:
            st.metric(label=label, value=f"{count:,}")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Business Rules Heatmap ─────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">📏</span> Business Rules Pass/Fail</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        fig_heatmap = create_rules_heatmap(data["rules_data"])
        st.plotly_chart(fig_heatmap, use_container_width=True, key="pipeline_heatmap")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Latency Budget Analysis ────────────────────────────────────────
    st.markdown(
        '<div class="adfusion-section-header"><span class="section-icon">🎯</span> Latency Budget Analysis</div>',
        unsafe_allow_html=True,
    )

    max_budget_ms = 50.0
    used_pct = (total_latency / max_budget_ms * 100) if max_budget_ms else 0
    remaining_ms = max(0, max_budget_ms - total_latency)

    lb1, lb2, lb3 = st.columns(3)
    with lb1:
        st.metric("Latency Budget", f"{max_budget_ms:.0f}ms")
    with lb2:
        st.metric("Used", f"{total_latency:.1f}ms", f"{used_pct:.1f}%")
    with lb3:
        st.metric("Remaining", f"{remaining_ms:.1f}ms", "headroom")

    if used_pct > 100:
        st.error(f"⚠️ Pipeline exceeds latency budget by {used_pct - 100:.1f}%!")
    elif used_pct > 80:
        st.warning(f"⚠️ Pipeline using {used_pct:.1f}% of latency budget — consider optimization.")
    else:
        st.success(f"✅ Pipeline within latency budget ({used_pct:.1f}% used).")
