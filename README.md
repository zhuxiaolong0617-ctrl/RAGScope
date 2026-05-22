# RAG Learning Project

This is a learning-oriented RAG project. The goal is to build the RAG workflow step by step instead of hiding it behind a single demo script.

Stage 1 focuses on a local command-line baseline:

```text
source documents -> chunks -> embeddings -> Chroma -> retriever -> prompt -> answer with sources
```

## Current Status

The project currently contains the first foundation block:

- project directory structure
- environment configuration template
- tested configuration loader
- first RAG answer prompt template
- document loading for Markdown, TXT, and PDF
- fixed-size chunking
- Chroma vector storage with test embeddings
- local ingest command

The next blocks will add retrieval, model generation, source citations, and command-line chat.

## Setup

Create a local `.env` file from `.env.example` and fill in your real API key:

```bash
copy .env.example .env
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run tests:

```bash
python -m pytest
```

Inspect chunks before building the vector store:

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100
```

Ingest documents into Chroma:

```bash
python scripts/ingest.py --path data/raw --reset --save-chunks
```

Current note: the ingest command uses `DeterministicEmbedding` for learning and local testing. It does not call the real model provider yet.

Search retrieved chunks without calling an LLM:

```bash
python scripts/search_chunks.py "What is RAG?" --top-k 4
```

Use this before building answer generation. If retrieval is wrong, the final answer will be built on bad evidence.

Preview the full prompt before calling an LLM:

```bash
python scripts/preview_prompt.py "What is RAG?" --top-k 4
```

Use this to inspect the exact context and question that will be sent to the model.

Ask one question with the chat model:

```bash
python scripts/chat_once.py "What is RAG?" --top-k 4 --debug
```

Current note: retrieval still uses `DeterministicEmbedding`, so this proves the answer generation chain works. Real semantic retrieval requires connecting the configured embedding API.

## Important Directories

```text
data/raw/          source documents for ingestion
data/processed/    optional chunk inspection output
data/chroma/       local Chroma vector store
data/examples/     chat history and evaluation examples
docs/learning/     learning notes for each stage
prompts/           editable prompt templates
scripts/           command-line entry points
src/rag_app/       core RAG modules
tests/             automated tests
```
