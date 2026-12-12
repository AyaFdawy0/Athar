# Technical Documentation

## 1. Application overview

**DocuMind** is a document-based AI assistant. It allows a user to upload a small collection of PDF, DOCX, TXT, and Markdown documents, ask natural-language questions, and receive answers based on relevant passages retrieved from those documents.

The application extends a basic Chat Completion workflow by adding a retrieval stage before the LLM generates its response.

## 2. Intended purpose

The application reduces the need to manually search long documents. It retrieves passages that are semantically related to the user's question and supplies them as context to the language model. The assistant is instructed to answer from the supplied context and to identify the source document.

## 3. Selected models

- **Chat model:** configured through `OPENAI_MODEL` in `.env` (starter default: `gpt-6-luna`). The account must have access to the selected model and it must support the Chat Completions endpoint.
- **Embedding model:** configured through `EMBEDDING_MODEL` (default: `text-embedding-3-small`).

The chat model and embedding model have different responsibilities. The embedding model creates vector representations for semantic retrieval. The chat model reads the retrieved context and generates the natural-language answer.

## 4. Architecture

The application has four main layers:

1. **Frontend:** HTML, CSS, and JavaScript provide document upload, chat, retrieval-source display, and usage metrics.
2. **Flask backend:** receives uploads and questions, coordinates indexing and retrieval, calls OpenAI APIs, and returns JSON/streamed indexing events.
3. **RAG module (`rag.py`):** extracts document text, creates chunks, requests embeddings, stores vectors, and ranks chunks by cosine similarity.
4. **OpenAI services:** the Embeddings API creates vectors; the Chat Completions API generates the final answer.

### Indexing flow

1. User uploads a supported document.
2. Flask validates the extension and saves the file under `documents/`.
3. `pypdf` extracts PDF page text; `python-docx` extracts Word paragraphs and table cells; TXT and MD files are read as UTF-8.
4. The extracted text is split into overlapping word-based chunks.
5. Each chunk is converted into an embedding vector.
6. The chunk, source filename, optional PDF page number, and vector are stored in the in-memory vector index.

### Question-answering flow

1. The user submits a question with Document mode enabled.
2. The question is converted into an embedding.
3. Cosine similarity ranks the stored document vectors against the question vector.
4. The top-ranked passages are selected.
5. The passages and question are sent to the Chat Completions API.
6. The system prompt instructs the model to answer only from the retrieved context and cite source filenames/page numbers.
7. The frontend displays the answer and the retrieved passages.

When Document mode is disabled, the app uses the original general Chat Completion flow without document retrieval.

## 5. Technologies

| Technology | Role |
|---|---|
| Python | Main application language |
| Flask | Backend web framework and HTTP routes |
| OpenAI API | Chat completions and embeddings |
| `text-embedding-3-small` | Default text embedding model |
| pypdf | PDF text extraction |
| python-docx | DOCX paragraph and table extraction |
| HTML | Page structure |
| CSS | Responsive dashboard styling |
| JavaScript | Upload, chat, streaming progress, and UI updates |
| python-dotenv | Load local environment configuration |

## 6. Main implementation files

- `app.py`: Flask routes, API orchestration, environment configuration, token and cost calculations.
- `rag.py`: document loading, chunking, embedding, vector storage, and semantic search.
- `templates/index.html`: dashboard structure.
- `static/style.css`: visual design and responsive layout.
- `static/script.js`: frontend interactions and live pipeline status.
- `documents/`: example and uploaded knowledge sources.

## 7. Configuration and security

The API key is read from `OPENAI_API_KEY` in a local `.env` file. The real `.env` is excluded through `.gitignore`. The submission contains `.env.example` only. Upload extensions and request size are restricted. The application should run locally for the lab demonstration.

## 8. Current limitations

- The vector index is held in memory and is rebuilt from the saved source documents whenever the server restarts.
- There is no persistent vector database.
- Text chunking uses word counts rather than tokenizer-based token counts.
- Scanned PDFs and image-only pages require OCR.
- Retrieval uses cosine similarity over the stored embeddings and returns a fixed top-k number of passages.
- Similarity does not guarantee factual relevance; answers should be checked against the source passages.
- The app is a single-user lab prototype and does not implement authentication or per-user document isolation.
- Cost figures are estimates and depend on the prices configured by the developer.
