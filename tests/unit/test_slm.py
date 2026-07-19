"""Tests for the SLM (Small Language Model) filter engine."""

from __future__ import annotations

import pytest

from backend.models.schemas import CandidateAd, RankingResult, UserProfile
from backend.slm.filter_engine import (
    DEFAULT_WEIGHTS,
    SLMFilterEngine,
    _budget_health,
    _category_relevance,
    _device_compatibility,
    _normalise,
    _sigmoid,
    _time_relevance,
    compute_features,
)


class TestHelpers:
    def test_sigmoid_zero(self):
        assert _sigmoid(0.0) == pytest.approx(0.5)

    def test_sigmoid_large_positive(self):
        assert _sigmoid(100.0) == pytest.approx(1.0, abs=1e-6)

    def test_sigmoid_large_negative(self):
        assert _sigmoid(-100.0) == pytest.approx(0.0, abs=1e-6)

    def test_sigmoid_midpoint(self):
        assert _sigmoid(500.0, midpoint=500.0, steepness=0.005) == pytest.approx(0.5)

    def test_normalise_in_range(self):
        assert _normalise(50.0, 0.0, 100.0) == pytest.approx(0.5)

    def test_normalise_clamps_low(self):
        assert _normalise(-10.0, 0.0, 100.0) == 0.0

    def test_normalise_clamps_high(self):
        assert _normalise(200.0, 0.0, 100.0) == 1.0

    def test_normalise_equal_min_max(self):
        assert _normalise(50.0, 50.0, 50.0) == 0.5


class TestFeatureExtraction:
    def test_feature_keys(self, sample_user, sample_candidates):
        features = compute_features(sample_candidates[0], sample_user)
        expected_keys = {
            "bid",
            "ctr",
            "quality_score",
            "audience_match",
            "category_relevance",
            "budget_health",
            "device_compatibility",
            "time_relevance",
        }
        assert set(features.keys()) == expected_keys

    def test_feature_values_in_range(self, sample_user, sample_candidates):
        for ad in sample_candidates:
            features = compute_features(ad, sample_user)
            for name, value in features.items():
                assert 0.0 <= value <= 1.0, f"Feature {name}={value} out of range for {ad.ad_id}"

    def test_ctr_matches_predicted(self, sample_user, sample_candidates):
        ad = sample_candidates[0]
        features = compute_features(ad, sample_user)
        assert features["ctr"] == pytest.approx(ad.predicted_ctr, abs=0.01)

    def test_quality_score_matches(self, sample_user, sample_candidates):
        ad = sample_candidates[0]
        features = compute_features(ad, sample_user)
        assert features["quality_score"] == pytest.approx(ad.quality_score, abs=0.01)

    def test_budget_health_zero_budget(self, sample_user):
        ad = CandidateAd(
            ad_id="ad_zero",
            campaign_id="c1",
            campaign_name="Zero Budget",
            bid_amount=100.0,
            predicted_ctr=0.05,
            category="tech",
            budget_remaining=0.0,
            advertiser_id="adv1",
            campaign_objective="conversion",
            status="active",
        )
        features = compute_features(ad, sample_user)
        assert features["budget_health"] == 0.0

    def test_budget_health_high_budget(self, sample_user):
        ad = CandidateAd(
            ad_id="ad_high",
            campaign_id="c1",
            campaign_name="High Budget",
            bid_amount=100.0,
            predicted_ctr=0.05,
            category="tech",
            budget_remaining=50000.0,
            advertiser_id="adv1",
            campaign_objective="conversion",
            status="active",
        )
        features = compute_features(ad, sample_user)
        assert features["budget_health"] > 0.8

    def test_audience_match_strong(self, sample_user, sample_candidates):
        ad = sample_candidates[0]  # targets tech, mobile, SF
        features = compute_features(ad, sample_user)
        assert features["audience_match"] > 0.5

    def test_audience_match_weak(self, sample_user_old, sample_candidates):
        ad = sample_candidates[0]  # targets 18-65
        features = compute_features(ad, sample_user_old)
        assert features["audience_match"] < 0.7

    def test_device_compatibility_match(self, sample_user, sample_candidates):
        ad = sample_candidates[0]  # targets mobile, desktop
        score = _device_compatibility(ad, sample_user)
        assert score == 1.0

    def test_device_compatibility_no_match(self):
        user = UserProfile(
            age=30,
            location="LA",
            interests=[],
            device="tv",
            time_of_day="morning",
            browsing_history=[],
            session_id="s1",
        )
        ad = CandidateAd(
            ad_id="a1",
            campaign_id="c1",
            campaign_name="Test",
            bid_amount=100.0,
            predicted_ctr=0.05,
            category="tech",
            target_audience={"devices": ["mobile", "desktop"]},
            budget_remaining=1000.0,
            advertiser_id="adv1",
            campaign_objective="conversion",
            status="active",
        )
        score = _device_compatibility(ad, user)
        assert score == 0.3

    def test_time_relevance_conversion_afternoon(self, sample_user, sample_candidates):
        ad = sample_candidates[0]  # conversion objective
        score = _time_relevance(ad, sample_user)  # afternoon
        assert score == 0.7

    def test_time_relevance_awareness_morning(self):
        user = UserProfile(
            age=30,
            location="LA",
            interests=[],
            device="mobile",
            time_of_day="morning",
            browsing_history=[],
            session_id="s1",
        )
        ad = CandidateAd(
            ad_id="a1",
            campaign_id="c1",
            campaign_name="Test",
            bid_amount=100.0,
            predicted_ctr=0.05,
            category="tech",
            budget_remaining=1000.0,
            advertiser_id="adv1",
            campaign_objective="awareness",
            status="active",
        )
        score = _time_relevance(ad, user)
        assert score == 0.7

    def test_category_relevance_with_matching_browsing(self):
        user = UserProfile(
            age=30,
            location="LA",
            interests=["tech"],
            device="mobile",
            time_of_day="morning",
            browsing_history=["tech news", "gadgets review"],
            session_id="s1",
        )
        ad = CandidateAd(
            ad_id="a1",
            campaign_id="c1",
            campaign_name="Test",
            bid_amount=100.0,
            predicted_ctr=0.05,
            category="tech",
            budget_remaining=1000.0,
            creative_text="tech gadgets for everyone",
            advertiser_id="adv1",
            campaign_objective="conversion",
            status="active",
        )
        score = _category_relevance(ad, user)
        assert score > 0.5


class TestSLMScoring:
    def test_score_weighted_linear(self):
        engine = SLMFilterEngine()
        features = {
            "bid": 0.5,
            "ctr": 0.8,
            "quality_score": 0.7,
            "audience_match": 0.9,
            "category_relevance": 0.6,
            "budget_health": 0.5,
            "device_compatibility": 1.0,
            "time_relevance": 0.5,
        }
        score = engine.score(features)
        assert 0.0 <= score <= 1.0
        # With default weights, score should be a weighted average
        assert score > 0.0

    def test_score_zero_features(self):
        engine = SLMFilterEngine()
        features = {k: 0.0 for k in DEFAULT_WEIGHTS}
        assert engine.score(features) == pytest.approx(0.0)

    def test_score_one_features(self):
        engine = SLMFilterEngine()
        features = {k: 1.0 for k in DEFAULT_WEIGHTS}
        assert engine.score(features) == pytest.approx(1.0, abs=0.01)

    def test_score_clipped(self):
        engine = SLMFilterEngine()
        features = {k: 2.0 for k in DEFAULT_WEIGHTS}
        assert engine.score(features) == 1.0

    def test_custom_weights(self):
        weights = {"bid": 1.0, "ctr": 1.0}
        engine = SLMFilterEngine(weights=weights)
        assert pytest.approx(sum(engine._weights.values()), abs=0.01) == 1.0


class TestSLMFilter:
    @pytest.mark.asyncio
    async def test_filter_returns_results(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=5)
        assert len(results) <= 5
        assert all(isinstance(r, RankingResult) for r in results)

    @pytest.mark.asyncio
    async def test_filter_sorted_descending(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=10)
        scores = [r.slm_score for r in results]
        assert scores == sorted(scores, reverse=True)

    @pytest.mark.asyncio
    async def test_filter_top_k_limit(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=2)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_filter_top_k_exceeds_candidates(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=100)
        assert len(results) == len(sample_candidates)

    @pytest.mark.asyncio
    async def test_filter_empty_candidates(self, sample_user):
        engine = SLMFilterEngine()
        results = await engine.filter([], sample_user, top_k=5)
        assert results == []

    @pytest.mark.asyncio
    async def test_filter_populates_features(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=5)
        for r in results:
            assert "_raw" in r.features
            assert "bid" in r.features
            assert "ctr" in r.features

    @pytest.mark.asyncio
    async def test_filter_raw_fields_preserved(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=5)
        for r in results:
            raw = r.features["_raw"]
            assert "campaign_id" in raw
            assert "bid_amount" in raw
            assert "status" in raw

    @pytest.mark.asyncio
    async def test_high_quality_ad_scores_higher(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=10)
        result_map = {r.ad_id: r.slm_score for r in results}
        # ad_005 has highest bid, CTR, quality score and matches user interests
        assert result_map["ad_005"] > result_map.get("ad_003", 0)

    @pytest.mark.asyncio
    async def test_budget_exhausted_scores_low(self, sample_user, sample_candidates):
        engine = SLMFilterEngine()
        results = await engine.filter(sample_candidates, sample_user, top_k=10)
        result_map = {r.ad_id: r.slm_score for r in results}
        # ad_003 has zero budget, should score lower
        assert result_map["ad_003"] < result_map.get("ad_001", 1.0)
