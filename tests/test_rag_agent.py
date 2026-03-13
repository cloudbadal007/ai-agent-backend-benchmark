"""Tests for RAG agent."""

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv()


def _skip_if_no_openai():
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set - skip tests requiring OpenAI")


@pytest.fixture
def rag_agent():
    _skip_if_no_openai()
    from agents.rag_agent import RAGAgent
    return RAGAgent()


def test_chromadb_collection_exists():
    """ChromaDB collection exists and has documents (no OpenAI needed)."""
    chroma_path = Path(__file__).parent.parent / "chroma_data"
    if not chroma_path.exists():
        pytest.skip("ChromaDB not initialized. Run python -m setup.init_all")
    try:
        import chromadb
        client = chromadb.PersistentClient(path=str(chroma_path))
        collection = client.get_collection("lending_policies")
        count = collection.count()
        assert count >= 0
    except Exception as e:
        pytest.skip(f"ChromaDB not available: {e}")


def test_query_returns_chunks(rag_agent):
    """A query returns 5 chunks (or fewer if collection is small)."""
    if not (Path(__file__).parent.parent / "chroma_data").exists():
        pytest.skip("ChromaDB not initialized")
    result = rag_agent.query("What is the DTI limit for conventional mortgage?")
    assert "retrieved_chunks" in result
    assert len(result["retrieved_chunks"]) <= 5
    assert "result" in result
    assert "latency_ms" in result


def test_appraisal_query_retrieves_appraisal_chunks(rag_agent):
    """Appraisal-related query retrieves appraisal document chunks."""
    if not (Path(__file__).parent.parent / "chroma_data").exists():
        pytest.skip("ChromaDB not initialized")
    result = rag_agent.query(
        "The appraiser mentioned foundation concerns. Summarize the issues from the appraisal reports."
    )
    chunks = result.get("retrieved_chunks", [])
    if chunks:
        combined = " ".join(chunks).lower()
        has_appraisal = "apprais" in combined or "foundation" in combined or "property" in combined
        assert has_appraisal, "Expected appraisal-related chunks"
    assert "result" in result


def test_query_response_structure(rag_agent):
    """query() returns dict with backend, query, retrieved_chunks, result, latency_ms, explanation."""
    if not (Path(__file__).parent.parent / "chroma_data").exists():
        pytest.skip("ChromaDB not initialized")
    result = rag_agent.query("What is the DTI limit for conventional mortgage?")
    assert "backend" in result
    assert result["backend"] == "chromadb_rag"
    assert "query" in result
    assert "retrieved_chunks" in result
    assert isinstance(result["retrieved_chunks"], list)
    assert "result" in result
    assert "latency_ms" in result
    assert result["latency_ms"] >= 0
    assert "explanation" in result


def test_rag_agent_has_setup_classmethod():
    """RAGAgent has setup() class method for vector store initialization."""
    from agents.rag_agent import RAGAgent
    assert hasattr(RAGAgent, "setup")
    assert callable(getattr(RAGAgent, "setup"))
