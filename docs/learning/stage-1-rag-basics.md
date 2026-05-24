# Stage 1 RAG Basics

Stage 1 builds a local command-line RAG baseline.

The core workflow is:

```text
documents -> chunks -> embeddings -> vector store -> retriever -> prompt -> LLM answer
```

## Why Start With Configuration

Before loading documents or calling a model, the project needs a reliable way to read settings:

- which model provider to call
- which chat model to use
- which embedding model to use
- where to store Chroma data
- how large each chunk should be
- how many chunks to retrieve

Keeping these values in configuration makes the project easier to learn and safer to change.

## Key Terms

- `document`: one loaded source item, such as a Markdown file, TXT file, or PDF page.
- `metadata`: extra information attached to text, such as source path, file type, and page number.
- `chunk`: a smaller piece of text created from a larger document.
- `embedding`: a vector representation of text.
- `vector store`: a database that stores embeddings and supports similarity search.
- `retriever`: the part that finds relevant chunks for a question.
- `prompt`: the final instruction and context sent to the chat model.

## Block 2: Document Loading

The loader turns different source files into one internal shape:

```python
Document(
    text="...",
    metadata={
        "source": "...",
        "file_name": "...",
        "file_type": "...",
        "page": None,
    },
)
```

This looks boring, but it is one of the parts beginners often underestimate.

RAG needs this normalization because chunking, embedding, retrieval, and citation should not care whether the original source was Markdown, TXT, PDF, or DOCX. They should receive a list of `Document` objects and continue the pipeline.

Metadata matters because the final answer needs citations. If a chunk does not remember its `source` and `page`, the model may answer correctly but the system cannot show where the evidence came from.

Current loading rules:

- Markdown files become one `Document`.
- TXT files become one `Document`.
- PDF files become one `Document` per page.
- DOCX files become one `Document` with non-empty paragraphs joined together.
- Unsupported file types are rejected explicitly.

The next block will split each `Document.text` into smaller chunks while carrying the metadata forward.

## Block 3: Text Chunking

Large documents usually cannot be sent directly to the model or retrieved as one big block. RAG systems split documents into chunks.

In this project, a chunk has this shape:

```python
Chunk(
    text="...",
    metadata={
        "source": "...",
        "page": 1,
        "chunk_index": 0,
        "chunk_start": 0,
        "chunk_end": 800,
    },
)
```

The first splitter uses fixed-size windows:

```text
chunk_size = 800
chunk_overlap = 100
```

`chunk_size` controls how much text goes into each chunk.

- Too large: retrieval may return a chunk that contains too many unrelated ideas.
- Too small: important context may be split apart.

`chunk_overlap` repeats some text between neighboring chunks.

- Too little overlap: answers may lose context at chunk boundaries.
- Too much overlap: the vector store fills with repeated text, which wastes cost and can reduce retrieval diversity.

The splitter keeps original metadata and adds chunk metadata. This is important because the final answer needs to cite where each retrieved chunk came from.

For paragraph-based documents such as DOCX files, the splitter now prefers paragraph-aware chunks. It keeps neighboring paragraphs together when possible and starts a new chunk at section headings such as `三、第1周` or `七、第5周`.

This matters because structured learning plans often store the answer in the relationship between a heading and the lines below it. If `七、第5周` is in one chunk and `周五：RAG入门` is in another chunk, the retriever may find the activity but lose the week label. That is not a model intelligence problem; that is bad evidence packaging.

Use this command to inspect chunking before building embeddings:

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100
```

If you do not inspect chunks, you are debugging RAG blindfolded. The model will look guilty, but the real bug may be your chunking.

## Block 4: Embedding and Chroma

After chunking, each chunk is still plain text. A vector store cannot search plain text by semantic meaning until the text is converted into an embedding.

An `embedding` is a list of numbers that represents text:

```text
"apple is a fruit" -> [0.91, 0.02, -0.31, ...]
```

Texts with similar meanings should have vectors that are close to each other. This is why vector retrieval can find related chunks even when the user does not use the exact same keywords.

This project separates two responsibilities:

- `EmbeddingModel`: turns text into vectors.
- `ChromaVectorStore`: stores chunks, embeddings, and metadata, then retrieves similar chunks for a query.

The tests use `DeterministicEmbedding` and small fake embeddings. They are not intelligent. They exist so tests are stable, free, and do not depend on API keys or network calls.

Real model embeddings will come from the configured provider later, for example Alibaba Cloud Model Studio / Qwen through an OpenAI-compatible API.

Chroma stores:

- `id`: unique chunk identifier.
- `document`: chunk text.
- `embedding`: numeric vector.
- `metadata`: source, page, chunk index, and other citation data.

When querying Chroma, the question is also embedded. Chroma compares the question vector with stored chunk vectors and returns the nearest chunks.

The returned `score` is a distance-like value from Chroma. Lower distance usually means a closer match when using cosine distance.

Important rule: if you change the embedding model, rebuild the vector store. Different embedding models can produce different vector dimensions and semantic spaces. Reusing old vectors with a new embedding model is how you manufacture nonsense with confidence.

## Block 5: Ingest Pipeline

The ingest pipeline is the first real build step of the RAG system.

It connects the earlier blocks:

```text
load documents -> split chunks -> embed chunks -> save to Chroma
```

The command is:

```bash
python scripts/ingest.py --path data/raw --reset --save-chunks
```

What happens:

1. `load_documents()` reads Markdown, TXT, and PDF files.
2. `split_documents()` turns documents into chunks.
3. `EmbeddingModel` turns chunk text into vectors.
4. `ChromaVectorStore` stores chunk text, embeddings, and metadata.
5. Optional `chunks.jsonl` output lets you inspect what was stored.

For now, the command uses `DeterministicEmbedding`. This is not a real semantic embedding model. It exists so the ingest pipeline can be tested and learned locally without API keys, network calls, or token costs.

This is deliberate. A beginner mistake is to call a paid embedding API before understanding the pipeline. Then every bug costs money and confusion.

The next step is retrieval:

```text
question -> query embedding -> Chroma search -> retrieved chunks
```

Only after retrieval works should the project call the chat model to generate answers.

## Block 6: Retriever

The retriever is the part of RAG that answers this question:

```text
Given a user question, which chunks should the model read?
```

The flow is:

```text
question -> query embedding -> Chroma search -> retrieved chunks
```

The retriever does not generate the final answer. It only returns evidence.

Each retrieved chunk includes:

- `text`: the chunk content.
- `metadata`: source, page, chunk index, and other citation data.
- `score`: Chroma distance score.

Use this command to inspect retrieval:

```bash
python scripts/search_chunks.py "What is RAG?" --top-k 4
```

This command is deliberately separate from chat generation. If retrieval is poor, the model may still produce a fluent answer, but fluency is not correctness. Debug retrieval before blaming the LLM.

The current CLI still uses `DeterministicEmbedding`, so it proves the retrieval pipeline works. It does not prove real semantic quality yet. Real embedding model integration comes later.

## Block 7: Prompt Assembly

After retrieval, the system still does not have an answer. It has evidence.

Prompt assembly turns this:

```text
question + retrieved chunks
```

into this:

```text
instructions + context + question
```

The template lives in:

```text
prompts/rag_qa.md
```

It contains placeholders:

```text
{context}
{question}
```

The project fills `{context}` with retrieved chunks and their source metadata. It fills `{question}` with the user's question.

Use this command to preview the final prompt:

```bash
python scripts/preview_prompt.py "What is RAG?" --top-k 4
```

This command does not call an LLM. That is intentional.

If the prompt contains bad context, missing sources, or confusing instructions, calling a chat model will only make the problem more expensive. Inspect the prompt before blaming the model.

Prompt assembly also extracts source citations from retrieved chunks. These citations come from metadata created during document loading and preserved through chunking and vector storage.

## Block 8: Chat Model and Answer Chain

The answer chain connects:

```text
question -> retriever -> prompt assembly -> chat model -> answer + sources
```

The project now has two separate pieces:

- `OpenAICompatibleChatModel`: sends a `/chat/completions` request to a model provider.
- `answer_question()`: coordinates retrieval, prompt assembly, model generation, and source extraction.

This separation matters. If the HTTP client breaks, it is a model API problem. If the prompt has bad context, it is a retrieval or assembly problem. If sources are missing, it is a metadata pipeline problem.

Use this command for one question:

```bash
python scripts/chat_once.py "What is RAG?" --top-k 4 --debug
```

`--debug` prints retrieved chunks so you can inspect whether the model had good evidence.

The chat client is OpenAI-compatible. For Alibaba Cloud Model Studio / Qwen, the base URL and model are configured through `.env`.

Important limitation at this point: retrieval still uses `DeterministicEmbedding` in the CLI. That means the full chain can run, but semantic retrieval quality is not real yet. Real embedding API integration is the next necessary step before judging answer quality.

## Block 9: Real Embedding API

Now the project can call a real OpenAI-compatible embedding endpoint.

This block adds:

- `OpenAICompatibleEmbedding`: calls `/embeddings` and parses returned vectors.
- `create_embedding_model()`: chooses either real provider embeddings or local deterministic embeddings.
- `--embedding real|deterministic`: lets each CLI command choose the embedding mode.
- Embedding requests are batched so provider limits, such as maximum input count per request, do not break ingest.

The real RAG retrieval flow is now:

```text
document chunks -> real embedding API -> Chroma
question -> same real embedding API -> Chroma similarity search -> retrieved chunks
```

This matters because semantic retrieval only works when documents and questions live in the same vector space. If you ingest chunks with one embedding model and query with another, Chroma is comparing incompatible numbers. That is not the model being stupid; that is you feeding the database a ruler and asking it to behave like a thermometer.

Use real embeddings:

```bash
python scripts/ingest.py --path data/raw --reset --embedding real
python scripts/search_chunks.py "What is RAG?" --top-k 4 --embedding real
python scripts/chat_once.py "What is RAG?" --top-k 4 --embedding real --debug
```

Use deterministic embeddings only for offline learning or tests:

```bash
python scripts/ingest.py --path data/raw --reset --embedding deterministic
python scripts/search_chunks.py "What is RAG?" --top-k 4 --embedding deterministic
```

When you change embedding mode or embedding model, rebuild the vector store with `--reset`.

What you should learn from this block:

- Embedding is not an optional decoration in RAG. It decides what evidence gets retrieved.
- The chat model and embedding model are different jobs.
- Real API calls belong behind a small interface, so tests can mock HTTP and the CLI can stay simple.
- Unit tests should not depend on provider uptime, API keys, or token cost. Use one small real API smoke test after local tests pass.

## Block 10: Real Document Quality Pass

After adding DOCX support and real embeddings, the project was tested with a real Word document:

```text
AI双证书10周学习方案.docx
```

The first inspection exposed a boring but important fact: unsupported files produce zero documents and zero chunks. RAG does not learn from files it cannot load.

After DOCX loading and paragraph-aware splitting, the document produced structured chunks. For example, the chunk for `七、第5周：模型应用与API能力` now keeps `周五：RAG入门` in the same chunk, so the system can answer:

```text
RAG入门安排在第5周 [1]。
```

The prompt was also tightened to require bracket citations like `[1]`. This prevents the model from copying raw metadata lines into the answer.

What you should learn from this block:

- Always inspect chunks before judging answer quality.
- Real provider limits, such as batch size, must be handled in code.
- Good RAG answers start with good chunk boundaries.
- `top_k` retrieval can include the right evidence even when the best chunk is not ranked first. That is where reranking can help later.

## Block 10C: Retrieval Evaluation

Manual spot checks are not enough. If you only try one question and it works, you have learned almost nothing. You need a repeatable way to ask:

```text
For this question, did retrieval return the expected evidence?
If yes, at what rank?
```

The project now includes a small JSONL evaluation file:

```text
data/examples/retrieval_eval.jsonl
```

Each line contains:

```json
{"question": "...", "expected_terms": ["...", "..."]}
```

Run:

```bash
python scripts/evaluate_retrieval.py --top-k 4 --embedding real
```

The script prints total cases, matched cases, hit rate, and the first rank where all expected terms appear in a retrieved chunk.

To compare multiple retrieval depths:

```bash
python scripts/evaluate_retrieval.py --top-k-values 1,2,4 --embedding real
```

This reports `average_rank` as well as hit rate. A higher hit rate with a worse average rank means the system is finding the answer only after looking at more chunks.

Current real-document result:

```text
top_k=1 -> hit_rate 0.33, average_rank 1.00
top_k=2 -> hit_rate 0.67, average_rank 1.50
top_k=4 -> hit_rate 1.00, average_rank 2.00
```

This means the system can retrieve the needed evidence within `top_k=4`, but the best evidence is not always ranked first. That is the first honest signal that a reranker may be useful later.

What you should learn from this block:

- RAG quality needs evaluation cases, not vibes.
- A hit at rank 3 is usable for generation, but weaker than a hit at rank 1.
- Evaluation should come before reranking, query rewriting, or parameter tuning.

## Block 11: Answer Evaluation

Retrieval evaluation checks whether the right evidence is available. Answer evaluation checks whether the final answer uses that evidence correctly.

The project now includes:

```text
data/examples/answer_eval.jsonl
scripts/evaluate_answers.py
```

Each answer evaluation case contains:

```json
{
  "question": "...",
  "expected_answer_terms": ["..."],
  "forbidden_terms": ["..."]
}
```

Run:

```bash
python scripts/evaluate_answers.py --top-k 4 --embedding real
```

The script calls the full RAG answer chain and checks:

- whether the answer contains required facts,
- whether it includes bracket citations such as `[1]`,
- whether it contains forbidden unsupported claims.

Current real-document result:

```text
cases: 3
passed: 3
pass_rate: 1.00
```

This does not prove the whole system is universally correct. It proves these specific high-value questions are passing repeatable checks. That is the right level of humility for RAG work.

What you should learn from this block:

- The final answer needs its own evaluation; retrieval quality is necessary but not sufficient.
- Deterministic checks are cheap and stable, so use them before introducing model-based judges.
- Keep answer evaluation sets small at first, because each case calls the chat model.

## Block 12: Keyword Reranking

The vector store retrieves candidate chunks by embedding similarity. Sometimes the right chunk is present, but not ranked first.

In the current evaluation set, the question:

```text
第8周的主作品集项目是什么？
```

found the right chunk at rank 3 without reranking. That is usable, but not ideal. The model had to look past two weaker chunks before seeing the best evidence.

This block adds a transparent keyword reranker:

```text
vector search top-k candidates -> keyword rerank -> prompt context
```

Run:

```bash
python scripts/evaluate_retrieval.py --top-k 4 --embedding real --rerank keyword
```

Current comparison:

```text
without rerank: hit_rate 1.00, average_rank 2.00
keyword rerank: hit_rate 1.00, average_rank 1.33
```

The `第8周` question moved from rank 3 to rank 1.

The reranker is deliberately simple. It compares lexical features from the question and chunk text, then stores a `rerank_score` in chunk metadata. This makes it easy to inspect why a chunk moved.

Important limitation: reranking only reorders chunks already retrieved by vector search. If the correct chunk is not in `top_k`, this reranker cannot recover it.

What you should learn from this block:

- Reranking improves precision inside the candidate set.
- It does not solve recall failure.
- A simple transparent baseline is useful before buying or integrating a black-box rerank API.

## Block 13: Expanded Evaluation Set

Three evaluation questions are not enough. They are useful for smoke testing, but too small to support real decisions.

The evaluation sets now cover more of the learning-plan document:

```text
retrieval_eval.jsonl -> 15 questions
answer_eval.jsonl    -> 8 questions
```

The retrieval cases cover:

- daily learning time,
- overall study structure,
- daily fixed template,
- weekly tasks from week 1 to week 10,
- RAG introduction,
- portfolio project,
- exam preparation,
- career routes.

Current baseline:

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
python scripts/evaluate_answers.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

Current result:

```text
retrieval: 15/15 matched, hit_rate 1.00, average_rank 1.07
answers:   8/8 passed,  pass_rate 1.00
```

This does not mean the RAG system is finished. It means the evaluation net is now wide enough to catch more than the most obvious failures.

One important lesson from this block: broader evaluation exposed that `top_k=4` was too narrow for some week-level detail questions. With `top_k=8` and keyword reranking, the system retrieved the expected evidence reliably.

What you should learn from this block:

- Evaluation sets should grow with the system.
- More questions can expose recall problems that small demos hide.
- A realistic baseline includes the retrieval depth and reranking mode, not just the model name.

## Block 14: Rule-Based Query Rewrite

Query rewrite changes the retrieval query, not the user's final question.

The observed failure case was:

```text
第2周周五要产出什么？
```

This is a natural question, but it is too generic for vector search. The document says the relevant section as:

```text
第2周 ... 周五：数据质量评估 ... 输出：指标解释卡片
```

The rule-based rewriter expands that query to:

```text
第2周 数据质量评估 周五 输出 指标解释卡片
```

Run:

```bash
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite none
python scripts/evaluate_retrieval.py --top-k 8 --embedding real --rerank keyword --rewrite rule
```

Current comparison:

```text
rewrite none -> retrieval 15/16 matched, hit_rate 0.94
rewrite rule -> retrieval 16/16 matched, hit_rate 1.00
```

Answer evaluation still passes:

```text
answers: 8/8 passed, pass_rate 1.00
```

Important limitation: this is not a general query understanding system. It is a narrow, transparent rule based on a real failure case. That is intentional. A small honest rule is better than a large vague rule that quietly rewrites user intent.

What you should learn from this block:

- Query rewrite helps when user wording is natural but weak for retrieval.
- It should be evaluated against failure cases, not added because it sounds advanced.
- Rewriting should serve retrieval while preserving the original user question for final answering.
