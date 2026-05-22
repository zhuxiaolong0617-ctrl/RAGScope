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
