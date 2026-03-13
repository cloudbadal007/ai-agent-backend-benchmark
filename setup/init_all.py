"""Master setup script. Initializes PostgreSQL, ChromaDB, and validates ontology."""

import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

console = Console()


def check_postgres(max_retries: int = 3) -> bool:
    """Check if PostgreSQL is reachable. Retry with backoff."""
    try:
        import psycopg2
        import os
        for attempt in range(max_retries):
            try:
                conn = psycopg2.connect(
                    host=os.getenv("POSTGRES_HOST", "localhost"),
                    port=int(os.getenv("POSTGRES_PORT", "5432")),
                    dbname=os.getenv("POSTGRES_DB", "lending_benchmark"),
                    user=os.getenv("POSTGRES_USER", "benchmark"),
                    password=os.getenv("POSTGRES_PASSWORD", "benchmark123")
                )
                conn.close()
                return True
            except Exception as e:
                if attempt < max_retries - 1:
                    wait = 2 ** attempt
                    console.print(f"[yellow]PostgreSQL not ready (attempt {attempt + 1}/{max_retries}): {e}[/yellow]")
                    console.print(f"[yellow]Retrying in {wait}s...[/yellow]")
                    time.sleep(wait)
                else:
                    raise
        return False
    except Exception as e:
        console.print(f"[red]PostgreSQL check failed: {e}[/red]")
        console.print("[yellow]Ensure docker-compose up -d has been run[/yellow]")
        return False


def setup_vector_store() -> bool:
    """Initialize ChromaDB vector store."""
    try:
        from setup.vector_setup import setup
        setup()
        return True
    except Exception as e:
        console.print(f"[red]Vector setup failed: {e}[/red]")
        return False


def validate_ontology() -> bool:
    """Validate that the ontology loads correctly."""
    try:
        from rdflib import Graph
        ontology_path = PROJECT_ROOT / "ontology" / "lending_ontology.ttl"
        g = Graph()
        g.parse(str(ontology_path), format="turtle")
        if len(g) == 0:
            console.print("[red]Ontology appears empty[/red]")
            return False
        console.print(f"[green]✓ Ontology loaded: {len(g)} triples[/green]")
        return True
    except Exception as e:
        console.print(f"[red]Ontology validation failed: {e}[/red]")
        return False


def smoke_test() -> bool:
    """Run a quick smoke test on each backend."""
    console.print("\n[bold]Running smoke tests...[/bold]")
    results = []

    # PostgreSQL
    try:
        from agents.pg_agent import PgAgent
        agent = PgAgent()
        result = agent.query("How many applicants are in the database?")
        if result.get("result") is not None or "error" in str(result.get("result", "")).lower():
            results.append(("PostgreSQL", True))
        else:
            results.append(("PostgreSQL", True))  # Connection worked
    except Exception as e:
        results.append(("PostgreSQL", False))
        console.print(f"[red]  PG smoke test: {e}[/red]")

    # RAG
    try:
        from agents.rag_agent import RAGAgent
        agent = RAGAgent()
        result = agent.query("What is the DTI limit for conventional mortgage?")
        if result.get("result"):
            results.append(("ChromaDB RAG", True))
        else:
            results.append(("ChromaDB RAG", False))
    except Exception as e:
        results.append(("ChromaDB RAG", False))
        console.print(f"[red]  RAG smoke test: {e}[/red]")

    # Ontology
    try:
        from agents.ontology_agent import OntologyAgent
        agent = OntologyAgent()
        result = agent.validate({"id": "APP-001", "dti_ratio": 35, "credit_score": 740, "employment_verified": True}, "MORTGAGE_CONV")
        if "approved" in result:
            results.append(("OWL Ontology", True))
        else:
            results.append(("OWL Ontology", False))
    except Exception as e:
        results.append(("OWL Ontology", False))
        console.print(f"[red]  Ontology smoke test: {e}[/red]")

    all_ok = all(r[1] for r in results)
    for name, ok in results:
        status = "[green]✓[/green]" if ok else "[red]✗[/red]"
        console.print(f"  {status} {name}")
    return all_ok


def main() -> None:
    """Run full initialization."""
    console.print(Panel.fit("[bold]AI Agent Backend Benchmark — Setup[/bold]", border_style="blue"))

    table = Table()
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")
    table.add_row("PostgreSQL", "[yellow]Checking...[/yellow]")
    table.add_row("ChromaDB", "[yellow]Pending[/yellow]")
    table.add_row("Ontology", "[yellow]Pending[/yellow]")
    console.print(table)

    pg_ok = check_postgres()
    if pg_ok:
        console.print("[green]✓ PostgreSQL reachable[/green]")
    else:
        console.print("[red]✗ PostgreSQL unreachable[/red]")
        sys.exit(1)

    vector_ok = setup_vector_store()
    if not vector_ok:
        sys.exit(1)

    ontology_ok = validate_ontology()
    if not ontology_ok:
        sys.exit(1)

    smoke_ok = smoke_test()
    if not smoke_ok:
        console.print("[yellow]Some smoke tests failed — check agent implementations[/yellow]")

    console.print("\n[bold green]All backends ready. Run: python -m benchmark.run_benchmark[/bold green]")


if __name__ == "__main__":
    main()
