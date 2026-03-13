"""PostgreSQL agent: natural language to SQL using OpenAI function calling."""

import json
from decimal import Decimal
import os
import time
from typing import Any

import psycopg2
from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console

load_dotenv()

SCHEMA_DESCRIPTION = """
Database: lending_benchmark (PostgreSQL)

Tables:
- applicants: id (VARCHAR PK), name, annual_income, dti_ratio, credit_score, employment_verified, employment_type, state, created_at
- payment_history: id (SERIAL PK), applicant_id (FK), payment_date, amount_due, amount_paid, days_late, loan_type
- loan_products: product_code (VARCHAR PK), product_name, max_dti, min_credit_score, requires_employment_verification, effective_date, description
- approved_loans: id (SERIAL PK), applicant_id (FK), product_code (FK), loan_amount, interest_rate, approval_date, property_type
"""


class PgAgent:
    """Agent that converts natural language queries to SQL and executes against PostgreSQL."""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.console = Console()

    def _get_connection(self) -> psycopg2.extensions.connection:
        """Create database connection."""
        return psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "lending_benchmark"),
            user=os.getenv("POSTGRES_USER", "benchmark"),
            password=os.getenv("POSTGRES_PASSWORD", "benchmark123")
        )

    def _execute_sql(self, sql: str) -> Any:
        """Execute SQL and return results. Uses safe read-only pattern."""
        conn = None
        try:
            conn = self._get_connection()
            # Only allow SELECT for safety
            sql_upper = sql.strip().upper()
            if not sql_upper.startswith("SELECT") and "WITH" not in sql_upper[:20]:
                return {"error": "Only SELECT queries allowed"}
            with conn.cursor() as cur:
                cur.execute(sql)
                if cur.description:
                    columns = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()
                    return [dict(zip(columns, row)) for row in rows]
                return None
        except Exception as e:
            return {"error": str(e)}
        finally:
            if conn:
                conn.close()

    def query(self, question: str) -> dict[str, Any]:
        """
        Process natural language query: generate SQL via LLM, execute, return structured result.
        """
        start = time.perf_counter()
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a SQL expert. Given a database schema and a natural language question, "
                        "generate a single PostgreSQL SELECT query. Return ONLY valid SQL, no explanation. "
                        "Use the exact table and column names from the schema. For date ranges, use the last 12 months from today."
                    },
                    {"role": "user", "content": f"Schema:\n{SCHEMA_DESCRIPTION}\n\nQuestion: {question}"}
                ],
                temperature=0.2
            )
            generated_sql = response.choices[0].message.content.strip()
            # Remove markdown code blocks if present
            if generated_sql.startswith("```"):
                lines = generated_sql.split("\n")
                generated_sql = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
                generated_sql = generated_sql.replace("```sql", "").replace("```", "").strip()

            result = self._execute_sql(generated_sql)

            if isinstance(result, dict) and "error" in result:
                explanation = f"SQL execution failed: {result['error']}"
            else:
                def _serialize(obj: Any) -> Any:
                    if isinstance(obj, Decimal):
                        return float(obj)
                    if isinstance(obj, (list, tuple)):
                        return [_serialize(x) for x in obj]
                    if isinstance(obj, dict):
                        return {k: _serialize(v) for k, v in obj.items()}
                    if hasattr(obj, "isoformat"):
                        return obj.isoformat()
                    return obj

                exp_resp = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "Summarize the query result in 1-2 sentences."},
                        {"role": "user", "content": f"Query: {question}\nResult: {json.dumps(_serialize(result), default=str)[:500]}"}
                    ],
                    temperature=0
                )
                explanation = exp_resp.choices[0].message.content or str(result)[:200]

            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "backend": "postgresql",
                "query": question,
                "generated_sql": generated_sql,
                "result": result,
                "latency_ms": round(latency_ms, 2),
                "explanation": explanation
            }
        except Exception as e:
            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "backend": "postgresql",
                "query": question,
                "generated_sql": "",
                "result": {"error": str(e)},
                "latency_ms": round(latency_ms, 2),
                "explanation": f"Error: {e}"
            }


DEMO_QUERIES = [
    "Is applicant APP-003 with a 43.0% DTI ratio and 680 credit score eligible for a conventional mortgage?",
    "Pull up the payment history for applicant APP-003 for the last 12 months and flag any payments that were 30 or more days late.",
    "The appraiser mentioned foundation concerns in two properties we're considering. Can you summarize the issues from both appraisal reports and compare the severity?",
    "Applicant APP-004 has $110K income, 28% DTI, 760 credit score — but employment isn't verified yet. Can we approve the conventional mortgage?",
    "Find me three recently approved loans with similar profiles to applicant APP-005 — similar income range, DTI, and property type.",
    "Applicant APP-006 is a freelance photographer with income from four 1099 sources totaling $72K/year. Does the non-traditional income qualify as stable for mortgage purposes?",
    "Does applicant APP-005 qualify for both a conventional mortgage AND an auto loan? What are the different DTI limits for each product?",
]


if __name__ == "__main__":
    agent = PgAgent()
    console = Console()
    for i, q in enumerate(DEMO_QUERIES, 1):
        console.print(f"\n[bold]Query {i}:[/bold] {q[:80]}...")
        result = agent.query(q)
        console.print(f"  SQL: {result.get('generated_sql', '')[:100]}...")
        console.print(f"  Result: {str(result.get('result', ''))[:200]}")
        console.print(f"  Latency: {result.get('latency_ms')}ms")
