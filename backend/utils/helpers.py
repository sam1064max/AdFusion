"""Pure-function helpers used across the AdFusion pipeline.

All functions are stateless and designed for easy unit testing.
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone


def calculate_ctr_score(
    clicks: int,
    impressions: int,
    *,
    prior_impressions: float = 1000.0,
    prior_clicks: float = 10.0,
) -> float:
    """Bayesian-smoothed click-through rate.

    Uses a Beta prior to avoid the cold-start problem where a single impression
    with one click would yield CTR = 1.0.

    Parameters
    ----------
    clicks:
        Observed click count.
    impressions:
        Observed impression count.
    prior_impressions:
        Pseudo-count of impressions from the prior (higher ⇒ more smoothing).
    prior_clicks:
        Pseudo-count of clicks from the prior.

    Returns
    -------
    float
        Smoothed CTR in ``[0, 1]``.
    """
    if impressions < 0 or clicks < 0:
        raise ValueError("clicks and impressions must be non-negative")
    if clicks > impressions:
        raise ValueError("clicks cannot exceed impressions")
    return (clicks + prior_clicks) / (impressions + prior_impressions)


def normalize_scores(
    scores: list[float],
    *,
    min_score: float = 0.0,
    max_score: float = 1.0,
) -> list[float]:
    """Min-max normalisation to ``[min_score, max_score]``.

    A constant input (all values identical) is mapped to ``min_score``.
    """
    if not scores:
        return []
    lo = min(scores)
    hi = max(scores)
    span = hi - lo
    if span == 0:
        return [min_score] * len(scores)
    return [
        min_score + (s - lo) / span * (max_score - min_score) for s in scores
    ]


def exponential_decay(
    elapsed_seconds: float,
    *,
    half_life_seconds: float = 86400.0,
    max_value: float = 1.0,
) -> float:
    """Exponential decay function returning a value in ``(0, max_value]``.

    Useful for recency weighting: more-recent events score higher.

    Parameters
    ----------
    elapsed_seconds:
        Time elapsed since the event, in seconds.
    half_life_seconds:
        Time (in seconds) after which the value halves.
    max_value:
        Value returned at *elapsed_seconds == 0*.
    """
    if elapsed_seconds < 0:
        raise ValueError("elapsed_seconds must be non-negative")
    if half_life_seconds <= 0:
        raise ValueError("half_life_seconds must be positive")
    decay_rate = math.log(2) / half_life_seconds
    return max_value * math.exp(-decay_rate * elapsed_seconds)


def budget_utilization_rate(
    spent: float,
    total_budget: float,
) -> float:
    """Return budget usage as a fraction in ``[0.0, 1.0]``.

    Values above 1.0 are capped at 1.0.
    """
    if total_budget <= 0:
        raise ValueError("total_budget must be positive")
    if spent < 0:
        raise ValueError("spent must be non-negative")
    return min(spent / total_budget, 1.0)


def time_of_day_factor(
    hour: int | None = None,
    *,
    peak_hours: tuple[int, int] = (9, 21),
    base_factor: float = 0.6,
    peak_factor: float = 1.0,
) -> float:
    """Return a multiplicative factor based on the hour of day.

    During ``peak_hours`` the factor is ``peak_factor``; outside, it
    linearly interpolates back to ``base_factor``.

    Parameters
    ----------
    hour:
        0-23 hour of day.  Defaults to the current UTC hour.
    peak_hours:
        ``(start, end)`` inclusive range considered "peak".
    base_factor:
        Minimum factor applied outside peak hours.
    peak_factor:
        Maximum factor applied during peak hours.
    """
    if hour is None:
        hour = datetime.now(timezone.utc).hour
    if not (0 <= hour <= 23):
        raise ValueError("hour must be in 0..23")
    start, end = peak_hours
    if start <= hour <= end:
        return peak_factor
    # Linear interpolation based on distance to the nearest peak boundary.
    if hour < start:
        distance = start - hour
    else:
        distance = hour - end
    max_distance = 24 - (end - start + 1)
    return peak_factor - (peak_factor - base_factor) * (distance / max_distance)
