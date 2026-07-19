"""Reusable Plotly chart functions for the AdFusion dashboard."""

from __future__ import annotations

from typing import Any

import plotly.express as px
import plotly.graph_objects as go
from plotly.graph_objects import Figure

_DARK_LAYOUT: dict[str, Any] = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#e6edf3", family="Inter, sans-serif"),
    xaxis=dict(gridcolor="rgba(48,54,61,0.6)", zerolinecolor="rgba(48,54,61,0.6)"),
    yaxis=dict(gridcolor="rgba(48,54,61,0.6)", zerolinecolor="rgba(48,54,61,0.6)"),
    margin=dict(l=40, r=20, t=50, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#8b949e")),
    hoverlabel=dict(bgcolor="#1c2333", font_size=13, font_color="#e6edf3"),
)


def _apply_dark(fig: Figure) -> Figure:
    """Apply dark-theme layout to a Plotly figure."""
    fig.update_layout(**_DARK_LAYOUT)
    return fig


def create_waterfall_chart(data: dict[str, Any]) -> Figure:
    """Create a waterfall chart showing the ad selection pipeline filtering.

    Args:
        data: Dict with keys: candidate_count, after_slm, after_rules, winner_count.
              Each value is an integer count of ads remaining at that stage.

    Returns:
        A Plotly Figure with a waterfall-style bar chart.
    """
    stages = ["Candidates", "After SLM", "After Rules", "Winner"]
    values = [
        data.get("candidate_count", 0),
        data.get("after_slm", 0),
        data.get("after_rules", 0),
        data.get("winner_count", 0),
    ]
    colors = ["#58a6ff", "#bc8cff", "#d29922", "#3fb950"]

    fig = go.Figure(
        go.Waterfall(
            name="Pipeline",
            orientation="v",
            measure=["absolute", "relative", "relative", "total"],
            x=stages,
            y=[values[0], -(values[0] - values[1]), -(values[1] - values[2]), 0],
            textposition="outside",
            text=[str(v) for v in values],
            connector=dict(line=dict(color="#30363d", width=1)),
            increasing=dict(marker=dict(color="#58a6ff")),
            decreasing=dict(marker=dict(color="#f85149")),
            totals=dict(marker=dict(color="#3fb950")),
        )
    )
    fig.update_layout(
        title=dict(text="Pipeline Filtering Waterfall", font=dict(size=16)),
        showlegend=False,
        height=380,
    )
    return _apply_dark(fig)


def create_revenue_chart(campaigns: list[dict[str, Any]]) -> Figure:
    """Create a horizontal bar chart of revenue by campaign.

    Args:
        campaigns: List of dicts with keys 'campaign_name' and 'revenue'.

    Returns:
        A Plotly horizontal bar Figure.
    """
    if not campaigns:
        fig = go.Figure()
        fig.update_layout(title="Revenue by Campaign (No Data)")
        return _apply_dark(fig)

    names = [c["campaign_name"] for c in campaigns]
    revenues = [c["revenue"] for c in campaigns]

    fig = px.bar(
        x=revenues,
        y=names,
        orientation="h",
        text_auto="$,.0f",
        color=revenues,
        color_continuous_scale=["#1a3a5c", "#58a6ff", "#3fb950"],
    )
    fig.update_layout(
        title=dict(text="Revenue by Campaign", font=dict(size=16)),
        xaxis_title="Revenue ($)",
        yaxis_title="",
        height=max(300, len(campaigns) * 45),
        coloraxis_showscale=False,
    )
    return _apply_dark(fig)


def create_ctr_chart(campaigns: list[dict[str, Any]]) -> Figure:
    """Create a bar chart of CTR by campaign.

    Args:
        campaigns: List of dicts with keys 'campaign_name' and 'ctr'.

    Returns:
        A Plotly bar Figure.
    """
    if not campaigns:
        fig = go.Figure()
        fig.update_layout(title="CTR by Campaign (No Data)")
        return _apply_dark(fig)

    names = [c["campaign_name"] for c in campaigns]
    ctrs = [c["ctr"] * 100 for c in campaigns]

    fig = px.bar(
        x=names,
        y=ctrs,
        text_auto=".2f",
        color=ctrs,
        color_continuous_scale=["#f85149", "#d29922", "#3fb950"],
    )
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    fig.update_layout(
        title=dict(text="Click-Through Rate by Campaign", font=dict(size=16)),
        xaxis_title="",
        yaxis_title="CTR (%)",
        height=380,
        coloraxis_showscale=False,
    )
    return _apply_dark(fig)


def create_latency_chart(stages: dict[str, float]) -> Figure:
    """Create a bar chart of per-stage latency.

    Args:
        stages: Dict mapping stage names to latency in ms.

    Returns:
        A Plotly bar Figure.
    """
    if not stages:
        fig = go.Figure()
        fig.update_layout(title="Latency Breakdown (No Data)")
        return _apply_dark(fig)

    labels = [s.replace("_", " ").title() for s in stages.keys()]
    values = list(stages.values())

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            text=[f"{v:.1f}ms" for v in values],
            textposition="outside",
            marker=dict(
                color=values,
                colorscale=[[0, "#3fb950"], [0.5, "#d29922"], [1, "#f85149"]],
                line=dict(width=0),
            ),
        )
    )
    fig.update_layout(
        title=dict(text="Stage Latency Breakdown", font=dict(size=16)),
        xaxis_title="",
        yaxis_title="Latency (ms)",
        height=380,
    )
    return _apply_dark(fig)


def create_score_comparison(
    ads: list[dict[str, Any]],
) -> Figure:
    """Create a grouped bar chart comparing SLM and LLM scores.

    Args:
        ads: List of dicts with keys 'ad_id', 'slm_score', 'llm_score'.

    Returns:
        A Plotly grouped bar Figure.
    """
    if not ads:
        fig = go.Figure()
        fig.update_layout(title="Score Comparison (No Data)")
        return _apply_dark(fig)

    ad_ids = [a["ad_id"] for a in ads]
    slm_scores = [a.get("slm_score", 0) for a in ads]
    llm_scores = [a.get("llm_score", 0) for a in ads]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="SLM Score",
            x=ad_ids,
            y=slm_scores,
            marker_color="#58a6ff",
            text=[f"{s:.3f}" for s in slm_scores],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="LLM Score",
            x=ad_ids,
            y=llm_scores,
            marker_color="#bc8cff",
            text=[f"{s:.3f}" for s in llm_scores],
            textposition="outside",
        )
    )
    fig.update_layout(
        title=dict(text="SLM vs LLM Score Comparison", font=dict(size=16)),
        barmode="group",
        xaxis_title="Ad ID",
        yaxis_title="Score",
        height=380,
    )
    return _apply_dark(fig)


def create_revenue_trend(dates: list[str], revenues: list[float]) -> Figure:
    """Create a line chart of revenue over time.

    Args:
        dates: List of date strings.
        revenues: Corresponding revenue values.

    Returns:
        A Plotly line Figure with an area fill.
    """
    fig = go.Figure(
        go.Scatter(
            x=dates,
            y=revenues,
            mode="lines+markers",
            line=dict(color="#58a6ff", width=2.5, shape="spline"),
            marker=dict(size=6, color="#58a6ff"),
            fill="tozeroy",
            fillcolor="rgba(88,166,255,0.08)",
        )
    )
    fig.update_layout(
        title=dict(text="Revenue Trend", font=dict(size=16)),
        xaxis_title="Date",
        yaxis_title="Revenue ($)",
        height=360,
    )
    return _apply_dark(fig)


def create_roas_chart(campaigns: list[dict[str, Any]]) -> Figure:
    """Create a bar chart of ROAS by campaign.

    Args:
        campaigns: List of dicts with keys 'campaign_name' and 'roas'.

    Returns:
        A Plotly bar Figure.
    """
    if not campaigns:
        fig = go.Figure()
        fig.update_layout(title="ROAS by Campaign (No Data)")
        return _apply_dark(fig)

    names = [c["campaign_name"] for c in campaigns]
    roas = [c["roas"] for c in campaigns]

    fig = px.bar(
        x=names,
        y=roas,
        text_auto=".2f",
        color=roas,
        color_continuous_scale=["#f85149", "#d29922", "#3fb950"],
    )
    fig.update_traces(texttemplate="%{text:.2f}x", textposition="outside")
    fig.update_layout(
        title=dict(text="Return on Ad Spend (ROAS)", font=dict(size=16)),
        xaxis_title="",
        yaxis_title="ROAS",
        height=380,
        coloraxis_showscale=False,
    )
    return _apply_dark(fig)


def create_budget_utilization_chart(campaigns: list[dict[str, Any]]) -> Figure:
    """Create a horizontal bar chart of budget utilization.

    Args:
        campaigns: List of dicts with keys 'campaign_name', 'spend', 'budget_remaining'.
                   Utilization = spend / (spend + budget_remaining).

    Returns:
        A Plotly horizontal bar Figure.
    """
    if not campaigns:
        fig = go.Figure()
        fig.update_layout(title="Budget Utilization (No Data)")
        return _apply_dark(fig)

    names = [c["campaign_name"] for c in campaigns]
    utilizations = []
    for c in campaigns:
        total = c.get("spend", 0) + c.get("budget_remaining", 1)
        utilizations.append((c.get("spend", 0) / total * 100) if total > 0 else 0)

    fig = px.bar(
        x=utilizations,
        y=names,
        orientation="h",
        text_auto=".1f",
        color=utilizations,
        color_continuous_scale=["#1a3a5c", "#58a6ff"],
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(
        title=dict(text="Budget Utilization (%)", font=dict(size=16)),
        xaxis_title="Utilization (%)",
        yaxis_title="",
        height=max(300, len(campaigns) * 45),
        coloraxis_showscale=False,
    )
    return _apply_dark(fig)


def create_device_donut(devices: dict[str, int]) -> Figure:
    """Create a donut chart of device distribution.

    Args:
        devices: Dict mapping device names to impression counts.

    Returns:
        A Plotly pie (donut) Figure.
    """
    if not devices:
        fig = go.Figure()
        fig.update_layout(title="Device Distribution (No Data)")
        return _apply_dark(fig)

    colors = ["#58a6ff", "#bc8cff", "#3fb950", "#d29922", "#f85149", "#39d2c0"]
    fig = px.pie(
        names=list(devices.keys()),
        values=list(devices.values()),
        hole=0.55,
        color_discrete_sequence=colors[: len(devices)],
    )
    fig.update_traces(textposition="inside", textinfo="percent+label", textfont_size=12)
    fig.update_layout(
        title=dict(text="Device Distribution", font=dict(size=16)),
        height=380,
    )
    return _apply_dark(fig)


def create_category_pie(categories: dict[str, int]) -> Figure:
    """Create a pie chart of campaign category breakdown.

    Args:
        categories: Dict mapping category names to campaign counts.

    Returns:
        A Plotly pie Figure.
    """
    if not categories:
        fig = go.Figure()
        fig.update_layout(title="Campaign Categories (No Data)")
        return _apply_dark(fig)

    colors = ["#58a6ff", "#bc8cff", "#3fb950", "#d29922", "#f85149", "#39d2c0"]
    fig = px.pie(
        names=list(categories.keys()),
        values=list(categories.values()),
        color_discrete_sequence=colors[: len(categories)],
    )
    fig.update_traces(textposition="inside", textinfo="percent+label", textfont_size=12)
    fig.update_layout(
        title=dict(text="Campaign Category Breakdown", font=dict(size=16)),
        height=380,
    )
    return _apply_dark(fig)


def create_rules_heatmap(rules_data: list[dict[str, Any]]) -> Figure:
    """Create a heatmap of business rule pass/fail across ads.

    Args:
        rules_data: List of dicts with keys 'ad_id', and nested 'rules' dict
                    mapping rule_name -> bool (passed).

    Returns:
        A Plotly heatmap Figure.
    """
    if not rules_data:
        fig = go.Figure()
        fig.update_layout(title="Business Rules Heatmap (No Data)")
        return _apply_dark(fig)

    all_rules: list[str] = []
    for r in rules_data:
        for rule in r.get("rules", {}):
            if rule not in all_rules:
                all_rules.append(rule)

    z_vals: list[list[float]] = []
    ad_ids: list[str] = []
    for r in rules_data:
        ad_ids.append(r["ad_id"])
        row = [1.0 if r.get("rules", {}).get(rule, False) else 0.0 for rule in all_rules]
        z_vals.append(row)

    rule_labels = [rn.replace("_", " ").title() for rn in all_rules]

    fig = px.imshow(
        z_vals,
        labels=dict(x="Business Rule", y="Ad ID", color="Pass"),
        x=rule_labels,
        y=ad_ids,
        color_continuous_scale=[[0, "#f85149"], [1, "#3fb950"]],
        aspect="auto",
    )
    fig.update_layout(
        title=dict(text="Business Rules Pass/Fail Heatmap", font=dict(size=16)),
        height=max(300, len(ad_ids) * 40 + 100),
    )
    return _apply_dark(fig)
