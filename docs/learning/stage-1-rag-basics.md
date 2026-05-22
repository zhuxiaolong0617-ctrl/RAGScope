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

Use this command to inspect chunking before building embeddings:

```bash
python scripts/inspect_chunks.py --path data/raw --chunk-size 800 --chunk-overlap 100
```

If you do not inspect chunks, you are debugging RAG blindfolded. The model will look guilty, but the real bug may be your chunking.
