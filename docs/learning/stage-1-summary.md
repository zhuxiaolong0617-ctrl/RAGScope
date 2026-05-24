# Stage 1 Summary

Date: 2026-05-24

Chinese version:

```text
docs/learning/stage-1-summary.zh.md
```

Stage 1 built a local command-line RAG baseline that can load real documents, build a vector index, retrieve evidence, generate cited answers, and evaluate both retrieval and answer quality.

This is no longer just scaffolding. It is a complete CLI demo for learning and testing the RAG workflow.

## Completed Capabilities

Stage 1 now supports:

- environment configuration through `.env`,
- document loading for TXT, Markdown, PDF, and DOCX,
- fixed-size and paragraph-aware chunking,
- real OpenAI-compatible embedding API calls,
- Chroma vector storage,
- document ingestion into Chroma,
- chunk search from the vector store,
- prompt assembly from retrieved context,
- real OpenAI-compatible chat model calls,
- source-style bracket citations in answers,
- keyword reranking,
- rule-based query rewrite for one observed weak query pattern,
- retrieval evaluation,
- answer evaluation,
- a practical runbook for operating the project.

The working pipeline is:

```text
source documents
-> load documents
-> split into chunks
-> embed chunks
-> store in Chroma
-> rewrite retrieval query when useful
-> retrieve candidate chunks
-> keyword rerank candidates
-> assemble prompt
-> call chat model
-> return answer with citations
```

## Current Baseline

For the current learning-plan document, use:

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

Current verified results:

```text
retrieval: 16/16 matched
answers:   8/8 passed
tests:     72 passed
```

Recommended one-off question command:

```bash
python scripts/chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

## What Each Evaluation Means

Retrieval evaluation checks whether the expected evidence appears in retrieved chunks.

Answer evaluation checks whether the final answer includes required facts, has bracket citations, and avoids forbidden unsupported claims.

Passing both evaluations means the current demo works for the covered cases. It does not mean the RAG system is universally correct. It means the system now has a measurable baseline instead of vibes.

## Important Learning Milestones

The project showed these RAG lessons in practice:

- Inspect chunks before blaming the model.
- If the correct evidence is not retrieved, answer generation cannot fix it reliably.
- Chunk boundaries matter because headings and details must stay together.
- Real embedding APIs have provider limits, such as batch size.
- `top_k` is a recall tradeoff: too low misses evidence, too high adds noise.
- Reranking improves ordering inside retrieved candidates.
- Reranking cannot recover evidence that was never retrieved.
- Query rewrite can help natural questions become better retrieval queries.
- Query rewrite should be narrow and evaluated, not added because it sounds clever.
- Evaluation sets should grow as the system grows.

## Current Limitations

Stage 1 is a learning-grade CLI demo, not a production system.

Known limitations:

- The query rewrite is a narrow rule for a known learning-plan failure case.
- The keyword reranker is transparent but simple; it is not a semantic reranker.
- Evaluation cases cover the current document, not arbitrary documents.
- Chroma rebuilds are manual.
- There is no web UI.
- There is no multi-user state.
- There is no conversation memory.
- There is no document deletion or incremental index update workflow.
- Source citation currently reports source file and page-like metadata, not rich document anchors.
- Answer evaluation uses deterministic keyword checks, not a model-based judge.

These are acceptable for Stage 1. Do not confuse unfinished production features with failure. The goal was to learn and complete a local RAG baseline.

## Key Files

Project entry:

```text
README.md
```

Operating guide:

```text
docs/learning/stage-1-runbook.md
```

Learning notes:

```text
docs/learning/stage-1-rag-basics.md
```

Evaluation cases:

```text
data/examples/retrieval_eval.jsonl
data/examples/answer_eval.jsonl
```

Main command-line tools:

```text
scripts/inspect_chunks.py
scripts/ingest.py
scripts/search_chunks.py
scripts/preview_prompt.py
scripts/chat_once.py
scripts/evaluate_retrieval.py
scripts/evaluate_answers.py
```

## Recommended Stage 1 Operating Flow

Use this order:

```text
inspect chunks
-> ingest
-> evaluate retrieval
-> evaluate answers
-> ask one-off questions
```

The short version:

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100 --preview 260
python scripts/ingest.py --path data/raw --reset --save-chunks --embedding real
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

If you skip inspection and evaluation, you are not debugging RAG. You are just asking a fluent model to hide pipeline mistakes.

## Stage 2 Options

There are three reasonable Stage 2 directions.

### Option A: Web UI

Build a simple interface for uploading documents, asking questions, and viewing citations.

Best when the goal is project demonstration and real user interaction.

### Option B: RAG Quality

Improve query rewrite, reranking, evaluation reports, and failure analysis.

Best when the goal is deeper RAG engineering skill.

### Option C: Knowledge Base Management

Support multiple collections, document deletion, incremental indexing, and index status.

Best when the goal is moving toward a practical knowledge base tool.

## Recommendation

The best next step is Option A: Web UI.

Reason: Stage 1 already has a working CLI pipeline. A Web UI will make the project easier to use, easier to demonstrate, and better at revealing real interaction problems.

But the Web UI should not replace the pipeline discipline. It should call the same tested backend modules and preserve the same evaluation commands.

## Exit Criteria

Stage 1 can be considered complete when:

- the current baseline commands pass,
- the runbook is accurate,
- the summary is written,
- the user understands what README, runbook, and learning docs are for,
- Stage 2 direction is chosen deliberately.

At this point, Stage 1 is ready for final review.
