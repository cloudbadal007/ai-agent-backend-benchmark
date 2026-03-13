"""Query router: classifies queries and routes to PostgreSQL, RAG, or Ontology agent."""

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent
QUERIES_PATH = PROJECT_ROOT / "benchmark" / "test_queries.json"

ROUTER_PROMPT = """Classify this query into exactly one category:

TRANSACTIONAL - Fetching specific records, payment histories, account 
    balances, aggregations over structured data. Indicators: "pull up", 
    "show me", "list", "how many", "total", specific dates, account IDs,
    payment history requests.

DOCUMENT_SEARCH - Searching unstructured text, comparing documents, 
    synthesizing reports, interpreting guidelines, judgment calls requiring
    nuance. Indicators: "summarize", "compare", "what did the appraiser say",
    "find similar", "does this qualify" (when rules are ambiguous or require
    interpretation rather than threshold checks).

RULE_VALIDATION - Checking deterministic eligibility against formal 
    thresholds, multi-condition compliance checks, yes/no regulatory 
    determinations. Indicators: "eligible", "approved", "qualifies", 
    "meets requirements", specific threshold comparisons, DTI checks,
    credit score minimums.

Respond with ONLY the category name, nothing else."""


class QueryRouter:
    """Routes queries to the appropriate backend based on gpt-4o-mini classification."""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.console = Console()

    def classify(self, query: str) -> str:
        """Classify query into TRANSACTIONAL, DOCUMENT_SEARCH, or RULE_VALIDATION."""
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": ROUTER_PROMPT},
                {"role": "user", "content": query}
            ],
            temperature=0
        )
        cat = (response.choices[0].message.content or "").strip().upper()
        if "TRANSACTIONAL" in cat:
            return "TRANSACTIONAL"
        if "DOCUMENT_SEARCH" in cat or "DOCUMENT SEARCH" in cat:
            return "DOCUMENT_SEARCH"
        if "RULE_VALIDATION" in cat or "RULE VALIDATION" in cat:
            return "RULE_VALIDATION"
        return "DOCUMENT_SEARCH"  # Fallback

    def route(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Classify query, route to appropriate agent, return result with classification.
        """
        context = context or {}
        classification = self.classify(query)

        if classification == "TRANSACTIONAL":
            from agents.pg_agent import PgAgent
            agent = PgAgent()
            result = agent.query(query)
        elif classification == "RULE_VALIDATION":
            from agents.ontology_agent import OntologyAgent
            agent = OntologyAgent()
            applicant_id = context.get("applicant_id") or self._extract_applicant_id(query)
            products = context.get("products") or context.get("product")
            if isinstance(products, str):
                products = [products]
            elif not products:
                products = ["MORTGAGE_CONV"]
            applicant_data = context.get("applicant_data") or self._fetch_applicant(applicant_id)
            if applicant_data and len(products) == 1:
                result = agent.validate(applicant_data, products[0], query)
            elif applicant_data and len(products) > 1:
                results_list = [agent.validate(applicant_data, p, query) for p in products]
                result = {
                    "backend": "owl_shacl",
                    "query": query,
                    "applicant_id": applicant_id,
                    "products": products,
                    "results": results_list,
                    "approved": all(r.get("approved", False) for r in results_list),
                    "violations": [v for r in results_list for v in r.get("violations", [])],
                    "latency_ms": sum(r.get("latency_ms", 0) for r in results_list),
                    "deterministic": True,
                    "explanation": "; ".join(r.get("explanation", "") for r in results_list)
                }
            else:
                result = {"error": "Applicant data not found", "classification": classification}
        else:
            from agents.rag_agent import RAGAgent
            agent = RAGAgent()
            result = agent.query(query)

        result["classification"] = classification
        return result

    def _extract_applicant_id(self, query: str) -> str | None:
        """Extract APP-XXX from query text."""
        import re
        m = re.search(r"APP-\d{3}", query)
        return m.group(0) if m else None

    def _fetch_applicant(self, applicant_id: str | None) -> dict | None:
        """Fetch applicant from PostgreSQL."""
        if not applicant_id:
            return None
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


if __name__ == "__main__":
    router = QueryRouter()
    if QUERIES_PATH.exists():
        data = json.loads(QUERIES_PATH.read_text())
        queries = data.get("queries", [])
    else:
        queries = []

    table = Table(title="Query Router Results")
    table.add_column("ID", style="cyan")
    table.add_column("Query", style="white", max_width=50)
    table.add_column("Classification", style="magenta")
    table.add_column("Result", style="green", max_width=40)

    for q in queries:
        ctx = q.get("context", {})
        result = router.route(q["query"], ctx)
        cls = result.get("classification", "?")
        res_str = ""
        if "approved" in result:
            res_str = "APPROVED" if result["approved"] else "DENIED"
        elif "result" in result:
            res_str = str(result["result"])[:80]
        elif "error" in result:
            res_str = result["error"][:40]
        table.add_row(str(q["id"]), q["query"][:50] + "...", cls, res_str)

    router.console.print(Panel.fit(table, title="Router Demo", border_style="blue"))
