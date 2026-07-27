# AI Agent Backend Benchmark: PostgreSQL vs Vector DB vs OWL Ontology

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**I tested the same 7 loan processing queries against three different AI agent backends. No single architecture won.**

This repository contains the complete benchmark code, all three agent implementations, a query router that achieves 100% accuracy by routing questions to the correct backend, and reproducible results.

---

**Found this useful?** [Star this repo](https://github.com/cloudbadal007/ai-agent-backend-benchmark) to help others find it.  
**Questions or clarifications?** [Open an Issue](https://github.com/cloudbadal007/ai-agent-backend-benchmark/issues) or [Discussion](https://github.com/cloudbadal007/ai-agent-backend-benchmark/discussions). I'm happy to help.

## The Results

| Query | Type | PostgreSQL | ChromaDB (RAG) | OWL + SHACL | Winner |
|-------|------|-----------|----------------|-------------|--------|
| 1. Mortgage eligibility (43% DTI boundary) | Rule validation | ❌ | ❌ | ✅ | Ontology |
| 2. 12-month payment history | Transactional lookup | ✅ | ❌ | ❌ | PostgreSQL |
| 3. Compare appraisal foundation issues | Document synthesis | ❌ | ✅ | ❌ | ChromaDB |
| 4. Employment not verified — approve? | Multi-condition rule | ⚠️ | ❌ | ✅ | Ontology |
| 5. Find similar approved profiles | Similarity search | ⚠️ | ✅ | ❌ | ChromaDB |
| 6. Freelance 1099 income — stable? | Judgment call | ❌ | ✅ | ⚠️ | ChromaDB |
| 7. Mortgage vs auto loan DTI rules | Multi-product rules | ❌ | ⚠️ | ✅ | Ontology |

**Score: PostgreSQL 1 | ChromaDB 3 | Ontology 3**

## Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose (for PostgreSQL)
- OpenAI API key

### Setup (under 10 minutes)

```bash
# Clone
git clone https://github.com/cloudbadal007/ai-agent-backend-benchmark.git
cd ai-agent-backend-benchmark

# Environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL
docker-compose up -d
# Or: docker compose up -d

# Initialize all backends
python -m setup.init_all

# Run the full benchmark
python -m benchmark.run_benchmark
```

### Run individual agents
```bash
# PostgreSQL agent only
python -m agents.pg_agent

# RAG agent only
python -m agents.rag_agent

# Ontology agent only
python -m agents.ontology_agent

# Router (routes to correct backend)
python -m router.query_router
```

### Run tests
```bash
pytest tests/ -v
```

### Verify setup
```bash
python scripts/verify_requirements.py
```

## Documentation

| Document | Description |
|----------|-------------|
| [FAQ](docs/FAQ.md) | Common questions, troubleshooting, and clarifications |
| [CONTRIBUTING](CONTRIBUTING.md) | How to contribute, ask questions, and report issues |

## Architecture

```
                    ┌─────────────────┐
                    │   User Query    │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │  Query Router   │
                    │  (gpt-4o-mini)  │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
    ┌─────────▼──────┐ ┌────▼─────┐ ┌──────▼────────┐
    │  PostgreSQL    │ │ ChromaDB │ │ OWL Ontology  │
    │  Agent         │ │ RAG Agent│ │ SHACL Agent   │
    │                │ │          │ │               │
    │ Transactional  │ │ Document │ │ Rule          │
    │ lookups,       │ │ search,  │ │ validation,   │
    │ aggregations,  │ │ synthesis│ │ compliance,   │
    │ payment history│ │ judgment │ │ audit trails  │
    └────────────────┘ └──────────┘ └───────────────┘
```

## Key Insight

The reason most AI agents give inconsistent answers isn't the LLM — it's that every question gets routed through the same backend. No single backend handles every query type. The router achieves 100% by matching question types to the right architecture.

## Questions & Community

- **Questions or clarifications?** [Open an Issue](https://github.com/cloudbadal007/ai-agent-backend-benchmark/issues)
- **Found a bug?** [Report it](https://github.com/cloudbadal007/ai-agent-backend-benchmark/issues/new)
- **Want to contribute?** See [CONTRIBUTING.md](CONTRIBUTING.md)
- **Found this useful?** Give the repo a **star** so others can find it

## Related Article
[PostgreSQL vs Pinecone vs OWL Ontology: I Tested All Three as AI Agent Backends. None of Them Won.](MEDIUM_ARTICLE_LINK)

## Author
**Pankaj Kumar** — Enterprise AI Architect | Ontology & AI Agent Governance.
[LinkedIn](https://linkedin.com/in/YOUR_LINKEDIN) · [Medium](https://medium.com/@cloudpankaj) · [GitHub](https://github.com/cloudbadal007) · [X](https://twitter.com/CloudyPankaj)

## License
MIT
