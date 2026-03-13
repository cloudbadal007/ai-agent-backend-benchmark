"""Tests for setup module: vector_setup, schema, policy docs."""

from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent
DOCS_PATH = PROJECT_ROOT / "docs" / "policy_chunks"
ONTOLOGY_PATH = PROJECT_ROOT / "ontology" / "lending_ontology.ttl"
SCHEMA_PATH = PROJECT_ROOT / "setup" / "postgres_schema.sql"
SEED_PATH = PROJECT_ROOT / "setup" / "seed_data.sql"


def test_policy_chunks_exist():
    """All 6 policy document files exist in docs/policy_chunks/."""
    required = [
        "cfpb_qualified_mortgage.txt",
        "fannie_mae_non_traditional_income.txt",
        "conventional_mortgage_guidelines.txt",
        "auto_loan_guidelines.txt",
        "appraisal_report_property_a.txt",
        "appraisal_report_property_b.txt",
    ]
    assert DOCS_PATH.exists(), f"docs/policy_chunks not found at {DOCS_PATH}"
    for name in required:
        path = DOCS_PATH / name
        assert path.exists(), f"Missing policy chunk: {name}"


def test_vector_setup_chunk_text():
    """chunk_text produces overlapping chunks of correct size."""
    from setup.vector_setup import chunk_text, CHUNK_SIZE, CHUNK_OVERLAP
    text = "A" * 1200  # Longer than one chunk
    chunks = chunk_text(text)
    assert len(chunks) >= 2
    for chunk in chunks:
        assert len(chunk) <= CHUNK_SIZE + 100  # Allow flexibility
    # Overlap: consecutive chunks share content (both contain same substring)
    if len(chunks) >= 2 and len(chunks[0]) >= CHUNK_OVERLAP and len(chunks[1]) >= CHUNK_OVERLAP:
        tail = chunks[0][-CHUNK_OVERLAP:]
        head = chunks[1][:CHUNK_OVERLAP]
        assert tail == head, "Overlapping region should match"


def test_ontology_file_loads():
    """Ontology TTL file loads with rdflib."""
    from rdflib import Graph
    assert ONTOLOGY_PATH.exists()
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="turtle")
    assert len(g) > 0


def test_postgres_schema_file_exists():
    """Postgres schema SQL file exists and defines key tables."""
    assert SCHEMA_PATH.exists()
    content = SCHEMA_PATH.read_text()
    assert "applicants" in content
    assert "payment_history" in content
    assert "loan_products" in content
    assert "approved_loans" in content
    assert "CREATE TABLE" in content


def test_seed_data_file_exists():
    """Seed data SQL file exists and includes test applicants."""
    assert SEED_PATH.exists()
    content = SEED_PATH.read_text()
    assert "APP-001" in content
    assert "APP-003" in content
    assert "APP-004" in content
    assert "APP-005" in content
