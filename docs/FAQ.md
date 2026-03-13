# Frequently Asked Questions

## General

### Why compare these three backends?

Each backend excels at different query types. PostgreSQL handles structured transactional lookups. Vector DBs (ChromaDB) excel at semantic search and document synthesis. OWL + SHACL provide deterministic rule validation and audit trails. The benchmark demonstrates that no single backend wins all scenarios.

### Can I use Pinecone instead of ChromaDB?

The design prefers ChromaDB for easier local setup (no API key). You could adapt `rag_agent.py` to use Pinecone embeddings and queries — the interface is similar. Contributions welcome.

### Is this production-ready?

This is a benchmark and learning project. For production use, you'd want additional error handling, rate limiting, monitoring, and security review. Use it as a reference for architecture decisions.

## Setup & Troubleshooting

### "OPENAI_API_KEY not set"

Create a `.env` file from `.env.example` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-key-here
```

### "PostgreSQL connection failed" / "password authentication failed"

1. Ensure Docker is running
2. Start PostgreSQL: `docker-compose up -d` or `docker compose up -d`
3. Wait ~10 seconds for the container to initialize
4. If you have an existing PostgreSQL on port 5432, either stop it or change `POSTGRES_PORT` in `.env`

### "ChromaDB not initialized"

Run the full setup:

```bash
python -m setup.init_all
```

This requires `OPENAI_API_KEY` (for embeddings). It creates `chroma_data/` with policy document chunks.

### Some tests are skipped

Tests that need PostgreSQL, ChromaDB, or OpenAI will skip when those aren't available. This is intentional. For full verification:

1. Add `OPENAI_API_KEY` to `.env`
2. Run `docker-compose up -d`
3. Run `python -m setup.init_all`
4. Run `pytest tests/ -v`

### Docker Compose vs Docker Compose

Older Docker: `docker-compose` (with hyphen)  
Newer Docker: `docker compose` (space, no hyphen)  
Use whichever works on your system.

## Benchmark & Results

### How long does the full benchmark take?

Roughly 3–5 minutes, depending on API latency. Each query runs against all three backends plus the router.

### Where are results saved?

`benchmark/results/benchmark_results_YYYYMMDD_HHMMSS.json`

### Can I add my own test queries?

Yes. Edit `benchmark/test_queries.json` and add entries with `id`, `query`, `type`, `expected_winner`, `context`, and `why`. Then run `python -m benchmark.run_benchmark`.

## Getting Help

- **Clarifications:** [Open a Discussion](https://github.com/cloudbadal007/ai-agent-backend-benchmark/discussions)
- **Bugs:** [Open an Issue](https://github.com/cloudbadal007/ai-agent-backend-benchmark/issues)
- **Useful project?** Give it a **star** to help others find it
