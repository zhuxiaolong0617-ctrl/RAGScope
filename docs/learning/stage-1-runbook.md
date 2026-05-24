# Stage 1 Runbook

Chinese version:

```text
docs/learning/stage-1-runbook.zh.md
```

This runbook is the practical operating guide for the current command-line RAG project.

Use it when you forget which command comes first. That is normal. What is not normal is guessing and then blaming the model.

For the Stage 1 completion summary, read:

```text
docs/learning/stage-1-summary.md
```

## Current Baseline

For the current learning-plan document, use this baseline:

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

Current verified result:

```text
retrieval: 16/16 matched
answers:   8/8 passed
```

## Normal Workflow

1. Put source documents in:

```text
data/raw
```

Supported formats:

```text
.txt
.md
.pdf
.docx
```

2. Inspect chunks before ingesting:

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100 --preview 260
```

Look for:

- unreadable text,
- broken paragraphs,
- missing section headings,
- chunks that split the answer away from its heading.

3. Rebuild Chroma after document, chunking, or embedding changes:

```bash
python scripts/ingest.py --path data/raw --reset --save-chunks --embedding real
```

If you change source documents, chunking behavior, embedding model, or embedding mode, rebuild. Reusing stale vectors is how you create confident nonsense.

4. Evaluate retrieval:

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

If retrieval fails, do not debug the chat model yet. The answer model cannot cite evidence that retrieval did not find.

5. Evaluate answers:

```bash
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

This calls the chat model. Keep the evaluation set focused unless you enjoy turning money into logs.

6. Ask a single question:

```bash
python scripts/chat_once.py "第8周的主作品集项目是什么？" --top-k 8 --embedding real --rerank keyword --rewrite rule --debug
```

Use `--debug` when learning. It shows which chunks the model saw.

## What Each Step Proves

`inspect_chunks.py` proves the source text was loaded and packaged sensibly.

`ingest.py` proves chunks can be embedded and stored.

`evaluate_retrieval.py` proves the system can find expected evidence.

`evaluate_answers.py` proves the final answer contains required facts and citations.

`chat_once.py` proves the user-facing chain works for one question.

## Recommended Parameters

```text
embedding: real
top_k: 8
rerank: keyword
rewrite: rule
```

Why:

- `real` uses the configured embedding API.
- `top_k=8` gives enough candidate chunks for the current document.
- `keyword` rerank moves better lexical matches upward.
- `rule` rewrite fixes one known weak query pattern in this learning-plan document.

## Failure Guide

If `documents: 0` during chunk inspection:

- Check that files are in `data/raw`.
- Check that the file type is supported.
- Current supported formats are TXT, Markdown, PDF, and DOCX.

If chunks look unreadable:

- The loader may not support the document content well.
- Try exporting the document to TXT or PDF for comparison.

If retrieval misses expected evidence:

- Run the same question with a larger `--top-k`.
- Compare `--rerank none` and `--rerank keyword`.
- Try `--rewrite rule` only if the question matches a known weak pattern.
- Inspect the expected chunk manually with `search_chunks.py`.

If retrieval passes but answer evaluation fails:

- Check whether the answer lacks a citation.
- Check whether the prompt is too vague.
- Check whether the expected answer terms are too strict or poorly chosen.
- Use `chat_once.py --debug` to inspect the retrieved chunks.

If API calls fail:

- Confirm `.env` exists in the project root.
- Confirm `LLM_API_KEY` is present.
- Confirm `LLM_BASE_URL` is the OpenAI-compatible endpoint.
- For Alibaba Cloud Bailian, the project expects:

```text
https://dashscope.aliyuncs.com/compatible-mode/v1
```

## Cheap Local Mode

For offline pipeline checks without provider calls:

```bash
python scripts/ingest.py --path data/raw --reset --embedding deterministic
python scripts/search_chunks.py "你的问题" --top-k 8 --embedding deterministic
```

Do not use deterministic retrieval to judge semantic quality. It is a wiring test, not intelligence.

## When To Rebuild

Rebuild Chroma with `--reset` after:

- changing source documents,
- changing chunking logic,
- changing `CHUNK_SIZE` or `CHUNK_OVERLAP`,
- changing embedding model,
- switching between `deterministic` and `real` embedding.

You do not need to rebuild after changing:

- prompt wording,
- `top_k`,
- reranking mode,
- query rewrite mode,
- answer evaluation cases.

## Current Learning Rule

Inspect first. Ingest second. Evaluate retrieval third. Evaluate answers fourth. Chat last.

If you skip straight to chat and the answer is bad, you have not debugged RAG. You have merely asked a fluent system to hide your pipeline mistakes.
