"""Format benchmark results as Markdown table and Rich console output."""

import json
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table


def load_results(path: str | Path) -> dict:
    """Load benchmark results from JSON file."""
    with open(path) as f:
        return json.load(f)


def format_markdown_table(results: dict) -> str:
    """Produce Markdown table for README and article."""
    lines = [
        "| Query | Type | PostgreSQL | ChromaDB | Ontology | Winner |",
        "|-------|------|------------|----------|----------|--------|"
    ]
    for qr in results.get("queries", []):
        pg = "✅" if qr.get("postgresql_winner") else "❌"
        ch = "✅" if qr.get("chromadb_winner") else "❌"
        on = "✅" if qr.get("ontology_winner") else "❌"
        winner = qr.get("expected_winner", "—")
        qid = qr.get("id", "?")
        qtype = qr.get("type", "")[:20]
        lines.append(f"| {qid} | {qtype} | {pg} | {ch} | {on} | {winner} |")
    scores = results.get("scores", {})
    total = len(results.get("queries", []))
    lines.append("")
    lines.append(f"**Score: PostgreSQL {scores.get('postgresql', 0)} | ChromaDB {scores.get('chromadb', 0)} | Ontology {scores.get('ontology', 0)}**")
    return "\n".join(lines)


def format_rich_table(results: dict) -> None:
    """Display results in Rich console table."""
    console = Console()
    table = Table(title="AI Agent Backend Benchmark — Results")
    table.add_column("Query", style="cyan")
    table.add_column("PostgreSQL", style="green")
    table.add_column("ChromaDB", style="green")
    table.add_column("Ontology", style="green")
    table.add_column("Winner", style="magenta")
    for qr in results.get("queries", []):
        pg = "✓" if qr.get("postgresql_winner") else "✗"
        ch = "✓" if qr.get("chromadb_winner") else "✗"
        on = "✓" if qr.get("ontology_winner") else "✗"
        table.add_row(
            f"Q{qr.get('id')}: {qr.get('query', '')[:50]}...",
            pg, ch, on,
            qr.get("expected_winner", "—")
        )
    console.print(table)
    scores = results.get("scores", {})
    total = len(results.get("queries", []))
    console.print(f"\nFINAL: PostgreSQL {scores.get('postgresql', 0)}/{total} | ChromaDB {scores.get('chromadb', 0)}/{total} | Ontology {scores.get('ontology', 0)}/{total}")
    console.print(f"Router: {results.get('router_accuracy', 0)}/{total}")


def aggregate_stats(results: dict) -> dict[str, Any]:
    """Calculate aggregate statistics."""
    queries = results.get("queries", [])
    scores = results.get("scores", {})
    total = len(queries)
    return {
        "total_queries": total,
        "postgresql_score": scores.get("postgresql", 0),
        "chromadb_score": scores.get("chromadb", 0),
        "ontology_score": scores.get("ontology", 0),
        "router_accuracy": results.get("router_accuracy", 0),
        "router_pct": 100 * results.get("router_accuracy", 0) / total if total else 0
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        # Find latest results file
        results_dir = Path(__file__).parent / "results"
        files = sorted(results_dir.glob("benchmark_results_*.json"), reverse=True)
        path = files[0] if files else None
    else:
        path = sys.argv[1]
    if path and Path(path).exists():
        r = load_results(path)
        format_rich_table(r)
        print("\n--- Markdown ---\n")
        print(format_markdown_table(r))
    else:
        print("No results file found. Run: python -m benchmark.run_benchmark")
