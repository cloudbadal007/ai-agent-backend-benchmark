"""Tests for benchmark module: test_queries, run_benchmark, results_formatter."""

import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent
QUERIES_PATH = PROJECT_ROOT / "benchmark" / "test_queries.json"
RESULTS_DIR = PROJECT_ROOT / "benchmark" / "results"


def test_test_queries_json_loads():
    """test_queries.json exists and loads with 7 queries."""
    assert QUERIES_PATH.exists()
    data = json.loads(QUERIES_PATH.read_text())
    queries = data.get("queries", [])
    assert len(queries) == 7, f"Expected 7 queries, got {len(queries)}"


def test_test_queries_have_required_fields():
    """Each query has id, query, type, expected_winner, context."""
    data = json.loads(QUERIES_PATH.read_text())
    for q in data["queries"]:
        assert "id" in q
        assert "query" in q
        assert "type" in q
        assert "expected_winner" in q
        assert "context" in q
        assert q["type"] in ("TRANSACTIONAL", "DOCUMENT_SEARCH", "RULE_VALIDATION")


def test_test_queries_types_match_spec():
    """Query types match the benchmark spec."""
    data = json.loads(QUERIES_PATH.read_text())
    expected_types = {
        1: "RULE_VALIDATION",
        2: "TRANSACTIONAL",
        3: "DOCUMENT_SEARCH",
        4: "RULE_VALIDATION",
        5: "DOCUMENT_SEARCH",
        6: "DOCUMENT_SEARCH",
        7: "RULE_VALIDATION",
    }
    for q in data["queries"]:
        assert q["type"] == expected_types[q["id"]], f"Query {q['id']} type mismatch"


def test_results_formatter_load_results():
    """results_formatter can load a results file."""
    from benchmark.results_formatter import load_results
    files = list(RESULTS_DIR.glob("benchmark_results_*.json")) if RESULTS_DIR.exists() else []
    if not files:
        pytest.skip("No benchmark results file exists. Run python -m benchmark.run_benchmark")
    path = sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[0]
    results = load_results(path)
    assert "queries" in results
    assert "scores" in results
    assert "router_accuracy" in results


def test_results_formatter_markdown():
    """results_formatter produces Markdown table."""
    from benchmark.results_formatter import format_markdown_table
    # Use mock results if no file exists
    mock = {
        "queries": [
            {"id": 1, "query": "q1", "postgresql_winner": False, "chromadb_winner": False, "ontology_winner": True, "expected_winner": "ontology"}
        ],
        "scores": {"postgresql": 0, "chromadb": 0, "ontology": 1}
    }
    md = format_markdown_table(mock)
    assert "|" in md
    assert "PostgreSQL" in md
    assert "ChromaDB" in md
    assert "Ontology" in md


def test_results_formatter_aggregate_stats():
    """results_formatter aggregate_stats returns correct keys."""
    from benchmark.results_formatter import aggregate_stats
    mock = {
        "queries": [{}] * 7,
        "scores": {"postgresql": 1, "chromadb": 3, "ontology": 3},
        "router_accuracy": 7
    }
    stats = aggregate_stats(mock)
    assert stats["total_queries"] == 7
    assert stats["postgresql_score"] == 1
    assert stats["chromadb_score"] == 3
    assert stats["ontology_score"] == 3
    assert stats["router_accuracy"] == 7
    assert stats["router_pct"] == 100.0
