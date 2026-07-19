"""Reusable card components for the AdFusion dashboard."""

import streamlit as st


def render_metric_card(label: str, value: str, delta: str = "", icon: str = "📊") -> None:
    """Render a styled KPI metric card.

    Args:
        label: Metric label text.
        value: Primary metric value.
        delta: Delta change text (e.g. "+12%"). Positive prepends a green indicator.
        icon: Emoji icon displayed above the label.
    """
    delta_class = "positive" if delta.startswith("+") or delta.startswith("↑") else "negative" if delta.startswith("-") or delta.startswith("↓") else ""
    delta_html = f'<div class="metric-delta {delta_class}">{delta}</div>' if delta else ""

    st.markdown(
        f"""
        <div class="adfusion-metric-card">
            <div class="metric-icon">{icon}</div>
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_ad_card(ad_data: dict, is_winner: bool = False) -> None:
    """Render a candidate ad as a styled card.

    Args:
        ad_data: Dict with keys: ad_id, campaign_name, category, bid_amount,
                 predicted_ctr, quality_score, budget_remaining, creative_text,
                 campaign_objective, status.
        is_winner: If True, adds a green winner border and badge.
    """
    winner_class = " winner" if is_winner else ""

    st.markdown(
        f"""
        <div class="adfusion-ad-card{winner_class}" style="position:relative;">
            <div class="ad-id">{ad_data.get('ad_id', 'N/A')}</div>
            <div class="ad-campaign">{ad_data.get('campaign_name', 'Unknown Campaign')}</div>
            <div class="ad-category">{ad_data.get('category', 'General')}</div>
            <div style="font-size:13px;color:var(--text-secondary);margin-bottom:8px;line-height:1.4;">
                {ad_data.get('creative_text', '')[:120]}{'...' if len(ad_data.get('creative_text', '')) > 120 else ''}
            </div>
            <div class="ad-metrics">
                <div class="ad-metric-item">
                    <div class="label">Bid</div>
                    <div class="value">${ad_data.get('bid_amount', 0):.2f}</div>
                </div>
                <div class="ad-metric-item">
                    <div class="label">Pred. CTR</div>
                    <div class="value">{ad_data.get('predicted_ctr', 0)*100:.1f}%</div>
                </div>
                <div class="ad-metric-item">
                    <div class="label">Quality</div>
                    <div class="value">{ad_data.get('quality_score', 0):.2f}</div>
                </div>
                <div class="ad-metric-item">
                    <div class="label">Budget Left</div>
                    <div class="value">${ad_data.get('budget_remaining', 0):,.0f}</div>
                </div>
            </div>
            <div style="margin-top:10px;font-size:11px;color:var(--text-muted);">
                Objective: {ad_data.get('campaign_objective', 'N/A')} &nbsp;|&nbsp;
                <span class="status-badge {ad_data.get('status', 'active')}">{ad_data.get('status', 'active')}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_explanation_card(title: str, content: str) -> None:
    """Render an explanation card with a title and content block.

    Args:
        title: Section title for the explanation.
        content: Markdown or plain-text explanation content.
    """
    st.markdown(
        f"""
        <div class="explanation-card">
            <div class="explanation-title">💡 {title}</div>
            <div class="explanation-content">{content}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_pipeline_stage(stage_name: str, latency: float, status: str = "success") -> None:
    """Render a single pipeline stage indicator card.

    Args:
        stage_name: Human-readable stage name.
        latency: Latency in milliseconds.
        status: One of 'success', 'warning', 'error'.
    """
    stage_display = stage_name.replace("_", " ").title()
    status_label = {"success": "Completed", "warning": "Slow", "error": "Failed"}.get(status, status)

    st.markdown(
        f"""
        <div class="pipeline-stage">
            <div class="stage-name">{stage_display}</div>
            <div class="stage-latency">{latency:.1f}ms</div>
            <div class="stage-status {status}">{status_label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_winner_banner(ad_id: str, campaign_name: str, score: float) -> None:
    """Render a prominent winner announcement banner.

    Args:
        ad_id: ID of the winning ad.
        campaign_name: Campaign name of the winning ad.
        score: Final combined score.
    """
    st.markdown(
        f"""
        <div class="winner-banner">
            <div class="winner-title">🏆 Ad Selected</div>
            <div class="winner-subtitle">{campaign_name}</div>
            <div class="winner-ad-id">{ad_id}</div>
            <div style="margin-top:10px;font-size:18px;color:var(--accent-green);font-weight:600;">
                Final Score: {score:.3f}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
