"""API routes for the AdFusion decision engine."""

from __future__ import annotations

import random
import time
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, status

from backend.api.deps import AnalyticsEngine, get_analytics, get_pipeline
from backend.api.demo_data import generate_candidate_ads, generate_user_profiles
from backend.models.schemas import (
    AnalyticsOverview,
    CampaignMetrics,
    CandidateAd,
    PipelineResult,
    RankingResult,
    RevenueEstimate,
    UserProfile,
)

router = APIRouter(prefix="/api/v1", tags=["adfusion"])


# ── Request / Response models ────────────────────────────────────────────────

from pydantic import BaseModel, Field


class DecisionRunRequest(BaseModel):
    candidates: list[CandidateAd] = Field(..., min_length=1, description="Candidate ads to evaluate")
    user_profile: UserProfile = Field(..., description="Target user profile")


class DecisionRunResponse(BaseModel):
    pipeline_result: PipelineResult
    explanation: dict[str, Any]


class DemoGenerateResponse(BaseModel):
    candidates: list[CandidateAd]
    profiles: list[UserProfile]


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class LatencyDistribution(BaseModel):
    p50: list[float]
    p90: list[float]
    p95: list[float]
    p99: list[float]


class RevenueTrendPoint(BaseModel):
    date: str
    revenue: float
    impressions: float


# ── Helpers ──────────────────────────────────────────────────────────────────

def _simulate_decision_pipeline(
    candidates: list[CandidateAd],
    user: UserProfile,
) -> PipelineResult:
    """Run a simulated version of the full ad decision pipeline.

    Produces realistic-looking results without requiring the actual
    SLM/LLM models to be loaded. Used for demo and POC endpoints.
    """
    start = time.perf_counter()
    stage_latencies: dict[str, float] = {}

    # Stage 1: Candidate generation
    t0 = time.perf_counter()
    stage_latencies["candidate_generation"] = round((time.perf_counter() - t0) * 1000, 2)

    # Stage 2: SLM filtering (keep ~60%)
    t0 = time.perf_counter()
    slm_filtered = candidates[: int(len(candidates) * 0.6) + 1]
    stage_latencies["slm_filtering"] = round((time.perf_counter() - t0) * 1000, 2)

    # Stage 3: Business rules (remove ~15%)
    t0 = time.perf_counter()
    rules_passed = [ad for ad in slm_filtered if random.random() > 0.15]
    if not rules_passed:
        rules_passed = slm_filtered[:1]
    stage_latencies["business_rules"] = round((time.perf_counter() - t0) * 1000, 2)

    # Stage 4: LLM reranking
    t0 = time.perf_counter()
    rankings: list[RankingResult] = []
    for ad in rules_passed:
        slm_score = round(random.uniform(0.3, 0.95), 4)
        llm_score = round(random.uniform(0.2, 0.98), 4)
        combined = round(0.4 * slm_score + 0.6 * llm_score, 4)
        rankings.append(
            RankingResult(
                ad_id=ad.ad_id,
                slm_score=slm_score,
                llm_score=llm_score,
                combined_score=combined,
                features={
                    "category_match": ad.category in user.interests,
                    "bid_normalized": min(ad.bid_amount / 25.0, 1.0),
                    "quality": ad.quality_score,
                },
            )
        )
    rankings.sort(key=lambda r: r.combined_score, reverse=True)
    for i, r in enumerate(rankings, 1):
        r.rank = i
    stage_latencies["llm_reranking"] = round((time.perf_counter() - t0) * 1000, 2)

    # Stage 5: Budget optimization
    t0 = time.perf_counter()
    stage_latencies["budget_optimization"] = round((time.perf_counter() - t0) * 1000, 2)

    # Stage 6: Final selection
    t0 = time.perf_counter()
    winner_ad: CandidateAd | None = None
    if rankings:
        winner_id = rankings[0].ad_id
        winner_ad = next((ad for ad in candidates if ad.ad_id == winner_id), None)
    stage_latencies["final_selection"] = round((time.perf_counter() - t0) * 1000, 2)

    total_latency = round((time.perf_counter() - start) * 1000, 2)

    revenue_estimate = RevenueEstimate()
    if winner_ad and rankings:
        expected_ctr = rankings[0].combined_score * 0.12
        expected_revenue = winner_ad.bid_amount * expected_ctr * 1000
        revenue_estimate = RevenueEstimate(
            expected_revenue=round(expected_revenue, 2),
            expected_ctr=round(expected_ctr, 4),
            expected_conversion_rate=round(random.uniform(0.01, 0.08), 4),
            campaign_spend=round(winner_ad.budget_remaining * random.uniform(0.1, 0.4), 2),
            remaining_budget=winner_ad.budget_remaining,
            revenue_lift=round(random.uniform(5.0, 25.0), 2),
            calculation_details={
                "bid": winner_ad.bid_amount,
                "combined_score": rankings[0].combined_score,
                "impressions_factor": 1000,
            },
        )

    return PipelineResult(
        candidate_count=len(candidates),
        after_slm=len(slm_filtered),
        after_rules=len(rules_passed),
        final_winner=winner_ad,
        all_rankings=rankings,
        revenue_estimate=revenue_estimate,
        total_latency_ms=total_latency,
        stage_latencies=stage_latencies,
    )


def _build_explanation(result: PipelineResult) -> dict[str, Any]:
    """Build a human-readable explanation dict from a PipelineResult."""
    if result.final_winner is None:
        return {"summary": "No ad passed all pipeline stages."}

    winner = result.final_winner
    top_rank = result.all_rankings[0] if result.all_rankings else None

    return {
        "summary": (
            f"Selected '{winner.campaign_name}' ({winner.ad_id}) "
            f"with combined score {top_rank.combined_score if top_rank else 'N/A'}."
        ),
        "pipeline_stages": {
            "candidates_evaluated": result.candidate_count,
            "after_slm_filter": result.after_slm,
            "after_business_rules": result.after_rules,
            "winner_rank": 1,
        },
        "scores": {
            "slm": top_rank.slm_score if top_rank else 0.0,
            "llm": top_rank.llm_score if top_rank else 0.0,
            "combined": top_rank.combined_score if top_rank else 0.0,
        },
        "revenue_projection": result.revenue_estimate.expected_revenue,
        "latency_ms": result.total_latency_ms,
    }


# ── Endpoints ────────────────────────────────────────────────────────────────


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check",
)
async def health_check() -> HealthResponse:
    return HealthResponse()


@router.post(
    "/decisions/run",
    response_model=DecisionRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Run full ad decision pipeline",
)
async def run_decision(
    request: DecisionRunRequest,
    pipeline: Any = Depends(get_pipeline),
) -> DecisionRunResponse:
    result = _simulate_decision_pipeline(request.candidates, request.user_profile)
    explanation = _build_explanation(result)
    return DecisionRunResponse(pipeline_result=result, explanation=explanation)


@router.post(
    "/decisions/simulate",
    response_model=DecisionRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Run pipeline with generated mock data",
)
async def simulate_decision(
    pipeline: Any = Depends(get_pipeline),
) -> DecisionRunResponse:
    candidates = generate_candidate_ads(count=20)
    profiles = generate_user_profiles(count=1)
    user = profiles[0]
    result = _simulate_decision_pipeline(candidates, user)
    explanation = _build_explanation(result)
    return DecisionRunResponse(pipeline_result=result, explanation=explanation)


@router.get(
    "/analytics/overview",
    response_model=AnalyticsOverview,
    status_code=status.HTTP_200_OK,
    summary="Get analytics overview",
)
async def analytics_overview(
    analytics: AnalyticsEngine = Depends(get_analytics),
) -> AnalyticsOverview:
    return await analytics.get_overview()


@router.get(
    "/analytics/campaigns",
    response_model=list[CampaignMetrics],
    status_code=status.HTTP_200_OK,
    summary="Get campaign metrics",
)
async def analytics_campaigns(
    campaign_ids: list[str] = [
        "camp_001", "camp_002", "camp_003", "camp_004",
        "camp_005", "camp_006", "camp_007", "camp_008",
    ],
    analytics: AnalyticsEngine = Depends(get_analytics),
) -> list[CampaignMetrics]:
    return await analytics.get_campaign_metrics(campaign_ids)


@router.get(
    "/analytics/latency",
    status_code=status.HTTP_200_OK,
    summary="Get latency distribution",
)
async def analytics_latency(
    analytics: AnalyticsEngine = Depends(get_analytics),
) -> dict[str, Any]:
    return await analytics.get_latency_distribution()


@router.get(
    "/analytics/revenue",
    status_code=status.HTTP_200_OK,
    summary="Get revenue trend",
)
async def analytics_revenue(
    analytics: AnalyticsEngine = Depends(get_analytics),
) -> list[dict[str, Any]]:
    return await analytics.get_revenue_trend()


@router.post(
    "/demo/generate-data",
    response_model=DemoGenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate demo candidate ads and user profiles",
)
async def generate_demo_data(
    ad_count: int = 20,
    profile_count: int = 5,
) -> DemoGenerateResponse:
    candidates = generate_candidate_ads(count=ad_count)
    profiles = generate_user_profiles(count=profile_count)
    return DemoGenerateResponse(candidates=candidates, profiles=profiles)
