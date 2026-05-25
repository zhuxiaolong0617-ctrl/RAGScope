# RAG Learning Project

This is a learning-oriented RAG project. The goal is to build the RAG workflow step by step instead of hiding it behind a single demo script.

Stage 1 focuses on a local command-line baseline:

```text
source documents -> chunks -> embeddings -> Chroma -> retriever -> prompt -> answer with sources
```

For the practical step-by-step operating guide, read:

```text
docs/learning/stage-1-runbook.md
docs/learning/stage-1-runbook.zh.md
```

For the Stage 1 completion summary, read:

```text
docs/learning/stage-1-summary.md
docs/learning/stage-1-summary.zh.md
```

## Current Status

The project currently contains the first foundation block:

- project directory structure
- environment configuration template
- tested configuration loader
- first RAG answer prompt template
- document loading for Markdown, TXT, PDF, and DOCX
- fixed-size and paragraph-aware chunking
- Chroma vector storage
- local ingest and retrieval commands
- prompt preview
- OpenAI-compatible chat model calls
- OpenAI-compatible embedding model calls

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

By default, ingest uses the real embedding API configured in `.env`. For Alibaba Cloud Model Studio / Bailian, `.env.example` is configured for the OpenAI-compatible endpoint and `text-embedding-v4`.

For offline learning tests that do not call the provider, use:

```bash
python scripts/ingest.py --path data/raw --reset --embedding deterministic
```

Search retrieved chunks without calling an LLM:

```bash
python scripts/search_chunks.py "What is RAG?" --top-k 4
```

Use this before building answer generation. If retrieval is wrong, the final answer will be built on bad evidence.

Important: use the same `--embedding` mode for ingest, search, prompt preview, and chat. If you ingest with `--embedding real`, search with `--embedding real`. If you change embedding models or modes, rebuild Chroma with `--reset`.

Preview the full prompt before calling an LLM:

```bash
python scripts/preview_prompt.py "What is RAG?" --top-k 4
```

Use this to inspect the exact context and question that will be sent to the model.

Answers should cite retrieved context with bracket citations such as `[1]`. Use `--debug` on `chat_once.py` to map those brackets back to retrieved chunks.

Ask one question with the chat model:

```bash
python scripts/chat_once.py "What is RAG?" --top-k 4 --debug
```

This command retrieves chunks with the configured embedding model, assembles the prompt, calls the chat model, and prints sources.

Evaluate retrieval quality with a small JSONL question set:

```bash
python scripts/evaluate_retrieval.py --top-k 4 --embedding real
```

Use this before changing retrieval settings. It reports whether the expected evidence appears in the retrieved chunks and at which rank.

Compare several `top_k` values in one run:

```bash
python scripts/evaluate_retrieval.py --top-k-values 1,2,4 --embedding real
```

Compare retrieval with keyword reranking:

```bash
python scripts/evaluate_retrieval.py --top-k 4 --embedding real --rerank keyword
```

Evaluate final answer quality:

```bash
python scripts/evaluate_answers.py --top-k 4 --embedding real
```

This calls the chat model, so keep the evaluation set small and focused.

Current learning-project evaluation baseline:

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

Recommended one-off question command:

```bash
python scripts/chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

## Stage 2: Web 学习工作台

启动本地 Web 应用：

```powershell
python scripts\serve_web.py
```

打开浏览器：

```text
http://127.0.0.1:8000
```

推荐学习流程：

1. 上传 `.docx`、`.pdf`、`.txt` 或 `.md` 文档。
2. 点击“重建知识库”。
3. 输入问题。
4. 查看答案、来源引用、原始问题、改写后的问题、检索 chunks 和 rerank 分数。

第一版 Web 工作台使用覆盖式重建：每次重建知识库都会清空旧向量集合，再用当前 `data/raw` 文档重新入库。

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
