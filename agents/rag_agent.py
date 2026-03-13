"""RAG agent: ChromaDB vector search + OpenAI synthesis for document-based queries."""

import os
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent
CHROMA_PATH = PROJECT_ROOT / "chroma_data"
COLLECTION_NAME = "lending_policies"
TOP_K = 5


class RAGAgent:
    """Agent that retrieves policy chunks from ChromaDB and synthesizes answers with gpt-4o."""

    def __init__(self) -> None:
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.console = Console()
        self._collection = None

    def _get_collection(self):
        """Lazy load ChromaDB collection."""
        if self._collection is None:
            chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))
            self._collection = chroma_client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"description": "Lending policy documents"}
            )
        return self._collection

    @classmethod
    def setup(cls) -> None:
        """Initialize the vector store from policy documents. Called by init_all.py."""
        from setup.vector_setup import setup
        setup()

    def _embed(self, text: str) -> list[float]:
        """Get embedding for a single query."""
        response = self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding

    def query(self, question: str) -> dict:
        """
        Retrieve top-k chunks, pass to LLM for synthesis. Return structured result.
        """
        start = time.perf_counter()
        try:
            collection = self._get_collection()
            query_embedding = self._embed(question)

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=TOP_K,
                include=["documents", "metadatas"]
            )

            chunks = results["documents"][0] if results["documents"] else []
            metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(chunks)

            retrieved_chunks = [f"[{m.get('source', 'unknown')}] {c}" for m, c in zip(metadatas, chunks)]

            if not chunks:
                result_text = "No relevant policy documents found in the knowledge base."
                explanation = "Vector store may be empty. Run python -m setup.init_all to initialize."
            else:
                context = "\n\n---\n\n".join(retrieved_chunks)
                response = self.client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a lending policy expert. Answer the question using ONLY the provided "
                            "policy document excerpts. If the excerpts don't contain enough information, "
                            "say so. Be precise and cite specific details from the documents. "
                            "Do not make up information not in the excerpts."
                        },
                        {
                            "role": "user",
                            "content": f"Relevant policy excerpts:\n\n{context}\n\nQuestion: {question}"
                        }
                    ],
                    temperature=0.3
                )
                result_text = response.choices[0].message.content
                explanation = f"Retrieved {len(chunks)} chunks from policy documents."

            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "backend": "chromadb_rag",
                "query": question,
                "retrieved_chunks": chunks,
                "result": result_text,
                "latency_ms": round(latency_ms, 2),
                "explanation": explanation
            }
        except Exception as e:
            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "backend": "chromadb_rag",
                "query": question,
                "retrieved_chunks": [],
                "result": f"Error: {e}",
                "latency_ms": round(latency_ms, 2),
                "explanation": str(e)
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
    agent = RAGAgent()
    console = Console()
    for i, q in enumerate(DEMO_QUERIES, 1):
        console.print(f"\n[bold]Query {i}:[/bold] {q[:80]}...")
        result = agent.query(q)
        console.print(f"  Chunks: {len(result.get('retrieved_chunks', []))}")
        console.print(f"  Result: {str(result.get('result', ''))[:200]}")
        console.print(f"  Latency: {result.get('latency_ms')}ms")
