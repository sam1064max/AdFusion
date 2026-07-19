"""Analytics Engine - Provides metrics, dashboards, and decision logging for AdFusion."""

from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timedelta
from typing import Any

from backend.models.schemas import (
    AnalyticsOverview,
    CampaignMetrics,
    PipelineResult,
)

# ---------------------------------------------------------------------------
# Mock campaign data for POC
# ---------------------------------------------------------------------------
_MOCK_CAMPAIGNS: list[dict[str, Any]] = [
    {"id": "camp_001", "name": "Summer Tech Sale", "objective": "conversion"},
    {"id": "camp_002", "name": "Brand Awareness Q3", "objective": "awareness"},
    {"id": "camp_003", "name": "Holiday Fashion Promo", "objective": "conversion"},
    {"id": "camp_004", "name": "Fitness App Launch", "objective": "consideration"},
    {"id": "camp_005", "name": "SaaS Free Trial Push", "objective": "conversion"},
    {"id": "camp_006", "name": "Restaurant Local Ads", "objective": "awareness"},
    {"id": "camp_007", "name": "Edu Platform Retarget", "objective": "retention"},
    {"id": "camp_008", "name": "Travel Deals Blast", "objective": "consideration"},
]

_RANDOM = random.Random(42)  # deterministic seed for reproducibility in POC


class AnalyticsEngine:
    """Provides analytics, metrics aggregation, and decision logging.

    In production this would query a real data store. For the POC,
    it generates realistic mock data with controlled randomisation so
    dashboards look populated while remaining deterministic across runs.
    """

    def __init__(self) -> None:
        self._decision_log: list[dict[str, Any]] = []
        self._start_time = time.monotonic()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def get_overview(self) -> AnalyticsOverview:
        """Return high-level aggregate statistics across all campaigns."""
        await asyncio.sleep(0.01)  # simulate IO latency

        total_impressions = _RANDOM.randint(800_000, 1_200_000)
        total_clicks = int(total_impressions * _RANDOM.uniform(0.015, 0.045))
        total_revenue = total_clicks * _RANDOM.uniform(0.02, 0.12)
        avg_ctr = total_clicks / total_impressions if total_impressions else 0.0
        avg_latency = _RANDOM.uniform(8.0, 35.0)

        return AnalyticsOverview(
            total_campaigns=len(_MOCK_CAMPAIGNS),
            total_impressions=total_impressions,
            total_clicks=total_clicks,
            total_revenue=round(total_revenue, 2),
            avg_ctr=round(avg_ctr, 4),
            avg_latency_ms=round(avg_latency, 2),
            model_usage={
                "slm_calls": _RANDOM.randint(50_000, 150_000),
                "llm_calls": _RANDOM.randint(10_000, 40_000),
                "cache_hits": _RANDOM.randint(5_000, 20_000),
                "avg_slm_latency_ms": round(_RANDOM.uniform(2.0, 8.0), 2),
                "avg_llm_latency_ms": round(_RANDOM.uniform(15.0, 45.0), 2),
            },
        )

    async def get_campaign_metrics(self, campaign_ids: list[str]) -> list[CampaignMetrics]:
        """Return per-campaign performance metrics for the given campaign IDs."""
        await asyncio.sleep(0.01)

        results: list[CampaignMetrics] = []
        for cid in campaign_ids:
            campaign = next((c for c in _MOCK_CAMPAIGNS if c["id"] == cid), None)
            if not campaign:
                campaign = {"id": cid, "name": f"Campaign {cid}", "objective": "unknown"}

            impressions = _RANDOM.randint(50_000, 200_000)
            clicks = int(impressions * _RANDOM.uniform(0.01, 0.05))
            conversions = int(clicks * _RANDOM.uniform(0.02, 0.15))
            spend = round(clicks * _RANDOM.uniform(0.05, 0.30), 2)
            revenue = round(spend * _RANDOM.uniform(1.2, 4.5), 2)
            ctr = clicks / impressions if impressions else 0.0
            roas = revenue / spend if spend else 0.0

            results.append(
                CampaignMetrics(
                    campaign_id=cid,
                    campaign_name=campaign["name"],
                    impressions=impressions,
                    clicks=clicks,
                    conversions=conversions,
                    spend=spend,
                    revenue=revenue,
                    ctr=round(ctr, 4),
                    roas=round(roas, 2),
                )
            )

        return results

    async def get_latency_distribution(self) -> dict[str, Any]:
        """Return latency distribution buckets for pipeline performance analysis."""
        await asyncio.sleep(0.01)

        buckets: dict[str, int] = {
            "< 5ms": _RANDOM.randint(200, 800),
            "5-10ms": _RANDOM.randint(500, 1500),
            "10-20ms": _RANDOM.randint(1000, 3000),
            "20-50ms": _RANDOM.randint(800, 2000),
            "50-100ms": _RANDOM.randint(100, 500),
            "100-200ms": _RANDOM.randint(20, 100),
            "> 200ms": _RANDOM.randint(0, 30),
        }

        total = sum(buckets.values())
        percentiles = {
            "p50": round(_RANDOM.uniform(8.0, 18.0), 2),
            "p75": round(_RANDOM.uniform(15.0, 30.0), 2),
            "p90": round(_RANDOM.uniform(25.0, 55.0), 2),
            "p95": round(_RANDOM.uniform(40.0, 80.0), 2),
            "p99": round(_RANDOM.uniform(70.0, 150.0), 2),
        }

        return {
            "buckets": buckets,
            "total_decisions": total,
            "percentiles": percentiles,
            "avg_latency_ms": round(_RANDOM.uniform(12.0, 28.0), 2),
        }

    async def get_model_usage_stats(self) -> dict[str, Any]:
        """Return model invocation statistics for SLM and LLM components."""
        await asyncio.sleep(0.01)

        slm_calls = _RANDOM.randint(80_000, 200_000)
        llm_calls = _RANDOM.randint(15_000, 60_000)

        return {
            "slm": {
                "total_calls": slm_calls,
                "avg_latency_ms": round(_RANDOM.uniform(2.0, 8.0), 2),
                "p99_latency_ms": round(_RANDOM.uniform(10.0, 25.0), 2),
                "error_rate": round(_RANDOM.uniform(0.0, 0.02), 4),
                "cache_hit_rate": round(_RANDOM.uniform(0.15, 0.40), 4),
                "model_name": "slm-ad-filter",
            },
            "llm": {
                "total_calls": llm_calls,
                "avg_latency_ms": round(_RANDOM.uniform(15.0, 45.0), 2),
                "p99_latency_ms": round(_RANDOM.uniform(60.0, 120.0), 2),
                "error_rate": round(_RANDOM.uniform(0.0, 0.01), 4),
                "tokens_consumed": _RANDOM.randint(500_000, 2_000_000),
                "model_name": "llm-ad-reranker",
            },
            "combined": {
                "total_pipeline_invocations": _RANDOM.randint(100_000, 300_000),
                "avg_end_to_end_ms": round(_RANDOM.uniform(12.0, 35.0), 2),
            },
        }

    async def get_revenue_trend(self, days: int = 14) -> list[dict[str, Any]]:
        """Return daily revenue trend data for the specified number of days."""
        await asyncio.sleep(0.01)

        trend: list[dict[str, Any]] = []
        base_revenue = _RANDOM.uniform(150.0, 400.0)
        now = datetime.utcnow()

        for i in range(days, 0, -1):
            date = now - timedelta(days=i)
            daily_delta = _RANDOM.uniform(-0.10, 0.15)
            base_revenue = max(50.0, base_revenue * (1 + daily_delta))
            impressions = _RANDOM.randint(40_000, 100_000)
            clicks = int(impressions * _RANDOM.uniform(0.02, 0.04))

            trend.append({
                "date": date.strftime("%Y-%m-%d"),
                "revenue": round(base_revenue, 2),
                "impressions": impressions,
                "clicks": clicks,
                "ctr": round(clicks / impressions, 4) if impressions else 0.0,
            })

        return trend

    async def log_decision(self, result: PipelineResult) -> None:
        """Persist a pipeline decision result for auditing and analytics."""
        await asyncio.sleep(0.005)

        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "candidate_count": result.candidate_count,
            "after_slm": result.after_slm,
            "after_rules": result.after_rules,
            "winner_id": result.final_winner.ad_id if result.final_winner else None,
            "total_latency_ms": result.total_latency_ms,
            "stage_latencies": result.stage_latencies,
            "revenue": result.revenue_estimate.expected_revenue,
        }

        self._decision_log.append(entry)

    def get_decision_log(self, limit: int = 100) -> list[dict[str, Any]]:
        """Return the most recent decision log entries (for debugging)."""
        return self._decision_log[-limit:]
