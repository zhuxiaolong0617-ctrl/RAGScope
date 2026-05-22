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

The next blocks will add document loading, chunking, embeddings, Chroma storage, retrieval, and command-line chat.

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
