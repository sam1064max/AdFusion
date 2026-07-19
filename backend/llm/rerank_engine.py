"""LLM (Large Language Model) reranking engine for contextual ad scoring.

In production this module would invoke a large language model with a prompt
that considers the full request context, page content, and competitor ads.
The POC implementation uses deterministic sub-scorers that approximate the
kind of reasoning a real LLM would perform, with explanations generated for
each candidate.
"""

from __future__ import annotations

import math
from typing import Any

from backend.models.schemas import (
    CandidateAd,
    RankingResult,
    UserProfile,
)


# ── Default sub-scorer weights (sum ≈ 1.0) ─────────────────────────────────

DEFAULT_WEIGHTS: dict[str, float] = {
    "campaign_objective_alignment": 0.25,
    "creative_relevance": 0.20,
    "brand_safety": 0.20,
    "budget_optimization": 0.20,
    "competitive_analysis": 0.15,
}


# ── Sub-scorers ────────────────────────────────────────────────────────────


def _campaign_objective_alignment(
    candidate: CandidateAd,
    user: UserProfile,
    context: dict[str, Any],
) -> tuple[float, str]:
    """Score how well the campaign objective aligns with user intent."""
    objective = candidate.campaign_objective.lower()
    browsing = [b.lower() for b in user.browsing_history]
    interests = [i.lower() for i in user.interests]

    # Signal density based on available user data.
    signal_density = min(1.0, (len(browsing) + len(interests)) / 10.0)

    # Check if any browsing history keywords appear in the creative.
    creative_words = set(
        candidate.creative_text.lower().split()
    )
    browsing_set = set(browsing)
    overlap = len(browsing_set & creative_words)
    relevance_boost = min(1.0, overlap / max(len(creative_words), 1)) if creative_words else 0.0

    # Objective-specific multiplier.
    objective_multipliers: dict[str, float] = {
        "awareness": 0.8,
        "consideration": 0.9,
        "conversion": 1.0,
        "retention": 0.85,
    }
    obj_mult = objective_multipliers.get(objective, 0.8)

    score = (0.5 * signal_density + 0.5 * relevance_boost) * obj_mult
    explanation = (
        f"Objective '{objective}' alignment: "
        f"signal_density={signal_density:.2f}, creative_overlap={relevance_boost:.2f}, "
        f"objective_multiplier={obj_mult:.2f}"
    )
    return max(0.0, min(1.0, score)), explanation


def _creative_relevance(
    candidate: CandidateAd,
    user: UserProfile,
    context: dict[str, Any],
) -> tuple[float, str]:
    """Assess how relevant the creative content is to the user."""
    creative_text = candidate.creative_text.lower()
    user_words = set(i.lower() for i in user.interests)
    page_content = context.get("page_content", "")
    page_words = set(page_content.lower().split()) if page_content else set()

    # Interest overlap with creative.
    if user_words:
        interest_overlap = len(user_words & set(creative_text.split()))
        interest_score = min(1.0, interest_overlap / max(len(user_words), 1))
    else:
        interest_score = 0.5

    # Page content overlap with creative.
    if page_words:
        page_overlap = len(page_words & set(creative_text.split()))
        page_score = min(1.0, page_overlap / max(len(page_words), 1))
    else:
        page_score = 0.5

    # Creative quality heuristic – prefer non-empty, longer creatives.
    length_factor = min(1.0, len(creative_text) / 200.0)

    score = 0.4 * interest_score + 0.3 * page_score + 0.3 * length_factor
    explanation = (
        f"Creative relevance: interest_match={interest_score:.2f}, "
        f"page_match={page_score:.2f}, length_factor={length_factor:.2f}"
    )
    return max(0.0, min(1.0, score)), explanation


def _brand_safety(
    candidate: CandidateAd,
    user: UserProfile,
    context: dict[str, Any],
) -> tuple[float, str]:
    """Evaluate brand-safety considerations."""
    # Unsafe keyword lists (abbreviated for POC).
    unsafe_keywords = {"violence", "gambling", "adult", "misinformation", "hate"}

    text = f"{candidate.creative_text} {candidate.campaign_name}".lower()
    found_unsafe = [kw for kw in unsafe_keywords if kw in text]

    if found_unsafe:
        score = 0.1
        explanation = f"Brand safety WARNING: detected unsafe keywords {found_unsafe}"
    else:
        # Check for all-caps screaming or excessive punctuation.
        caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
        exclamation_count = text.count("!")
        tone_penalty = min(0.3, caps_ratio * 0.5 + exclamation_count * 0.02)
        score = max(0.0, 1.0 - tone_penalty)
        explanation = (
            f"Brand safety OK: caps_ratio={caps_ratio:.2f}, "
            f"exclamations={exclamation_count}, tone_penalty={tone_penalty:.2f}"
        )
    return max(0.0, min(1.0, score)), explanation


def _budget_optimization(
    candidate: CandidateAd,
    user: UserProfile,
    context: dict[str, Any],
) -> tuple[float, str]:
    """Score the budget efficiency of showing this ad."""
    budget_remaining = candidate.budget_remaining

    if budget_remaining <= 0:
        return 0.0, "Budget optimization: budget exhausted"

    # Normalise budget remaining against a typical campaign budget.
    budget_ratio = min(1.0, budget_remaining / 10000.0)

    # Check if budget is critically low.
    if budget_ratio < 0.05:
        score = 0.2
        reason = f"budget critically low ({budget_ratio:.0%} of typical budget)"
    elif budget_ratio > 0.95:
        score = 0.5
        reason = f"budget very high ({budget_ratio:.0%} of typical budget) – may be new campaign"
    else:
        # Sweet spot: prefer campaigns with healthy but not excessive budget.
        score = 0.5 + 0.5 * math.sin(budget_ratio * math.pi)
        reason = f"budget healthy ({budget_ratio:.0%} of typical budget)"

    explanation = f"Budget optimization: {reason}"
    return max(0.0, min(1.0, score)), explanation


def _competitive_analysis(
    candidate: CandidateAd,
    user: UserProfile,
    context: dict[str, Any],
) -> tuple[float, str]:
    """Analyse competitive positioning based on available context."""
    competitor_ads = context.get("competitor_ads", [])
    if not competitor_ads:
        return 0.6, "Competitive analysis: no competitor data available"

    # For POC, use bid as a proxy for competitiveness against the field.
    bid = candidate.bid_amount
    # Simulate average competitor bid from competitor_ids list length.
    avg_competitor_bid = len(competitor_ads) * 500.0  # Arbitrary baseline per competitor.

    if avg_competitor_bid == 0:
        ratio = 1.0
    else:
        ratio = bid / avg_competitor_bid

    # Score on a sigmoid around ratio=1.0.
    score = 1.0 / (1.0 + math.exp(-2.0 * (ratio - 1.0)))
    explanation = (
        f"Competitive analysis: bid_ratio={ratio:.2f} "
        f"(candidate bid {bid:.0f} vs avg competitor {avg_competitor_bid:.0f})"
    )
    return max(0.0, min(1.0, score)), explanation


# ── Reasoning generator ────────────────────────────────────────────────────


def _generate_reasoning(
    candidate: CandidateAd,
    sub_scores: dict[str, tuple[float, str]],
) -> str:
    """Compose a human-readable reasoning paragraph for the ranking result."""
    lines = [
        f"Campaign '{candidate.campaign_name}' "
        f"({candidate.campaign_objective}, advertiser={candidate.advertiser_id}):"
    ]
    for name, (score, explanation) in sub_scores.items():
        label = name.replace("_", " ").title()
        lines.append(f"  • {label}: {score:.3f} — {explanation}")
    return "\n".join(lines)


# ── Engine ─────────────────────────────────────────────────────────────────


class LLMRerankEngine:
    """Deep contextual reranking engine that simulates a large language model.

    Architecture notes
    ------------------
    * Each ``_score_*`` method is a sub-scorer returning ``(score, explanation)``.
    * ``rerank`` orchestrates sub-scorers and composes a ``reasoning_text``.
    * To swap in a real LLM, override ``rerank`` to call the model API and
      parse the response into ``RankingResult`` objects, keeping the same
      contract.
    """

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self._weights = dict(weights or DEFAULT_WEIGHTS)
        total = sum(self._weights.values())
        if total > 0:
            self._weights = {k: v / total for k, v in self._weights.items()}

    # ── Public API ─────────────────────────────────────────────────────

    async def rerank(
        self,
        candidates: list[RankingResult],
        user: UserProfile,
        context: dict[str, Any] | None = None,
    ) -> list[RankingResult]:
        """Rerank pre-filtered candidates with deep contextual scoring.

        Parameters
        ----------
        candidates:
            Results from the SLM filter stage (``slm_score`` already set).
        user:
            The end-user profile.
        context:
            Additional request context as a dict.  Recognised keys include:
            ``page_content``, ``ad_slot_id``, ``competitor_ads``, etc.

        Returns
        -------
        list[RankingResult]
            All candidates re-scored with ``llm_score`` populated, sorted
            descending by ``llm_score``.
        """
        ctx = context or {}

        # Build a map from ad_id → candidate ad for lookup.
        # We need the full CandidateAd objects; they aren't stored in RankingResult,
        # so we reconstruct what we need from the features dict.
        results: list[RankingResult] = []

        for result in candidates:
            # Reconstruct a minimal CandidateAd-like context from RankingResult.
            # The features dict carries the raw data we need.
            ad_context = _reconstruct_ad_context(result)

            sub_scores = self._compute_sub_scores(ad_context, user, ctx)
            llm_score = self._weighted_score(sub_scores)
            reasoning = _generate_reasoning(ad_context, sub_scores)

            # Carry forward SLM data, add LLM data.
            enriched = result.model_copy(update={
                "llm_score": llm_score,
                "features": {
                    **result.features,
                    "_llm_reasoning": reasoning,
                    "_llm_sub_scores": {
                        name: score for name, (score, _) in sub_scores.items()
                    },
                },
            })
            results.append(enriched)

        results.sort(key=lambda r: r.llm_score, reverse=True)
        return results

    # ── Internals ──────────────────────────────────────────────────────

    def _compute_sub_scores(
        self,
        ad: CandidateAd,
        user: UserProfile,
        ctx: dict[str, Any],
    ) -> dict[str, tuple[float, str]]:
        """Run all sub-scorers and return their outputs."""
        scorers = {
            "campaign_objective_alignment": _campaign_objective_alignment,
            "creative_relevance": _creative_relevance,
            "brand_safety": _brand_safety,
            "budget_optimization": _budget_optimization,
            "competitive_analysis": _competitive_analysis,
        }
        return {name: fn(ad, user, ctx) for name, fn in scorers.items()}

    def _weighted_score(
        self,
        sub_scores: dict[str, tuple[float, str]],
    ) -> float:
        """Combine sub-scores using configured weights."""
        total = 0.0
        for name, weight in self._weights.items():
            score, _ = sub_scores.get(name, (0.5, ""))
            total += score * weight
        return max(0.0, min(1.0, total))


def _reconstruct_ad_context(result: RankingResult) -> CandidateAd:
    """Reconstruct a CandidateAd from RankingResult data.

    The SLM filter engine stores the original ad fields under
    ``features["_raw"]`` so downstream stages can rebuild the full
    ``CandidateAd`` without an external lookup.
    """
    feats = result.features
    raw = feats.get("_raw", {})

    return CandidateAd(
        ad_id=result.ad_id,
        campaign_id=raw.get("campaign_id", ""),
        campaign_name=raw.get("campaign_name", ""),
        bid_amount=raw.get("bid_amount", 0.0),
        predicted_ctr=raw.get("predicted_ctr", 0.0),
        category=raw.get("category", ""),
        target_audience=raw.get("target_audience", {}),
        budget_remaining=raw.get("budget_remaining", 0.0),
        creative_text=raw.get("creative_text", ""),
        creative_url=raw.get("creative_url", ""),
        quality_score=raw.get("quality_score", 0.5),
        advertiser_id=raw.get("advertiser_id", ""),
        campaign_objective=raw.get("campaign_objective", ""),
        status=raw.get("status", ""),
    )
