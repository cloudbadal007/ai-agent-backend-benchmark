"""Tests for Ontology agent."""

import pytest
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@pytest.fixture
def ontology_agent():
    from agents.ontology_agent import OntologyAgent
    return OntologyAgent()


def test_ontology_loads(ontology_agent):
    """Ontology loads without errors."""
    assert ontology_agent._shapes_graph is not None
    assert len(ontology_agent._shapes_graph) > 0


def test_app001_approved(ontology_agent):
    """APP-001 (clear approve) → APPROVED."""
    data = {"id": "APP-001", "dti_ratio": 35, "credit_score": 740, "employment_verified": True}
    result = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert result["approved"] is True
    assert len(result.get("violations", [])) == 0


def test_app002_denied(ontology_agent):
    """APP-002 (clear deny) → DENIED (DTI and credit violations)."""
    data = {"id": "APP-002", "dti_ratio": 55, "credit_score": 580, "employment_verified": True}
    result = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert result["approved"] is False
    assert len(result.get("violations", [])) >= 1


def test_app003_boundary_approved(ontology_agent):
    """APP-003 (boundary 43.0%) → APPROVED. Key test for sh:maxInclusive."""
    data = {"id": "APP-003", "dti_ratio": 43.0, "credit_score": 680, "employment_verified": True}
    result = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert result["approved"] is True, f"Expected APPROVED at 43.0% DTI boundary, got violations: {result.get('violations')}"


def test_app003_boundary_exceeds_denied(ontology_agent):
    """APP-003 at 43.1% DTI → DENIED (exceeds QM threshold)."""
    data = {"id": "APP-003", "dti_ratio": 43.1, "credit_score": 680, "employment_verified": True}
    result = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert result["approved"] is False
    assert len(result.get("violations", [])) >= 1


def test_app004_employment_not_verified(ontology_agent):
    """APP-004 (employment not verified) → has violation."""
    data = {"id": "APP-004", "dti_ratio": 28, "credit_score": 760, "employment_verified": False}
    result = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert result["approved"] is False
    violations = result.get("violations", [])
    assert any("employment" in str(v).lower() for v in violations)


def test_personal_loan_no_employment_required(ontology_agent):
    """Personal loan does NOT require employment verification - APP-004 can be approved."""
    data = {"id": "APP-004", "dti_ratio": 28, "credit_score": 760, "employment_verified": False}
    result = ontology_agent.validate(data, "PERSONAL_LOAN")
    assert result["approved"] is True
    assert len(result.get("violations", [])) == 0


def test_mortgage_shapes_dont_apply_to_auto_loan(ontology_agent):
    """Mortgage shapes don't apply to auto loan applications."""
    data = {"id": "APP-005", "dti_ratio": 38, "credit_score": 710, "employment_verified": True}
    mortgage_result = ontology_agent.validate(data, "MORTGAGE_CONV")
    auto_result = ontology_agent.validate(data, "AUTO_LOAN")
    assert mortgage_result["approved"] is True
    assert auto_result["approved"] is True
    # Both should pass - same applicant qualifies for both products


def test_determinism(ontology_agent):
    """Run APP-003 three times, assert identical results."""
    data = {"id": "APP-003", "dti_ratio": 43.0, "credit_score": 680, "employment_verified": True}
    r1 = ontology_agent.validate(data, "MORTGAGE_CONV")
    r2 = ontology_agent.validate(data, "MORTGAGE_CONV")
    r3 = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert r1["approved"] == r2["approved"] == r3["approved"]
    assert r1["violations"] == r2["violations"] == r3["violations"]


def test_validate_response_structure(ontology_agent):
    """validate() returns dict with required keys: backend, approved, violations, latency_ms, deterministic."""
    data = {"id": "APP-001", "dti_ratio": 35, "credit_score": 740, "employment_verified": True}
    result = ontology_agent.validate(data, "MORTGAGE_CONV")
    assert "backend" in result
    assert result["backend"] == "owl_shacl"
    assert "approved" in result
    assert "violations" in result
    assert isinstance(result["violations"], list)
    assert "audit_trail" in result
    assert "latency_ms" in result
    assert result["latency_ms"] >= 0
    assert "deterministic" in result
    assert result["deterministic"] is True
    assert "explanation" in result


def test_product_mapping(ontology_agent):
    """All product types map to correct ontology classes."""
    from agents.ontology_agent import PRODUCT_TO_CLASS
    assert "MORTGAGE_CONV" in PRODUCT_TO_CLASS
    assert "MORTGAGE_FHA" in PRODUCT_TO_CLASS
    assert "AUTO_LOAN" in PRODUCT_TO_CLASS
    assert "PERSONAL_LOAN" in PRODUCT_TO_CLASS
