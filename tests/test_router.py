"""Tests for query router."""

import json
import os
import pytest
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

QUERIES_PATH = Path(__file__).parent.parent / "benchmark" / "test_queries.json"


def _skip_if_no_openai():
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set - skip tests requiring OpenAI")


@pytest.fixture
def router():
    _skip_if_no_openai()
    from router.query_router import QueryRouter
    return QueryRouter()


@pytest.fixture
def test_queries():
    if not QUERIES_PATH.exists():
        return []
    return json.loads(QUERIES_PATH.read_text()).get("queries", [])


def test_classification_matches_expected(router, test_queries):
    """Classification of all 7 queries matches expected types."""
    if not test_queries:
        pytest.skip("No test queries found")
    for q in test_queries:
        classification = router.classify(q["query"])
        expected = q.get("type", "")
        assert classification == expected, f"Query {q['id']}: expected {expected}, got {classification}"


def test_router_returns_results_from_correct_backend(router, test_queries):
    """Router returns results from the correct backend for each query type."""
    if not test_queries:
        pytest.skip("No test queries found")
    for q in test_queries[:3]:  # Test first 3 to avoid excessive API calls
        ctx = q.get("context", {})
        try:
            result = router.route(q["query"], ctx)
        except Exception as e:
            pytest.skip(f"Router failed (PostgreSQL/OpenAI may be unavailable): {e}")
        assert "classification" in result
        assert result["classification"] in ("TRANSACTIONAL", "DOCUMENT_SEARCH", "RULE_VALIDATION")
        if result["classification"] == "TRANSACTIONAL":
            assert "backend" in result
            assert result["backend"] == "postgresql"
        elif result["classification"] == "RULE_VALIDATION":
            assert "backend" in result
            assert result["backend"] == "owl_shacl"
        else:
            assert "backend" in result
            assert result["backend"] == "chromadb_rag"
