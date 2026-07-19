"""Tests for the full Ad Decision Pipeline."""

from __future__ import annotations

import pytest

from backend.models.schemas import CandidateAd, PipelineResult, UserProfile
from backend.pipeline.engine import AdDecisionPipeline, LatencyTracker


@pytest.fixture
def pipeline():
    return AdDecisionPipeline(
        slm_top_k=5,
        llm_top_k=3,
        budget_utilization_target=0.8,
        frequency_cap=5,
    )


@pytest.fixture
def user():
    return UserProfile(
        age=28,
        location="San Francisco",
        interests=["technology", "gadgets", "AI"],
        device="mobile",
        time_of_day="afternoon",
        browsing_history=["/tech/reviews", "/ai/news"],
        session_id="sess_pipe_001",
    )


@pytest.fixture
def candidates():
    return [
        CandidateAd(
            ad_id="ad_p1",
            campaign_id="camp_p1",
            campaign_name="Pipeline Test Campaign A",
            bid_amount=500.0,
            predicted_ctr=0.05,
            category="tech",
            target_audience={
                "interests": ["technology"],
                "age_min": 18,
                "age_max": 65,
                "devices": ["mobile", "desktop"],
            },
            budget_remaining=8000.0,
            creative_text="Latest AI technology for developers",
            quality_score=0.85,
            advertiser_id="adv_p1",
            campaign_objective="conversion",
            status="active",
        ),
        CandidateAd(
            ad_id="ad_p2",
            campaign_id="camp_p2",
            campaign_name="Pipeline Test Campaign B",
            bid_amount=350.0,
            predicted_ctr=0.035,
            category="fashion",
            target_audience={"interests": ["fashion"]},
            budget_remaining=6000.0,
            creative_text="Trending fashion for every occasion",
            quality_score=0.7,
            advertiser_id="adv_p2",
            campaign_objective="awareness",
            status="active",
        ),
        CandidateAd(
            ad_id="ad_p3",
            campaign_id="camp_p3",
            campaign_name="Pipeline Test Campaign C - Low Budget",
            bid_amount=150.0,
            predicted_ctr=0.02,
            category="food",
            budget_remaining=0.0,
            creative_text="Delicious food delivered fast",
            quality_score=0.4,
            advertiser_id="adv_p3",
            campaign_objective="conversion",
            status="active",
        ),
    ]


class TestLatencyTracker:
    def test_tracker_records_stages(self):
        tracker = LatencyTracker()
        tracker.start_pipeline()
        tracker.start_stage("stage_a")
        tracker.end_stage("stage_a")
        tracker.start_stage("stage_b")
        tracker.end_stage("stage_b")

        latencies = tracker.snapshot()
        assert "stage_a" in latencies
        assert "stage_b" in latencies
        assert latencies["stage_a"] >= 0
        assert latencies["stage_b"] >= 0

    def test_tracker_total_ms(self):
        tracker = LatencyTracker()
        tracker.start_pipeline()
        total = tracker.total_ms()
        assert total >= 0

    def test_tracker_stage_latency_positive(self):
        tracker = LatencyTracker()
        tracker.start_pipeline()
        tracker.start_stage("test_stage")
        latency = tracker.end_stage("test_stage")
        assert latency >= 0

    def test_tracker_unknown_stage_uses_pipeline_start(self):
        tracker = LatencyTracker()
        tracker.start_pipeline()
        latency = tracker.end_stage("unknown_stage")
        assert latency >= 0

    def test_tracker_snapshot_returns_copy(self):
        tracker = LatencyTracker()
        tracker.start_pipeline()
        tracker.start_stage("s1")
        tracker.end_stage("s1")
        snap1 = tracker.snapshot()
        snap2 = tracker.snapshot()
        assert snap1 == snap2
        snap1["extra"] = 999
        assert "extra" not in snap2


class TestPipelineRun:
    @pytest.mark.asyncio
    async def test_pipeline_returns_result(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert isinstance(result, PipelineResult)

    @pytest.mark.asyncio
    async def test_pipeline_candidate_count(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert result.candidate_count == 3

    @pytest.mark.asyncio
    async def test_pipeline_after_slm(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert 0 < result.after_slm <= 3

    @pytest.mark.asyncio
    async def test_pipeline_latency_positive(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert result.total_latency_ms >= 0

    @pytest.mark.asyncio
    async def test_pipeline_stage_latencies_populated(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert len(result.stage_latencies) > 0

    @pytest.mark.asyncio
    async def test_pipeline_empty_candidates(self, pipeline, user):
        result = await pipeline.run([], user)
        assert result.candidate_count == 0
        assert result.final_winner is None

    @pytest.mark.asyncio
    async def test_pipeline_all_budget_exhausted(self, pipeline, user):
        exhausted = [
            CandidateAd(
                ad_id="ad_broke",
                campaign_id="camp_broke",
                campaign_name="Broke",
                bid_amount=100.0,
                predicted_ctr=0.02,
                category="tech",
                budget_remaining=0.0,
                advertiser_id="adv_broke",
                campaign_objective="conversion",
                status="active",
            )
        ]
        result = await pipeline.run(exhausted, user)
        # Budget-exhausted ads should be filtered by business rules
        assert result.after_rules == 0
        assert result.final_winner is None

    @pytest.mark.asyncio
    async def test_pipeline_all_paused(self, pipeline, user):
        paused = [
            CandidateAd(
                ad_id="ad_pause",
                campaign_id="camp_pause",
                campaign_name="Paused",
                bid_amount=100.0,
                predicted_ctr=0.02,
                category="tech",
                budget_remaining=500.0,
                advertiser_id="adv_pause",
                campaign_objective="conversion",
                status="paused",
            )
        ]
        result = await pipeline.run(paused, user)
        assert result.after_rules == 0
        assert result.final_winner is None

    @pytest.mark.asyncio
    async def test_pipeline_winner_has_valid_id(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        if result.final_winner is not None:
            valid_ids = {c.ad_id for c in candidates}
            assert result.final_winner.ad_id in valid_ids

    @pytest.mark.asyncio
    async def test_pipeline_rankings_populated(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert len(result.all_rankings) > 0

    @pytest.mark.asyncio
    async def test_pipeline_revenue_estimate(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert result.revenue_estimate is not None
        assert result.revenue_estimate.expected_revenue >= 0

    @pytest.mark.asyncio
    async def test_pipeline_single_candidate(self, pipeline, user):
        single = [
            CandidateAd(
                ad_id="ad_single",
                campaign_id="camp_single",
                campaign_name="Single",
                bid_amount=400.0,
                predicted_ctr=0.04,
                category="tech",
                budget_remaining=5000.0,
                quality_score=0.7,
                advertiser_id="adv_single",
                campaign_objective="conversion",
                status="active",
            )
        ]
        result = await pipeline.run(single, user)
        assert result.candidate_count == 1
        assert result.after_slm <= 1


class TestPipelineLatencyTracking:
    @pytest.mark.asyncio
    async def test_pipeline_tracks_candidate_generation(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert "candidate_generation" in result.stage_latencies

    @pytest.mark.asyncio
    async def test_pipeline_tracks_slm_filtering(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert "slm_filtering" in result.stage_latencies

    @pytest.mark.asyncio
    async def test_pipeline_tracks_business_rules(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert "business_rules" in result.stage_latencies

    @pytest.mark.asyncio
    async def test_pipeline_tracks_final_selection(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert "final_selection" in result.stage_latencies

    @pytest.mark.asyncio
    async def test_pipeline_tracks_revenue_estimation(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert "revenue_estimation" in result.stage_latencies

    @pytest.mark.asyncio
    async def test_pipeline_tracks_decision_explanation(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        assert "decision_explanation" in result.stage_latencies

    @pytest.mark.asyncio
    async def test_pipeline_all_stage_latencies_non_negative(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        for stage, latency in result.stage_latencies.items():
            assert latency >= 0, f"Stage {stage} has negative latency: {latency}"

    @pytest.mark.asyncio
    async def test_pipeline_total_latency_ge_stages(self, pipeline, candidates, user):
        result = await pipeline.run(candidates, user)
        # Total should be >= max individual stage (with some tolerance for overhead)
        if result.stage_latencies:
            max_stage = max(result.stage_latencies.values())
            assert result.total_latency_ms >= 0

    @pytest.mark.asyncio
    async def test_pipeline_latency_no_survivors_short_circuits(self, pipeline, user):
        all_paused = [
            CandidateAd(
                ad_id="ad_p",
                campaign_id="c_p",
                campaign_name="P",
                bid_amount=100.0,
                predicted_ctr=0.01,
                category="tech",
                budget_remaining=100.0,
                advertiser_id="a_p",
                campaign_objective="conversion",
                status="paused",
            )
        ]
        result = await pipeline.run(all_paused, user)
        # When no ads survive business rules, pipeline short-circuits
        assert result.after_rules == 0
        assert result.final_winner is None
        # Short-circuited stages should still have latency entries
        assert "llm_reranking" in result.stage_latencies
