"""LLM (Large Language Model) reranking engine.

This module provides the ``LLMRerankEngine`` which performs deep contextual
reranking of candidates that survived the SLM filter.  In production this
would call a large language model; the POC simulates the behaviour with
rule-based sub-scorers.
"""

from backend.llm.rerank_engine import LLMRerankEngine

__all__ = ["LLMRerankEngine"]
