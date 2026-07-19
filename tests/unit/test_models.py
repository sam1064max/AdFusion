"""Tests for Pydantic schemas (UserProfile, CandidateAd, etc.)."""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from backend.models.schemas import (
    AdDecision,
    AnalyticsOverview,
    BusinessRuleResult,
    CampaignMetrics,
    CandidateAd,
    PipelineResult,
    RankingResult,
    RevenueEstimate,
    UserProfile,
)


class TestUserProfile:
    def test_create_user(self, sample_user):
        assert sample_user.age == 28
        assert sample_user.location == "San Francisco"
        assert "technology" in sample_user.interests
        assert sample_user.device == "mobile"
        assert sample_user.session_id == "sess_test_001"

    def test_user_strips_whitespace(self):
        user = UserProfile(
            age=30,
            location="  Boston  ",
            interests=["sports"],
            device="  desktop  ",
            time_of_day="  morning  ",
            browsing_history=[],
            session_id="  sess_123  ",
        )
        assert user.location == "Boston"
        assert user.device == "desktop"
        assert user.time_of_day == "morning"
        assert user.session_id == "sess_123"

    def test_user_frozen(self, sample_user):
        with pytest.raises(ValidationError):
            sample_user.age = 30

    def test_user_age_validation(self):
        with pytest.raises(ValidationError):
            UserProfile(
                age=-1,
                location="NYC",
                interests=[],
                device="mobile",
                time_of_day="morning",
                browsing_history=[],
                session_id="s1",
            )
        with pytest.raises(ValidationError):
            UserProfile(
                age=200,
                location="NYC",
                interests=[],
                device="mobile",
                time_of_day="morning",
                browsing_history=[],
                session_id="s1",
            )

    def test_user_empty_location_fails(self):
        with pytest.raises(ValidationError):
            UserProfile(
                age=25,
                location="",
                interests=[],
                device="mobile",
                time_of_day="morning",
                browsing_history=[],
                session_id="s1",
            )

    def test_user_defaults(self):
        user = UserProfile(
            age=20,
            location="LA",
            device="tablet",
            time_of_day="night",
            browsing_history=[],
            session_id="s2",
        )
        assert user.interests == []
        assert user.browsing_history == []


class TestCandidateAd:
    def test_create_ad(self, sample_candidates):
        ad = sample_candidates[0]
        assert ad.ad_id == "ad_001"
        assert ad.bid_amount == 500.0
        assert ad.predicted_ctr == 0.045
        assert ad.quality_score == 0.8
        assert ad.status == "active"

    def test_ad_ctr_bounds(self):
        with pytest.raises(ValidationError):
            CandidateAd(
                ad_id="a1",
                campaign_id="c1",
                campaign_name="Test",
                bid_amount=100.0,
                predicted_ctr=1.5,
                category="tech",
                budget_remaining=1000.0,
                advertiser_id="adv1",
                campaign_objective="conversion",
                status="active",
            )
        with pytest.raises(ValidationError):
            CandidateAd(
                ad_id="a1",
                campaign_id="c1",
                campaign_name="Test",
                bid_amount=100.0,
                predicted_ctr=-0.1,
                category="tech",
                budget_remaining=1000.0,
                advertiser_id="adv1",
                campaign_objective="conversion",
                status="active",
            )

    def test_ad_quality_score_bounds(self):
        with pytest.raises(ValidationError):
            CandidateAd(
                ad_id="a1",
                campaign_id="c1",
                campaign_name="Test",
                bid_amount=100.0,
                predicted_ctr=0.05,
                category="tech",
                budget_remaining=1000.0,
                quality_score=2.0,
                advertiser_id="adv1",
                campaign_objective="conversion",
                status="active",
            )

    def test_ad_negative_bid_fails(self):
        with pytest.raises(ValidationError):
            CandidateAd(
                ad_id="a1",
                campaign_id="c1",
                campaign_name="Test",
                bid_amount=-10.0,
                predicted_ctr=0.05,
                category="tech",
                budget_remaining=1000.0,
                advertiser_id="adv1",
                campaign_objective="conversion",
                status="active",
            )

    def test_ad_defaults(self):
        ad = CandidateAd(
            ad_id="a1",
            campaign_id="c1",
            campaign_name="Test",
            bid_amount=100.0,
            predicted_ctr=0.05,
            category="tech",
            budget_remaining=1000.0,
            advertiser_id="adv1",
            campaign_objective="conversion",
            status="active",
        )
        assert ad.creative_text == ""
        assert ad.creative_url == ""
        assert ad.quality_score == 0.5
        assert ad.target_audience == {}


class TestRankingResult:
    def test_create_ranking(self):
        r = RankingResult(ad_id="ad_001", slm_score=0.85, llm_score=0.9, combined_score=0.88)
        assert r.ad_id == "ad_001"
        assert r.slm_score == 0.85
        assert r.llm_score == 0.9
        assert r.combined_score == 0.88
        assert r.rank == 0

    def test_ranking_defaults(self):
        r = RankingResult(ad_id="ad_002")
        assert r.slm_score == 0.0
        assert r.llm_score == 0.0
        assert r.combined_score == 0.0
        assert r.features == {}

    def test_ranking_score_bounds(self):
        with pytest.raises(ValidationError):
            RankingResult(ad_id="ad_001", slm_score=1.5)
        with pytest.raises(ValidationError):
            RankingResult(ad_id="ad_001", llm_score=-0.1)


class TestRevenueEstimate:
    def test_create_estimate(self):
        est = RevenueEstimate(
            expected_revenue=0.042,
            expected_ctr=0.05,
            expected_conversion_rate=0.03,
            campaign_spend=150.0,
            remaining_budget=4850.0,
            revenue_lift=1.5,
        )
        assert est.expected_revenue == 0.042
        assert est.revenue_lift == 1.5
        assert est.calculation_details == {}

    def test_estimate_defaults(self):
        est = RevenueEstimate()
        assert est.expected_revenue == 0.0
        assert est.expected_ctr == 0.0
        assert est.remaining_budget == 0.0

    def test_estimate_negative_revenue_fails(self):
        with pytest.raises(ValidationError):
            RevenueEstimate(expected_revenue=-1.0)


class TestBusinessRuleResult:
    def test_create_result(self):
        r = BusinessRuleResult(
            rule_name="budget_check",
            passed=True,
            reason="Budget available",
            severity="critical",
        )
        assert r.rule_name == "budget_check"
        assert r.passed is True
        assert r.severity == "critical"

    def test_result_defaults(self):
        r = BusinessRuleResult(rule_name="test", passed=False, severity="warning")
        assert r.reason == ""


class TestAdDecision:
    def test_create_decision(self):
        d = AdDecision(selected_ad_id="ad_001", latency_ms=12.5)
        assert d.selected_ad_id == "ad_001"
        assert d.latency_ms == 12.5
        assert isinstance(d.timestamp, datetime)

    def test_decision_defaults(self):
        d = AdDecision(selected_ad_id="ad_001")
        assert d.ranking_scores == {}
        assert d.explanation == {}


class TestPipelineResult:
    def test_create_pipeline_result(self):
        pr = PipelineResult(
            candidate_count=10,
            after_slm=5,
            after_rules=3,
            total_latency_ms=25.0,
        )
        assert pr.candidate_count == 10
        assert pr.after_slm == 5
        assert pr.after_rules == 3
        assert pr.final_winner is None
        assert pr.all_rankings == []

    def test_pipeline_result_with_winner(self, sample_candidates):
        winner = sample_candidates[0]
        pr = PipelineResult(
            candidate_count=5,
            after_slm=3,
            after_rules=2,
            final_winner=winner,
        )
        assert pr.final_winner is not None
        assert pr.final_winner.ad_id == "ad_001"


class TestCampaignMetrics:
    def test_create_metrics(self):
        m = CampaignMetrics(
            campaign_id="camp_001",
            campaign_name="Test Campaign",
            impressions=10000,
            clicks=350,
            conversions=25,
            spend=175.0,
            revenue=520.0,
            ctr=0.035,
            roas=2.97,
        )
        assert m.campaign_id == "camp_001"
        assert m.impressions == 10000
        assert m.roas == 2.97

    def test_metrics_defaults(self):
        m = CampaignMetrics(campaign_id="c1", campaign_name="Test")
        assert m.impressions == 0
        assert m.revenue == 0.0


class TestSerialization:
    def test_user_serialization_roundtrip(self, sample_user):
        data = sample_user.model_dump()
        restored = UserProfile.model_validate(data)
        assert restored == sample_user

    def test_ad_serialization_roundtrip(self, sample_candidates):
        ad = sample_candidates[0]
        data = ad.model_dump()
        restored = CandidateAd.model_validate(data)
        assert restored == ad

    def test_ranking_json_roundtrip(self):
        r = RankingResult(ad_id="ad_001", slm_score=0.8, combined_score=0.75)
        json_str = r.model_dump_json()
        restored = RankingResult.model_validate_json(json_str)
        assert restored.ad_id == "ad_001"
        assert restored.slm_score == 0.8

    def test_revenue_estimate_to_dict(self):
        est = RevenueEstimate(expected_revenue=0.05, revenue_lift=0.5)
        d = est.model_dump()
        assert d["expected_revenue"] == 0.05
        assert "calculation_details" in d

    def test_pipeline_result_serialization(self):
        pr = PipelineResult(candidate_count=3, total_latency_ms=10.0)
        data = pr.model_dump()
        assert data["candidate_count"] == 3
        assert data["final_winner"] is None
