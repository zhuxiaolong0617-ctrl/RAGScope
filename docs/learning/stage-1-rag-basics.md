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

RAG needs this normalization because chunking, embedding, retrieval, and citation should not care whether the original source was Markdown, TXT, or PDF. They should receive a list of `Document` objects and continue the pipeline.

Metadata matters because the final answer needs citations. If a chunk does not remember its `source` and `page`, the model may answer correctly but the system cannot show where the evidence came from.

Current loading rules:

- Markdown files become one `Document`.
- TXT files become one `Document`.
- PDF files become one `Document` per page.
- Unsupported file types are rejected explicitly.

The next block will split each `Document.text` into smaller chunks while carrying the metadata forward.
