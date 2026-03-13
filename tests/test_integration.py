"""Integration tests - require PostgreSQL, ChromaDB, and OPENAI_API_KEY."""

import json
import os
import pytest
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent
QUERIES_PATH = PROJECT_ROOT / "benchmark" / "test_queries.json"


def _has_full_env() -> bool:
    """Check if all required services are available."""
    if not os.getenv("OPENAI_API_KEY"):
        return False
    chroma_path = PROJECT_ROOT / "chroma_data"
    if not chroma_path.exists():
        return False
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "lending_benchmark"),
            user=os.getenv("POSTGRES_USER", "benchmark"),
            password=os.getenv("POSTGRES_PASSWORD", "benchmark123")
        )
        conn.close()
        return True
    except Exception:
        return False


@pytest.mark.integration
def test_full_benchmark_run():
    """Run benchmark when all services available - validates end-to-end."""
    if not _has_full_env():
        pytest.skip("Full env not available: OPENAI_API_KEY + PostgreSQL + ChromaDB (run init_all)")
    from benchmark.run_benchmark import run_benchmark
    results = run_benchmark()
    assert "queries" in results
    assert len(results["queries"]) == 7
    assert "scores" in results
    assert "router_accuracy" in results
    assert results["scores"]["postgresql"] >= 0
    assert results["scores"]["chromadb"] >= 0
    assert results["scores"]["ontology"] >= 0


@pytest.mark.integration
def test_all_agents_independent():
    """Each agent can be invoked independently."""
    if not _has_full_env():
        pytest.skip("Full env not available")
    from agents.pg_agent import PgAgent
    from agents.rag_agent import RAGAgent
    from agents.ontology_agent import OntologyAgent
    pg = PgAgent()
    rag = RAGAgent()
    ont = OntologyAgent()
    pg_res = pg.query("How many applicants?")
    assert pg_res["backend"] == "postgresql"
    rag_res = rag.query("What is DTI for conventional mortgage?")
    assert rag_res["backend"] == "chromadb_rag"
    ont_res = ont.validate({"id": "APP-001", "dti_ratio": 35, "credit_score": 740, "employment_verified": True}, "MORTGAGE_CONV")
    assert ont_res["backend"] == "owl_shacl"
    assert ont_res["approved"] is True
