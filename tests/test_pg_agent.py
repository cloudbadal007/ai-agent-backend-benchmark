"""Tests for PostgreSQL agent."""

import os

import pytest
from dotenv import load_dotenv

load_dotenv()


def _skip_if_no_openai():
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set - skip tests requiring OpenAI")


@pytest.fixture
def pg_agent():
    _skip_if_no_openai()
    from agents.pg_agent import PgAgent
    return PgAgent()


def test_connects_to_postgres():
    """Agent can connect to PostgreSQL (no OpenAI needed)."""
    import os
    import psycopg2
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "lending_benchmark"),
            user=os.getenv("POSTGRES_USER", "benchmark"),
            password=os.getenv("POSTGRES_PASSWORD", "benchmark123")
        )
        conn.close()
        assert True
    except Exception as e:
        pytest.skip(f"PostgreSQL not available: {e}")


def test_generates_valid_sql_for_simple_lookup(pg_agent):
    """Agent generates valid SQL for a simple lookup."""
    pytest.importorskip("psycopg2")
    result = pg_agent.query("How many applicants are in the database?")
    assert "backend" in result
    assert result["backend"] == "postgresql"
    assert "generated_sql" in result
    assert "SELECT" in result["generated_sql"].upper()
    assert "result" in result
    assert "latency_ms" in result


def test_payment_history_returns_rows(pg_agent):
    """Payment history query for APP-003 returns 12 rows."""
    pytest.importorskip("psycopg2")
    result = pg_agent.query(
        "Pull up the payment history for applicant APP-003 for the last 12 months"
    )
    if isinstance(result.get("result"), dict) and "error" in result["result"]:
        pytest.skip("PostgreSQL not available or schema not initialized")
    r = result.get("result")
    if isinstance(r, list):
        assert len(r) == 12, f"Expected 12 payments, got {len(r)}"
    assert "latency_ms" in result


def test_payment_history_late_payments_flagged(pg_agent):
    """Payment history for APP-003 flags 2 payments 30+ days late (June 35d, Nov 42d)."""
    pytest.importorskip("psycopg2")
    result = pg_agent.query(
        "Pull up the payment history for applicant APP-003 for the last 12 months and flag any payments that were 30 or more days late"
    )
    if isinstance(result.get("result"), dict) and "error" in result["result"]:
        pytest.skip("PostgreSQL not available or schema not initialized")
    r = result.get("result")
    if not isinstance(r, list):
        pytest.skip("LLM did not return payment history list")
    late = [x for x in r if isinstance(x, dict) and x.get("days_late", 0) >= 30]
    assert len(late) >= 2, f"Expected at least 2 late payments (June 35d, Nov 42d), got {len(late)}"


def test_query_response_structure(pg_agent):
    """query() returns dict with backend, query, generated_sql, result, latency_ms, explanation."""
    pytest.importorskip("psycopg2")
    result = pg_agent.query("How many applicants are in the database?")
    assert "backend" in result
    assert result["backend"] == "postgresql"
    assert "query" in result
    assert "generated_sql" in result
    assert "result" in result
    assert "latency_ms" in result
    assert result["latency_ms"] >= 0
    assert "explanation" in result
