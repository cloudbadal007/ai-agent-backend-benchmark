"""Vector store initializer for ChromaDB. Chunks policy documents and stores embeddings."""

import os
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn

load_dotenv()

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
DOCS_PATH = PROJECT_ROOT / "docs" / "policy_chunks"
CHROMA_PATH = PROJECT_ROOT / "chroma_data"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

console = Console()


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
        if start >= len(text) - overlap:
            break
    return chunks


def setup() -> None:
    """Initialize ChromaDB with policy document chunks. Called by init_all.py."""
    try:
        import chromadb
        from chromadb.config import Settings
        from openai import OpenAI
    except ImportError as e:
        console.print(f"[red]Missing dependency: {e}[/red]")
        raise

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        console.print("[red]OPENAI_API_KEY not set. Add it to .env[/red]")
        raise ValueError("OPENAI_API_KEY required for embeddings")

    if not DOCS_PATH.exists():
        console.print(f"[red]Policy docs path not found: {DOCS_PATH}[/red]")
        raise FileNotFoundError(f"Create docs/policy_chunks/ with policy documents")

    client = OpenAI(api_key=api_key)
    chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    collection_name = "lending_policies"

    # Remove existing collection to ensure fresh setup
    try:
        chroma_client.delete_collection(collection_name)
    except Exception:
        pass

    collection = chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"description": "Lending policy and guideline documents"}
    )

    doc_files = sorted(DOCS_PATH.glob("*.txt"))
    if not doc_files:
        console.print("[yellow]No .txt files found in docs/policy_chunks/[/yellow]")
        return

    all_chunks = []
    all_metadatas = []
    all_ids = []

    with Progress(SpinnerColumn(), text="Processing documents...", console=console) as progress:
        task = progress.add_task("Chunking and embedding...", total=len(doc_files))
        chunk_idx = 0
        for doc_file in doc_files:
            text = doc_file.read_text(encoding="utf-8")
            chunks = chunk_text(text)
            for i, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_metadatas.append({
                    "source": doc_file.name,
                    "chunk_index": i,
                    "document_type": doc_file.stem
                })
                all_ids.append(f"chunk_{chunk_idx}")
                chunk_idx += 1
            progress.update(task, advance=1)

    # Batch embed (OpenAI allows up to 2048 inputs per request, we batch in 100)
    batch_size = 100
    embeddings = []
    with Progress(SpinnerColumn(), text="Embedding chunks...", console=console) as progress:
        task = progress.add_task("Creating embeddings", total=len(all_chunks))
        for i in range(0, len(all_chunks), batch_size):
            batch = all_chunks[i:i + batch_size]
            response = client.embeddings.create(
                model="text-embedding-3-small",
                input=batch
            )
            batch_embeddings = [e.embedding for e in response.data]
            embeddings.extend(batch_embeddings)
            progress.update(task, advance=len(batch))

    collection.add(
        ids=all_ids,
        embeddings=embeddings,
        documents=all_chunks,
        metadatas=all_metadatas
    )

    console.print(f"[green]✓ ChromaDB initialized: {len(all_chunks)} chunks from {len(doc_files)} files[/green]")
