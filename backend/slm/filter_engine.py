"""SLM (Small Language Model) filtering engine for first-pass ad candidate scoring.

In production this module would wrap a real small language model.  The current
implementation uses a feature-engineering pipeline with configurable weights
that approximates the kind of fast, coarse-grained scoring a distilled model
would produce.  The interface is designed so a real model can be plugged in
with minimal refactoring.
"""

from __future__ import annotations

import math
from typing import Any

from backend.models.schemas import CandidateAd, RankingResult, UserProfile


# ── Default feature weights (sum ≈ 1.0) ────────────────────────────────────

DEFAULT_WEIGHTS: dict[str, float] = {
    "bid": 0.15,
    "ctr": 0.20,
    "quality_score": 0.15,
    "audience_match": 0.25,
    "category_relevance": 0.10,
    "budget_health": 0.08,
    "device_compatibility": 0.04,
    "time_relevance": 0.03,
}


# ── Helpers ─────────────────────────────────────────────────────────────────


def _sigmoid(x: float, midpoint: float = 0.0, steepness: float = 1.0) -> float:
    """Numerically-stable sigmoid."""
    z = steepness * (x - midpoint)
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    exp_z = math.exp(z)
    return exp_z / (1.0 + exp_z)


def _normalise(value: float, min_val: float, max_val: float) -> float:
    """Clamp *value* to [0, 1] based on an expected [min, max] range."""
    if max_val == min_val:
        return 0.5
    return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))


# ── Feature extraction ─────────────────────────────────────────────────────


def compute_features(candidate: CandidateAd, user: UserProfile) -> dict[str, float]:
    """Extract a feature vector from a (candidate, user) pair.

    Every feature is normalised to approximately [0, 1].

    Returns
    -------
    dict[str, float]
        Mapping of feature name → normalised value.
    """

    # ── bid ────────────────────────────────────────────────────────────
    bid_score = _sigmoid(candidate.bid_amount, midpoint=500.0, steepness=0.005)

    # ── ctr ────────────────────────────────────────────────────────────
    ctr_score = max(0.0, min(1.0, candidate.predicted_ctr))

    # ── quality_score ──────────────────────────────────────────────────
    quality = max(0.0, min(1.0, candidate.quality_score))

    # ── audience_match ─────────────────────────────────────────────────
    audience_score = _audience_match(candidate, user)

    # ── category_relevance ─────────────────────────────────────────────
    category_score = _category_relevance(candidate, user)

    # ── budget_health ──────────────────────────────────────────────────
    budget_score = _budget_health(candidate)

    # ── device_compatibility ───────────────────────────────────────────
    device_score = _device_compatibility(candidate, user)

    # ── time_relevance ─────────────────────────────────────────────────
    time_score = _time_relevance(candidate, user)

    return {
        "bid": bid_score,
        "ctr": ctr_score,
        "quality_score": quality,
        "audience_match": audience_score,
        "category_relevance": category_score,
        "budget_health": budget_score,
        "device_compatibility": device_score,
        "time_relevance": time_score,
    }


def _audience_match(candidate: CandidateAd, user: UserProfile) -> float:
    """Score how well the user's profile matches the ad's target audience."""
    target = candidate.target_audience

    # Interest overlap (Jaccard-like).
    user_interests = set(i.lower() for i in user.interests)
    target_interests = set(i.lower() for i in target.get("interests", []))
    if target_interests:
        overlap = len(user_interests & target_interests)
        interest_score = overlap / max(len(target_interests), 1)
    else:
        # No targeting → everyone is a match.
        interest_score = 1.0

    # Age band check.
    age_min = target.get("age_min", 0)
    age_max = target.get("age_max", 150)
    if age_min <= user.age <= age_max:
        age_score = 1.0
    else:
        distance = min(abs(user.age - age_min), abs(user.age - age_max))
        age_score = max(0.0, 1.0 - distance / 20.0)

    # Device check.
    target_devices = [d.lower() for d in target.get("devices", [])]
    if not target_devices:
        device_score = 1.0
    elif user.device.lower() in target_devices:
        device_score = 1.0
    else:
        device_score = 0.2

    # Location check.
    target_locations = [l.lower() for l in target.get("locations", [])]
    if not target_locations:
        location_score = 1.0
    elif user.location.lower() in target_locations:
        location_score = 1.0
    else:
        location_score = 0.3

    return (
        0.40 * interest_score
        + 0.25 * age_score
        + 0.15 * device_score
        + 0.20 * location_score
    )


def _category_relevance(candidate: CandidateAd, user: UserProfile) -> float:
    """Estimate relevance of the ad category to the user's browsing behaviour."""
    browsing = set(h.lower() for h in user.browsing_history)
    category = candidate.category.lower()
    creative_words = set(candidate.creative_text.lower().split())

    # Check if the category appears in the user's browsing history.
    category_match = 1.0 if any(category in b for b in browsing) else 0.0

    # Creative keyword overlap with browsing.
    if browsing and creative_words:
        overlap = len(browsing & creative_words)
        creative_overlap = min(1.0, overlap / max(len(creative_words), 1))
    else:
        creative_overlap = 0.5

    return 0.6 * category_match + 0.4 * creative_overlap


def _budget_health(candidate: CandidateAd) -> float:
    """Return a health score in [0, 1] based on budget status."""
    if candidate.budget_remaining <= 0:
        return 0.0
    # Use a sigmoid centered at a reasonable budget threshold.
    return min(1.0, _sigmoid(candidate.budget_remaining, midpoint=1000.0, steepness=0.002))


def _device_compatibility(candidate: CandidateAd, user: UserProfile) -> float:
    """1.0 if the user's device is in the target list, 0.3 otherwise."""
    target_devices = [d.lower() for d in candidate.target_audience.get("devices", [])]
    if not target_devices:
        return 1.0  # No device targeting.
    if user.device.lower() in target_devices:
        return 1.0
    return 0.3


def _time_relevance(candidate: CandidateAd, user: UserProfile) -> float:
    """Score time-of-day relevance based on user context and campaign objective."""
    time_of_day = user.time_of_day.lower()

    # Different objectives perform better at different times.
    objective = candidate.campaign_objective.lower()
    time_objective_map: dict[str, dict[str, float]] = {
        "awareness": {"morning": 0.7, "afternoon": 0.9, "evening": 0.8, "night": 0.5},
        "consideration": {"morning": 0.6, "afternoon": 0.8, "evening": 0.9, "night": 0.6},
        "conversion": {"morning": 0.5, "afternoon": 0.7, "evening": 0.8, "night": 0.4},
        "retention": {"morning": 0.8, "afternoon": 0.7, "evening": 0.6, "night": 0.3},
    }

    scores = time_objective_map.get(objective, {})
    return scores.get(time_of_day, 0.5)


# ── Engine ─────────────────────────────────────────────────────────────────


class SLMFilterEngine:
    """First-pass scoring engine that simulates a small language model.

    Architecture notes
    ------------------
    * ``compute_features`` extracts a fixed-size feature vector.
    * ``score`` applies a weighted linear combination (optionally with a
      learned non-linear head in a real model).
    * ``filter`` is the async entry-point consumed by the pipeline.

    To swap in a real model you would override ``score`` to call the model
    inference endpoint while keeping ``filter`` unchanged.
    """

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self._weights = dict(weights or DEFAULT_WEIGHTS)
        # Normalise weights to sum to 1.
        total = sum(self._weights.values())
        if total > 0:
            self._weights = {k: v / total for k, v in self._weights.items()}

    # ── Public API ─────────────────────────────────────────────────────

    async def filter(
        self,
        candidates: list[CandidateAd],
        user: UserProfile,
        top_k: int = 10,
    ) -> list[RankingResult]:
        """Score every candidate and return the *top_k* results.

        Parameters
        ----------
        candidates:
            Raw ad candidates from the candidate generation stage.
        user:
            The end-user whose session triggered the ad request.
        top_k:
            Maximum number of results to return.

        Returns
        -------
        list[RankingResult]
            Top-k candidates sorted by descending ``slm_score``.
        """
        results: list[RankingResult] = []

        for ad in candidates:
            features = compute_features(ad, user)
            slm_score = self.score(features)

            # Carry raw ad fields forward so downstream stages (LLM reranker)
            # can reconstruct the full CandidateAd without a separate lookup.
            features["_raw"] = {
                "campaign_id": ad.campaign_id,
                "campaign_name": ad.campaign_name,
                "bid_amount": ad.bid_amount,
                "predicted_ctr": ad.predicted_ctr,
                "category": ad.category,
                "target_audience": ad.target_audience,
                "budget_remaining": ad.budget_remaining,
                "creative_text": ad.creative_text,
                "creative_url": ad.creative_url,
                "quality_score": ad.quality_score,
                "advertiser_id": ad.advertiser_id,
                "campaign_objective": ad.campaign_objective,
                "status": ad.status,
            }

            result = RankingResult(
                ad_id=ad.ad_id,
                slm_score=slm_score,
                features=features,
            )
            results.append(result)

        # Sort descending by score and take top_k.
        results.sort(key=lambda r: r.slm_score, reverse=True)
        return results[:top_k]

    def score(self, features: dict[str, float]) -> float:
        """Compute a weighted linear score from extracted features.

        Override this method to plug in a real model inference call.
        """
        total = 0.0
        for feat, weight in self._weights.items():
            total += features.get(feat, 0.0) * weight
        # Clip to [0, 1].
        return max(0.0, min(1.0, total))
