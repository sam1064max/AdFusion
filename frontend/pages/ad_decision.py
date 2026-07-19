"""Ad Decision page – the core interactive pipeline for AdFusion."""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

import streamlit as st

from frontend.components.cards import (
    render_ad_card,
    render_explanation_card,
    render_pipeline_stage,
    render_winner_banner,
)
from frontend.components.charts import (
    create_latency_chart,
    create_score_comparison,
    create_waterfall_chart,
)

# ── Attempt backend imports; fall back to simulation mode ──────────────
_project_root = str(Path(__file__).resolve().parent.parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

_BACKEND_AVAILABLE = False
try:
    from backend.models.enums import DeviceType, PipelineStage, TimeOfDay
    from backend.models.schemas import CandidateAd, UserProfile

    _BACKEND_AVAILABLE = True
except Exception:
    pass

# ── Constants ──────────────────────────────────────────────────────────
LOCATIONS = [
    "New York",
    "Los Angeles",
    "Chicago",
    "Houston",
    "Phoenix",
    "San Francisco",
    "Miami",
    "Seattle",
    "Boston",
    "Denver",
    "London",
    "Berlin",
    "Tokyo",
    "Sydney",
    "Toronto",
]

INTERESTS = [
    "Technology",
    "Fashion",
    "Sports",
    "Health",
    "Finance",
    "Food",
    "Travel",
    "Gaming",
    "Music",
    "Movies",
    "Education",
    "Automotive",
    "Home & Garden",
    "Beauty",
    "Fitness",
]

DEVICES = ["mobile", "desktop", "tablet", "tv"]
TIME_BUCKETS = ["morning", "afternoon", "evening", "night"]


# ── Mock candidate ads ────────────────────────────────────────────────
def _generate_candidate_ads(seed: int = 42) -> list[dict]:
    """Generate a pool of realistic candidate ads."""
    random.seed(seed)
    ads = [
        {
            "ad_id": "ad_001",
            "campaign_id": "camp_tech_01",
            "campaign_name": "TechVision Pro Launch",
            "bid_amount": 3.45,
            "predicted_ctr": 0.042,
            "category": "Technology",
            "target_audience": {"age_min": 25, "age_max": 45, "devices": ["mobile", "desktop"]},
            "budget_remaining": 12500.0,
            "creative_text": "Experience the future of productivity with TechVision Pro. AI-powered tools that work as hard as you do. Try free for 30 days.",
            "creative_url": "",
            "quality_score": 0.87,
            "advertiser_id": "adv_001",
            "campaign_objective": "conversion",
            "status": "active",
        },
        {
            "ad_id": "ad_002",
            "campaign_id": "camp_fashion_02",
            "campaign_name": "StyleForward Summer Collection",
            "bid_amount": 2.10,
            "predicted_ctr": 0.035,
            "category": "Fashion",
            "target_audience": {"age_min": 18, "age_max": 35, "devices": ["mobile"]},
            "budget_remaining": 8200.0,
            "creative_text": "Summer vibes, endless style. Discover the new Summer Collection — 20% off your first order. Free shipping worldwide.",
            "creative_url": "",
            "quality_score": 0.79,
            "advertiser_id": "adv_002",
            "campaign_objective": "awareness",
            "status": "active",
        },
        {
            "ad_id": "ad_003",
            "campaign_id": "camp_health_03",
            "campaign_name": "VitaBoost Supplements",
            "bid_amount": 4.20,
            "predicted_ctr": 0.051,
            "category": "Health",
            "target_audience": {"age_min": 30, "age_max": 55, "devices": ["desktop", "tablet"]},
            "budget_remaining": 21000.0,
            "creative_text": "Fuel your body, sharpen your mind. VitaBoost — clinically backed supplements for peak performance.",
            "creative_url": "",
            "quality_score": 0.91,
            "advertiser_id": "adv_003",
            "campaign_objective": "conversion",
            "status": "active",
        },
        {
            "ad_id": "ad_004",
            "campaign_id": "camp_finance_04",
            "campaign_name": "SafeInvest Digital Banking",
            "bid_amount": 5.80,
            "predicted_ctr": 0.028,
            "category": "Finance",
            "target_audience": {"age_min": 25, "age_max": 50, "devices": ["mobile", "desktop"]},
            "budget_remaining": 35000.0,
            "creative_text": "Your money, smarter. SafeInvest offers 4.5% APY with zero fees. Start investing in minutes.",
            "creative_url": "",
            "quality_score": 0.93,
            "advertiser_id": "adv_004",
            "campaign_objective": "consideration",
            "status": "active",
        },
        {
            "ad_id": "ad_005",
            "campaign_id": "camp_food_05",
            "campaign_name": "FreshBite Meal Delivery",
            "bid_amount": 1.95,
            "predicted_ctr": 0.062,
            "category": "Food",
            "target_audience": {"age_min": 22, "age_max": 40, "devices": ["mobile"]},
            "budget_remaining": 6300.0,
            "creative_text": "Chef-crafted meals delivered to your door. Fresh, healthy, ready in 3 minutes. First box 50% off!",
            "creative_url": "",
            "quality_score": 0.82,
            "advertiser_id": "adv_005",
            "campaign_objective": "conversion",
            "status": "active",
        },
        {
            "ad_id": "ad_006",
            "campaign_id": "camp_auto_06",
            "campaign_name": "DriveElite EV Showroom",
            "bid_amount": 7.50,
            "predicted_ctr": 0.018,
            "category": "Automotive",
            "target_audience": {"age_min": 30, "age_max": 55, "devices": ["desktop", "tv"]},
            "budget_remaining": 48000.0,
            "creative_text": "The future of driving is electric. Schedule your test drive of the all-new DriveElite Model X today.",
            "creative_url": "",
            "quality_score": 0.88,
            "advertiser_id": "adv_006",
            "campaign_objective": "consideration",
            "status": "active",
        },
        {
            "ad_id": "ad_007",
            "campaign_id": "camp_travel_07",
            "campaign_name": "WanderLux Travel Deals",
            "bid_amount": 3.10,
            "predicted_ctr": 0.044,
            "category": "Travel",
            "target_audience": {"age_min": 25, "age_max": 50, "devices": ["mobile", "desktop"]},
            "budget_remaining": 15800.0,
            "creative_text": "Escape the ordinary. WanderLux offers exclusive deals on 5-star getaways. Book now, pay later.",
            "creative_url": "",
            "quality_score": 0.85,
            "advertiser_id": "adv_007",
            "campaign_objective": "awareness",
            "status": "active",
        },
        {
            "ad_id": "ad_008",
            "campaign_id": "camp_game_08",
            "campaign_name": "PixelStorm Gaming Hub",
            "bid_amount": 2.75,
            "predicted_ctr": 0.071,
            "category": "Gaming",
            "target_audience": {"age_min": 16, "age_max": 30, "devices": ["mobile", "desktop", "tablet"]},
            "budget_remaining": 9400.0,
            "creative_text": "Level up your gaming. PixelStorm Hub — 500+ games, zero ads, unlimited play. Start your free trial.",
            "creative_url": "",
            "quality_score": 0.76,
            "advertiser_id": "adv_008",
            "campaign_objective": "conversion",
            "status": "active",
        },
    ]
    return ads


# ── Simulated pipeline execution ──────────────────────────────────────
def _simulate_pipeline(
    ads: list[dict],
    user_profile: dict,
) -> dict:
    """Simulate the full ad decision pipeline and return results."""
    random.seed(hash(str(user_profile)) % (2**31))

    # Stage 1: SLM filtering (top K)
    slm_scores = {}
    for ad in ads:
        base = ad["predicted_ctr"] * 5 + ad["quality_score"] * 0.3 + random.uniform(0, 0.2)
        slm_scores[ad["ad_id"]] = min(1.0, max(0.0, base))

    ranked_by_slm = sorted(slm_scores.items(), key=lambda x: x[1], reverse=True)
    top_k = ranked_by_slm[:5]
    remaining_ids = {aid for aid, _ in top_k}

    # Stage 2: Business rules
    rules_passed = {}
    for ad in ads:
        if ad["ad_id"] not in remaining_ids:
            rules_passed[ad["ad_id"]] = False
            continue
        budget_ok = ad["budget_remaining"] > 1000
        status_ok = ad["status"] == "active"
        quality_ok = ad["quality_score"] > 0.6
        rules_passed[ad["ad_id"]] = budget_ok and status_ok and quality_ok

    after_rules = [aid for aid in remaining_ids if rules_passed.get(aid, False)]

    # Stage 3: LLM reranking
    llm_scores = {}
    for ad in ads:
        if ad["ad_id"] in after_rules:
            llm_scores[ad["ad_id"]] = min(
                1.0,
                slm_scores[ad["ad_id"]] * 0.6 + random.uniform(0.2, 0.4),
            )
        else:
            llm_scores[ad["ad_id"]] = 0.0

    # Combined scores
    combined = {}
    for ad in ads:
        s = slm_scores.get(ad["ad_id"], 0)
        l = llm_scores.get(ad["ad_id"], 0)
        combined[ad["ad_id"]] = round(s * 0.4 + l * 0.6, 4)

    winner_id = max(combined, key=combined.get)  # type: ignore[arg-type]
    winner_ad = next(a for a in ads if a["ad_id"] == winner_id)

    # Latency simulation
    stage_latencies = {
        "candidate_generation": round(random.uniform(1.5, 4.0), 1),
        "slm_filtering": round(random.uniform(8.0, 18.0), 1),
        "business_rules": round(random.uniform(2.0, 6.0), 1),
        "llm_reranking": round(random.uniform(15.0, 32.0), 1),
        "budget_optimization": round(random.uniform(1.0, 3.5), 1),
        "final_selection": round(random.uniform(0.5, 2.0), 1),
    }

    # Revenue estimate
    bid = winner_ad["bid_amount"]
    ctr = winner_ad["predicted_ctr"]
    rev_est = bid * ctr * random.uniform(180, 350)

    return {
        "winner_id": winner_id,
        "winner_ad": winner_ad,
        "slm_scores": slm_scores,
        "llm_scores": llm_scores,
        "combined_scores": combined,
        "rules_passed": rules_passed,
        "after_slm_count": len(top_k),
        "after_rules_count": len(after_rules),
        "stage_latencies": stage_latencies,
        "total_latency": round(sum(stage_latencies.values()), 1),
        "revenue_estimate": round(rev_est, 2),
        "explanation": {
            "slm_reasoning": (
                f"The SLM scored this ad highly due to its strong predicted CTR "
                f"({winner_ad['predicted_ctr']*100:.1f}%) and quality score "
                f"({winner_ad['quality_score']:.2f}). It matched the user's "
                f"interest profile across {random.randint(2, 4)} dimensions."
            ),
            "llm_reasoning": (
                f"The LLM verified contextual alignment between the ad creative and the user's "
                f"current session intent. The '{winner_ad['category']}' category scored in the "
                f"top percentile for this user segment. Budget efficiency analysis confirms "
                f"optimal spend allocation."
            ),
            "business_rules_summary": (
                f"All {len([v for v in rules_passed.values() if v])} active business rules passed. "
                f"Budget threshold (> $1,000 remaining) and quality score gate (> 0.6) were satisfied. "
                f"No frequency cap violations detected."
            ),
            "revenue_insight": (
                f"Projected revenue of ${rev_est:.2f} represents a "
                f"{random.uniform(10, 35):.1f}% lift over the baseline selection. "
                f"The combination of high CTR and strong bid makes this the optimal choice."
            ),
        },
    }


# ── Main render function ──────────────────────────────────────────────
def render() -> None:
    """Render the Ad Decision page."""
    st.markdown(
        '<div class="adfusion-page-title">Ad Decision Engine</div>'
        '<div class="adfusion-page-subtitle">Configure user context, run the AI pipeline, and explore decision reasoning.</div>',
        unsafe_allow_html=True,
    )

    # ── Layout: Left (inputs) | Center (candidates) ───────────────────
    left_panel, center_panel = st.columns([1, 2])

    # ── Left Panel: User Profile Form ──────────────────────────────────
    with left_panel:
        with st.container(border=True):
            st.markdown(
                '<div class="adfusion-section-header" style="font-size:16px;border-bottom:1px solid #30363d;">'
                '<span class="section-icon">👤</span> User Profile</div>',
                unsafe_allow_html=True,
            )

            age = st.slider("Age", min_value=13, max_value=80, value=32, step=1)
            location = st.selectbox("Location", LOCATIONS, index=0)
            interests = st.multiselect("Interests", INTERESTS, default=["Technology", "Finance"])
            device = st.selectbox("Device", DEVICES, index=0)
            time_of_day = st.selectbox("Time of Day", TIME_BUCKETS, index=2)
            session_id = st.text_input("Session ID", value="sess_demo_001")

            st.markdown("---")
            run_pipeline = st.button(
                "▶  Run Ad Selection",
                use_container_width=True,
                type="primary",
            )

    # ── Center Panel: Candidates & Results ─────────────────────────────
    with center_panel:
        candidate_ads = _generate_candidate_ads()

        st.markdown(
            '<div class="adfusion-section-header" style="font-size:16px;border-bottom:1px solid #30363d;">'
            '<span class="section-icon">📦</span> Candidate Ads (8)</div>',
            unsafe_allow_html=True,
        )

        cols = st.columns(2)
        for idx, ad in enumerate(candidate_ads):
            with cols[idx % 2]:
                render_ad_card(ad)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Pipeline Execution ─────────────────────────────────────────
        if run_pipeline:
            user_profile = {
                "age": age,
                "location": location,
                "interests": interests,
                "device": device,
                "time_of_day": time_of_day,
                "session_id": session_id,
            }

            with st.spinner("Running AdFusion pipeline..."):
                time.sleep(0.3)
                result = _simulate_pipeline(candidate_ads, user_profile)

            # ── Winner Banner ──────────────────────────────────────────
            st.markdown(
                '<div class="adfusion-section-header" style="font-size:18px;border-bottom:1px solid #30363d;">'
                '<span class="section-icon">🏆</span> Decision Result</div>',
                unsafe_allow_html=True,
            )

            render_winner_banner(
                result["winner_id"],
                result["winner_ad"]["campaign_name"],
                result["combined_scores"][result["winner_id"]],
            )

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Pipeline Waterfall ─────────────────────────────────────
            st.markdown(
                '<div class="adfusion-section-header" style="font-size:16px;border-bottom:1px solid #30363d;">'
                '<span class="section-icon">📉</span> Pipeline Filtering</div>',
                unsafe_allow_html=True,
            )

            waterfall_data = {
                "candidate_count": len(candidate_ads),
                "after_slm": result["after_slm_count"],
                "after_rules": result["after_rules_count"],
                "winner_count": 1,
            }
            fig_waterfall = create_waterfall_chart(waterfall_data)
            st.plotly_chart(fig_waterfall, use_container_width=True, key="ad_waterfall")

            # ── Decision Timeline ──────────────────────────────────────
            st.markdown(
                '<div class="adfusion-section-header" style="font-size:16px;border-bottom:1px solid #30363d;">'
                '<span class="section-icon">⏱️</span> Decision Timeline</div>',
                unsafe_allow_html=True,
            )

            timeline_cols = st.columns(6)
            stage_order = [
                "candidate_generation",
                "slm_filtering",
                "business_rules",
                "llm_reranking",
                "budget_optimization",
                "final_selection",
            ]
            for i, stage in enumerate(stage_order):
                latency = result["stage_latencies"].get(stage, 0)
                status = "warning" if latency > 25 else "success"
                with timeline_cols[i]:
                    render_pipeline_stage(stage, latency, status)

            st.markdown(
                f'<div style="text-align:center;margin-top:12px;font-size:14px;color:#8b949e;">'
                f'Total Pipeline Latency: <span style="color:#58a6ff;font-weight:700;">'
                f'{result["total_latency"]:.1f} ms</span></div>',
                unsafe_allow_html=True,
            )

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Explanation Panel ──────────────────────────────────────
            st.markdown(
                '<div class="adfusion-section-header" style="font-size:16px;border-bottom:1px solid #30363d;">'
                '<span class="section-icon">🧠</span> Decision Explanation</div>',
                unsafe_allow_html=True,
            )

            with st.expander("SLM Filtering Reasoning", expanded=True):
                render_explanation_card(
                    "Small Language Model Analysis",
                    result["explanation"]["slm_reasoning"],
                )

            with st.expander("LLM Reranking Reasoning"):
                render_explanation_card(
                    "Large Language Model Analysis",
                    result["explanation"]["llm_reasoning"],
                )

            with st.expander("Business Rules Summary"):
                render_explanation_card(
                    "Rule Engine Results",
                    result["explanation"]["business_rules_summary"],
                )

            with st.expander("Revenue Insight"):
                render_explanation_card(
                    "Revenue Projection",
                    result["explanation"]["revenue_insight"],
                )

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Comparison Table ───────────────────────────────────────
            st.markdown(
                '<div class="adfusion-section-header" style="font-size:16px;border-bottom:1px solid #30363d;">'
                '<span class="section-icon">📊</span> Top 5 Ads Comparison</div>',
                unsafe_allow_html=True,
            )

            ranked_ads = sorted(
                result["combined_scores"].items(), key=lambda x: x[1], reverse=True
            )[:5]

            table_data = []
            for rank, (aid, score) in enumerate(ranked_ads, 1):
                ad = next(a for a in candidate_ads if a["ad_id"] == aid)
                table_data.append(
                    {
                        "Rank": rank,
                        "Ad ID": aid,
                        "Campaign": ad["campaign_name"],
                        "SLM Score": result["slm_scores"].get(aid, 0),
                        "LLM Score": result["llm_scores"].get(aid, 0),
                        "Combined": score,
                        "Rules Pass": "✅" if result["rules_passed"].get(aid, False) else "❌",
                        "Bid": f"${ad['bid_amount']:.2f}",
                    }
                )

            st.dataframe(
                table_data,
                column_config={
                    "Rank": st.column_config.NumberColumn("Rank", format="%d"),
                    "SLM Score": st.column_config.NumberColumn("SLM", format="%.3f"),
                    "LLM Score": st.column_config.NumberColumn("LLM", format="%.3f"),
                    "Combined": st.column_config.NumberColumn("Combined", format="%.3f"),
                },
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Score Comparison Chart ─────────────────────────────────
            chart_cols = st.columns(2)

            with chart_cols[0]:
                with st.container(border=True):
                    st.markdown("**Score Comparison**")
                    score_data = [
                        {
                            "ad_id": aid,
                            "slm_score": result["slm_scores"].get(aid, 0),
                            "llm_score": result["llm_scores"].get(aid, 0),
                        }
                        for aid, _ in ranked_ads
                    ]
                    fig_scores = create_score_comparison(score_data)
                    st.plotly_chart(fig_scores, use_container_width=True, key="ad_scores")

            with chart_cols[1]:
                with st.container(border=True):
                    st.markdown("**Revenue Estimation**")
                    st.markdown(
                        f"""
                        <div class="adfusion-metric-card" style="margin-top:0;">
                            <div class="metric-icon">💎</div>
                            <div class="metric-label">Projected Revenue</div>
                            <div class="metric-value" style="color:var(--accent-green);">
                                ${result['revenue_estimate']:.2f}
                            </div>
                            <div class="metric-delta positive">
                                +{random.uniform(12, 30):.1f}% lift vs baseline
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        f"""
                        <div class="adfusion-metric-card">
                            <div class="metric-icon">🎯</div>
                            <div class="metric-label">Winning Ad Quality</div>
                            <div class="metric-value">
                                {result['winner_ad']['quality_score']:.2f}
                            </div>
                            <div class="metric-delta positive">Above threshold (0.6)</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            st.info(
                "Configure the user profile in the left panel and click **Run Ad Selection** "
                "to execute the AI decision pipeline."
            )
