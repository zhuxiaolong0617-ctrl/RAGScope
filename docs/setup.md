# Setup

## Python Version

This machine currently has Python 3.14.3. The project will first try to use it. If LangChain, Chroma, PDF parsing, or related packages fail because of ecosystem compatibility, use Python 3.11 or 3.12 for this project.

This is common in AI projects because many packages depend on native wheels that may lag behind the newest Python release.

## Environment Variables

Create a local `.env` file:

```bash
copy .env.example .env
```

The real `.env` file is ignored by Git because it may contain secrets.

Key settings:

```env
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=your_api_key_here
CHAT_MODEL=qwen-flash
EMBEDDING_MODEL=text-embedding-v4
CHROMA_DIR=data/chroma
CHUNK_SIZE=800
CHUNK_OVERLAP=100
TOP_K=4
```

## What These Settings Mean

- `LLM_BASE_URL`: OpenAI-compatible API endpoint.
- `LLM_API_KEY`: your model provider API key.
- `CHAT_MODEL`: model used to generate answers.
- `EMBEDDING_MODEL`: model used to convert text into vectors.
- `CHROMA_DIR`: local directory for Chroma vector data.
- `CHUNK_SIZE`: target size for text chunks.
- `CHUNK_OVERLAP`: repeated text between neighboring chunks.
- `TOP_K`: number of chunks retrieved for each question.

Changing `CHAT_MODEL` usually does not require rebuilding the vector store.

Changing `EMBEDDING_MODEL` usually requires re-ingesting documents, because different embedding models can produce vectors with different dimensions and semantic spaces.
