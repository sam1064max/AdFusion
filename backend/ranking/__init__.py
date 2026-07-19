"""Ranking combiner for merging SLM and LLM scores.

This module provides the ``ScoreCombiner`` which merges results from the SLM
filter and LLM rerank stages into a final ranking with diversity adjustments.
"""

from backend.ranking.combiner import ScoreCombiner

__all__ = ["ScoreCombiner"]
