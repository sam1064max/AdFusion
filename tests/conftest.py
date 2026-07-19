"""Shared fixtures for AdFusion test suite."""

from __future__ import annotations

import pytest

from backend.models.schemas import CandidateAd, UserProfile


@pytest.fixture
def sample_user() -> UserProfile:
    """A realistic user profile for testing."""
    return UserProfile(
        age=28,
        location="San Francisco",
        interests=["technology", "gadgets", "AI", "coffee"],
        device="mobile",
        time_of_day="afternoon",
        browsing_history=["/tech/reviews", "/ai/news", "/gadgets/top-10"],
        session_id="sess_test_001",
    )


@pytest.fixture
def sample_user_young() -> UserProfile:
    """A younger user for age-restriction tests."""
    return UserProfile(
        age=16,
        location="New York",
        interests=["gaming", "music", "social media"],
        device="mobile",
        time_of_day="evening",
        browsing_history=["/gaming/latest", "/music/top-charts"],
        session_id="sess_test_002",
    )


@pytest.fixture
def sample_user_old() -> UserProfile:
    """An older user for age-restriction tests."""
    return UserProfile(
        age=72,
        location="Chicago",
        interests=["health", "gardening", "cooking"],
        device="desktop",
        time_of_day="morning",
        browsing_history=["/health/tips", "/gardening/spring"],
        session_id="sess_test_003",
    )


@pytest.fixture
def sample_candidates() -> list[CandidateAd]:
    """A set of realistic candidate ads for testing."""
    return [
        CandidateAd(
            ad_id="ad_001",
            campaign_id="camp_001",
            campaign_name="Summer Tech Sale",
            bid_amount=500.0,
            predicted_ctr=0.045,
            category="tech",
            target_audience={
                "interests": ["technology", "gadgets"],
                "age_min": 18,
                "age_max": 65,
                "devices": ["mobile", "desktop"],
                "locations": ["San Francisco", "New York"],
            },
            budget_remaining=5000.0,
            creative_text="Discover the latest tech gadgets at amazing prices",
            creative_url="https://example.com/tech-sale",
            quality_score=0.8,
            advertiser_id="adv_001",
            campaign_objective="conversion",
            status="active",
        ),
        CandidateAd(
            ad_id="ad_002",
            campaign_id="camp_002",
            campaign_name="Brand Awareness Q3",
            bid_amount=300.0,
            predicted_ctr=0.03,
            category="fashion",
            target_audience={
                "interests": ["fashion", "clothing"],
                "age_min": 18,
                "age_max": 45,
                "devices": ["mobile", "tablet"],
            },
            budget_remaining=8000.0,
            creative_text="New fashion trends for the modern lifestyle",
            quality_score=0.7,
            advertiser_id="adv_002",
            campaign_objective="awareness",
            status="active",
        ),
        CandidateAd(
            ad_id="ad_003",
            campaign_id="camp_003",
            campaign_name="Budget Exhausted Campaign",
            bid_amount=200.0,
            predicted_ctr=0.02,
            category="food",
            target_audience={"interests": ["food", "cooking"]},
            budget_remaining=0.0,
            creative_text="Delicious meals delivered to your door",
            quality_score=0.5,
            advertiser_id="adv_003",
            campaign_objective="conversion",
            status="active",
        ),
        CandidateAd(
            ad_id="ad_004",
            campaign_id="camp_004",
            campaign_name="Paused Campaign",
            bid_amount=400.0,
            predicted_ctr=0.035,
            category="travel",
            target_audience={"interests": ["travel", "vacation"]},
            budget_remaining=3000.0,
            creative_text="Explore exotic destinations this holiday season",
            quality_score=0.6,
            advertiser_id="adv_004",
            campaign_objective="consideration",
            status="paused",
        ),
        CandidateAd(
            ad_id="ad_005",
            campaign_id="camp_001",
            campaign_name="Summer Tech Sale - Premium",
            bid_amount=800.0,
            predicted_ctr=0.06,
            category="tech",
            target_audience={
                "interests": ["technology", "AI"],
                "age_min": 21,
                "age_max": 55,
                "devices": ["desktop"],
            },
            budget_remaining=12000.0,
            creative_text="Premium AI-powered tech for professionals",
            creative_url="https://example.com/tech-premium",
            quality_score=0.9,
            advertiser_id="adv_001",
            campaign_objective="conversion",
            status="active",
        ),
    ]


@pytest.fixture
def sample_pipeline() -> dict:
    """Configuration dict for pipeline tests."""
    return {
        "slm_top_k": 5,
        "llm_top_k": 3,
        "budget_utilization_target": 0.8,
        "frequency_cap": 5,
    }
