# RAG Learning Project Design

Date: 2026-05-22

## 1. Project Goal

This project is a learning-oriented RAG engineering project for building practical AI application and Agent development skills. It is not only a demo. It is designed to help the learner understand and operate the full RAG workflow:

```text
Source documents -> document loading -> text chunking -> embedding -> vector store
-> retrieval -> prompt assembly -> model generation -> source citation -> review
```

The first version focuses on local personal learning. It will not include login, permissions, multi-user knowledge bases, cloud deployment, or a complex frontend.

## 2. Stage Roadmap

### Stage 1: Command-Line RAG Baseline

Build a local command-line RAG workflow that can:

- Import Markdown, TXT, and PDF files.
- Split documents into chunks.
- Generate embeddings.
- Store vectors in Chroma.
- Retrieve relevant chunks for a question.
- Generate a Chinese answer with source citations.
- Show retrieval details in debug mode.
- Save question and answer records to JSONL.

### Stage 2: Learning Enhancement

Add learning and review material around the first version:

- Compare different `chunk_size` and `chunk_overlap` values.
- Record retrieval failures.
- Prepare a small manual evaluation question list.
- Explain RAG concepts in learning documents.
- Turn chat history into future evaluation examples.

### Stage 3: FastAPI Service

Wrap the RAG workflow in API endpoints, such as:

```text
POST /documents/ingest
POST /chat
GET /chunks/search
GET /health
```

This stage introduces AI application backend development.

### Stage 4: Simple Web Application

Add a lightweight web interface for:

- Uploading Markdown, TXT, and PDF files.
- Asking questions.
- Viewing source citations.
- Expanding retrieved chunks.
- Seeing active model and retrieval settings.

### Stage 5: Agent Extension

Build on the RAG base with tool-like capabilities:

- Retrieve knowledge.
- Summarize documents.
- Compare RAG project architectures.
- Generate learning cards.
- Generate review questions.
- Create learning plans from chat history.

### Stage 6: Production-Oriented Extensions

Explore more production-like capabilities after the core workflow is understood:

- Chroma to pgvector.
- JSONL logs to SQLite or PostgreSQL.
- Local single-user app to multi-user app.
- Local running to cloud deployment.
- Manual evaluation to semi-automated evaluation.
- Basic vector retrieval to hybrid search and reranking.

## 3. Technical Stack

### Language

Use Python because it is the most common language for RAG, AI applications, and Agent development.

### Local Environment

The current machine has:

- Python 3.14.3
- pip
- venv
- VS Code
- Git

Python 3.14 is very new, so some AI ecosystem dependencies may not support it yet. The implementation plan will use this strategy:

- First try the current Python 3.14 environment.
- If LangChain, Chroma, PDF parsing, or related dependencies fail, switch to Python 3.11 or 3.12.
- Document why Python 3.10-3.12 is often safer for AI projects.

### RAG Framework

Use LangChain for the first version, while keeping the workflow visible through clear modules and debug output. The project should explain what LangChain is doing behind the scenes instead of hiding the RAG concepts.

Core concepts to expose:

- Document loader
- Text splitter
- Embedding model
- Vector store
- Retriever
- Prompt template
- LLM answer generation
- Source citation

### Vector Store

Use Chroma for the first version because it is simple for local learning and integrates well with LangChain.

Keep pgvector as a future production-oriented upgrade path.

### Model Provider

Default to Alibaba Cloud Model Studio / Qwen through an OpenAI-compatible API.

The first version should use configuration to avoid hard-coding one provider:

```env
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=your_api_key_here
CHAT_MODEL=qwen-flash
EMBEDDING_MODEL=text-embedding-v4
```

The real `.env` file must not be committed.

### Model Decoupling

The implementation should support provider switching at the configuration layer:

- Changing the chat model usually only requires changing `CHAT_MODEL`.
- Changing the embedding model requires rebuilding the vector database because embedding dimensions and semantic spaces can differ.
- The first version should not include a complex multi-provider management system.

## 4. Project Structure

Use a learning-oriented structure:

```text
RAG/
  data/
    raw/
    processed/
    chroma/
    examples/

  docs/
    learning/
    roadmap.md
    setup.md
    superpowers/
      specs/

  prompts/
    rag_qa.md

  scripts/
    ingest.py
    chat.py
    inspect_chunks.py

  src/
    rag_app/
      config.py
      loaders.py
      splitters.py
      embeddings.py
      vectorstore.py
      retriever.py
      generator.py
      logging.py
      types.py

  tests/
    test_config.py
    test_splitters.py

  .env.example
  .gitignore
  README.md
  requirements.txt
```

Each module has a focused purpose:

- `loaders.py`: load Markdown, TXT, and PDF files.
- `splitters.py`: split text into chunks.
- `embeddings.py`: configure the embedding client.
- `vectorstore.py`: initialize and use Chroma.
- `retriever.py`: retrieve relevant chunks.
- `generator.py`: assemble prompts and call the chat model.
- `logging.py`: save JSONL chat history.
- `types.py`: define shared data structures.

## 5. Data Flow

### Ingestion Flow

The user places source files in `data/raw/` and runs:

```bash
python scripts/ingest.py --path data/raw
```

The system will:

```text
Scan files
-> detect file type
-> load Markdown, TXT, or PDF content
-> add metadata such as source, file_type, page, and created_at
-> split text into chunks
-> generate embeddings
-> store chunks and vectors in Chroma
-> optionally save chunk records to data/processed/chunks.jsonl
```

Default chunking settings:

```text
chunk_size = 800
chunk_overlap = 100
```

These values should be configurable for learning experiments.

### Question Answering Flow

The user starts an interactive command-line chat:

```bash
python scripts/chat.py
```

The system will:

```text
Receive question
-> embed the question
-> retrieve top_k chunks from Chroma
-> load prompts/rag_qa.md
-> assemble context and question into a prompt
-> call the Qwen chat model
-> return the answer
-> print source citations
-> save a JSONL chat record
```

Default retrieval setting:

```text
top_k = 4
```

## 6. Command-Line Interface

### Ingest Documents

```bash
python scripts/ingest.py --path data/raw
```

Optional arguments:

```bash
python scripts/ingest.py --path data/raw --chunk-size 800 --chunk-overlap 100
python scripts/ingest.py --path data/raw --reset
```

`--reset` clears the existing vector store before reimporting. It is useful after changing chunking settings or embedding models.

### Inspect Chunks

```bash
python scripts/inspect_chunks.py
```

This command helps the learner inspect:

- Number of chunks.
- Source file for each chunk.
- Chunk metadata.
- Text preview.

### Chat

```bash
python scripts/chat.py
```

Debug mode:

```bash
python scripts/chat.py --debug
```

Custom retrieval count:

```bash
python scripts/chat.py --top-k 6
```

## 7. Prompt and Answer Rules

The default prompt should:

- Answer in Chinese.
- Keep important English technical terms such as RAG, embedding, chunk, retriever, vector store, prompt, and context window.
- Answer only from retrieved context.
- Say clearly when the provided context is insufficient.
- Provide source citations.
- Avoid inventing sources.

The prompt should live in:

```text
prompts/rag_qa.md
```

This allows the learner to modify the prompt and observe changes in model behavior.

## 8. Debug, Logs, and Evaluation

### Debug Mode

Normal output should be concise:

```text
Answer
Source citations
```

Debug mode should add retrieval details:

```text
top_k
chunk_id
source
page
score
text preview
```

This helps diagnose whether bad answers come from retrieval problems or generation problems.

### Chat History

Save each question and answer to:

```text
data/examples/chat_history.jsonl
```

Each record should include:

- timestamp
- question
- answer
- sources
- retrieved_chunks
- top_k
- chat_model
- embedding_model

### Manual Evaluation

Create:

```text
data/examples/manual_eval_questions.md
```

It should include questions for:

- Direct answers from one document.
- Answers requiring multiple chunks.
- Questions not answered by the documents.
- Questions that may tempt the model to hallucinate.
- Source citation checks.

First version evaluation is manual. Semi-automated evaluation is a later stage.

## 9. Learning Documents

The project should include:

- `README.md`: project entry, setup summary, and first run.
- `docs/setup.md`: environment setup, virtual environment, API key, model configuration, and common issues.
- `docs/learning/stage-1-rag-basics.md`: explanation of loader, chunk, embedding, vector store, retriever, prompt, and LLM.
- `docs/learning/chunking-experiments.md`: future notes for comparing chunking strategies.
- `docs/roadmap.md`: API, Web, Agent, pgvector, and deployment roadmap.

Learning tasks should be included, such as:

- Import three RAG learning documents and inspect chunks.
- Change `chunk_size` and compare retrieval results.
- Ask a question that is not answered by the documents.
- Modify the prompt and observe answer style changes.
- Review a retrieval failure from chat history.

## 10. Cost Control

The first version should default to a low-cost model setup:

- Use Qwen through Alibaba Cloud Model Studio.
- Start with a small document set.
- Keep `top_k` modest.
- Record model names and retrieval parameters in chat logs.
- Explain the difference between embedding cost and chat generation cost.

## 11. First-Version Completion Criteria

The first version is complete when:

- Markdown, TXT, and PDF files can be imported.
- Chunks are saved or inspectable.
- Chroma stores and retrieves document chunks.
- The command-line chat can answer questions from the knowledge base.
- Answers include source citations.
- Debug mode shows retrieved chunks and metadata.
- Chat history is saved to JSONL.
- README and learning documents explain setup, usage, and core RAG concepts.
- A small manual evaluation question list exists.

## 12. Explicit Non-Goals for Version 1

Version 1 will not include:

- Web UI.
- User login.
- Multi-user knowledge bases.
- Online deployment.
- Chat history memory in the answer chain.
- Full automatic evaluation.
- Full multi-provider management.
- Production database setup.

These are intentionally deferred to later stages so the first version can focus on the RAG learning loop.
