"""Ontology agent: SHACL validation for deterministic loan eligibility rules."""

import os
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from rdflib import Graph, Literal, Namespace, URIRef
from rich.console import Console
import pyshacl

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent
ONTOLOGY_PATH = PROJECT_ROOT / "ontology" / "lending_ontology.ttl"
LOAN = Namespace("http://fintech.ai/lending#")
SH = Namespace("http://www.w3.org/ns/shacl#")

PRODUCT_TO_CLASS = {
    "MORTGAGE_CONV": LOAN.MortgageApplication,
    "MORTGAGE_FHA": LOAN.FHAMortgageApplication,
    "AUTO_LOAN": LOAN.AutoLoanApplication,
    "PERSONAL_LOAN": LOAN.PersonalLoanApplication,
}


class OntologyAgent:
    """Agent that validates applicant data against SHACL shapes for loan eligibility."""

    def __init__(self) -> None:
        self.console = Console()
        self._data_graph: Graph | None = None
        self._shapes_graph: Graph | None = None
        self._load_ontology()

    def _load_ontology(self) -> None:
        """Load ontology and shapes into graphs."""
        self._data_graph = Graph()
        self._shapes_graph = Graph()
        self._shapes_graph.parse(str(ONTOLOGY_PATH), format="turtle")
        self._data_graph.namespace_manager.bind("loan", LOAN)

    def _applicant_to_rdf(self, applicant_data: dict[str, Any], product: str) -> Graph:
        """Create RDF instance graph from applicant data."""
        g = Graph()
        g.namespace_manager.bind("loan", LOAN)
        app_id = applicant_data.get("id", "unknown")
        uri = URIRef(f"http://fintech.ai/lending#{app_id.lower().replace('-', '_')}")

        cls = PRODUCT_TO_CLASS.get(product, LOAN.MortgageApplication)
        g.add((uri, LOAN.hasApplicantId, Literal(app_id)))
        g.add((uri, URIRef("http://www.w3.org/1999/02/22-rdf-syntax-ns#type"), cls))

        if "dti_ratio" in applicant_data:
            g.add((uri, LOAN.hasDTIRatio, Literal(float(applicant_data["dti_ratio"]))))
        if "credit_score" in applicant_data:
            g.add((uri, LOAN.hasCreditScore, Literal(int(applicant_data["credit_score"]))))
        if "annual_income" in applicant_data:
            g.add((uri, LOAN.hasAnnualIncome, Literal(float(applicant_data["annual_income"]))))
        if "employment_verified" in applicant_data:
            g.add((uri, LOAN.hasEmploymentVerified, Literal(bool(applicant_data["employment_verified"]))))
        if "employment_type" in applicant_data:
            g.add((uri, LOAN.hasEmploymentType, Literal(str(applicant_data["employment_type"]))))
        if "state" in applicant_data:
            g.add((uri, LOAN.hasApplicantState, Literal(str(applicant_data["state"]))))

        return g

    def validate(self, applicant_data: dict[str, Any], product: str, query: str = "") -> dict[str, Any]:
        """
        Validate applicant against SHACL shapes. Returns approval status and violations.
        """
        start = time.perf_counter()
        try:
            data_g = self._applicant_to_rdf(applicant_data, product)
            conforms, results_graph, results_text = pyshacl.validate(
                data_g,
                shacl_graph=self._shapes_graph,
                ontology_graph=self._shapes_graph,
                inference="rdfs",
                abort_on_first=False
            )

            violations = []
            if results_graph:
                for s, p, o in results_graph:
                    if p == SH.resultMessage and o and str(o).strip():
                        violations.append(str(o))

            approved = conforms
            audit_trail = f"Product: {product}, DTI: {applicant_data.get('dti_ratio')}, " \
                         f"Credit: {applicant_data.get('credit_score')}, " \
                         f"Employment verified: {applicant_data.get('employment_verified')}. " \
                         f"SHACL conforms: {conforms}. Violations: {len(violations)}."

            latency_ms = (time.perf_counter() - start) * 1000
            explanation = "APPROVED" if approved else f"PENDING/DENIED: {'; '.join(violations)}" if violations else "Validation completed."

            return {
                "backend": "owl_shacl",
                "query": query or f"Validate {applicant_data.get('id', '')} for {product}",
                "applicant_id": applicant_data.get("id", ""),
                "product": product,
                "approved": approved,
                "violations": violations,
                "audit_trail": audit_trail,
                "latency_ms": round(latency_ms, 2),
                "deterministic": True,
                "explanation": explanation
            }
        except Exception as e:
            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "backend": "owl_shacl",
                "query": query or "",
                "applicant_id": applicant_data.get("id", ""),
                "product": product,
                "approved": False,
                "violations": [str(e)],
                "audit_trail": str(e),
                "latency_ms": round(latency_ms, 2),
                "deterministic": True,
                "explanation": f"Error: {e}"
            }


def _get_applicant_from_db(applicant_id: str) -> dict | None:
    """Fetch applicant data from PostgreSQL for demo/benchmark."""
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "lending_benchmark"),
            user=os.getenv("POSTGRES_USER", "benchmark"),
            password=os.getenv("POSTGRES_PASSWORD", "benchmark123")
        )
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, annual_income, dti_ratio, credit_score, employment_verified, employment_type, state FROM applicants WHERE id = %s",
                (applicant_id,)
            )
            row = cur.fetchone()
        conn.close()
        if row:
            return {
                "id": row[0],
                "annual_income": float(row[1]),
                "dti_ratio": float(row[2]),
                "credit_score": int(row[3]),
                "employment_verified": bool(row[4]),
                "employment_type": row[5] or "W2",
                "state": row[6]
            }
    except Exception:
        pass
    return None


TEST_APPLICANTS = [
    ("APP-001", "MORTGAGE_CONV"),
    ("APP-002", "MORTGAGE_CONV"),
    ("APP-003", "MORTGAGE_CONV"),
    ("APP-004", "MORTGAGE_CONV"),
    ("APP-005", "MORTGAGE_CONV"),
    ("APP-005", "AUTO_LOAN"),
    ("APP-006", "MORTGAGE_CONV"),
]


if __name__ == "__main__":
    agent = OntologyAgent()
    console = Console()
    for app_id, product in TEST_APPLICANTS:
        data = _get_applicant_from_db(app_id)
        if data:
            result = agent.validate(data, product)
            status = "[green]APPROVED[/green]" if result["approved"] else "[red]DENIED[/red]"
            console.print(f"\n{app_id} / {product}: {status}")
            if result["violations"]:
                for v in result["violations"]:
                    console.print(f"  — {v}")
            console.print(f"  Latency: {result['latency_ms']}ms")
    # Determinism check: run APP-003 three times
    console.print("\n[bold]Determinism check (APP-003 x3):[/bold]")
    data = _get_applicant_from_db("APP-003")
    if data:
        r1 = agent.validate(data, "MORTGAGE_CONV")
        r2 = agent.validate(data, "MORTGAGE_CONV")
        r3 = agent.validate(data, "MORTGAGE_CONV")
        same = r1["approved"] == r2["approved"] == r3["approved"] and r1["violations"] == r2["violations"] == r3["violations"]
        console.print(f"  Run 1: approved={r1['approved']}, violations={r1['violations']}")
        console.print(f"  Run 2: approved={r2['approved']}, violations={r2['violations']}")
        console.print(f"  Run 3: approved={r3['approved']}, violations={r3['violations']}")
        console.print(f"  [green]Identical: {same}[/green]" if same else "[red]Mismatch![/red]")
