"""Small document-grounded RAG pipeline using OpenAI embeddings.

Pipeline: load -> chunk -> embed -> store -> retrieve.
The vector index is kept in memory and rebuilt from documents/ at startup.
"""

import math
import os
import threading
from pathlib import Path

from pypdf import PdfReader
from docx import Document as WordDocument

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "documents"

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx"}
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_PRICE_PER_1M = float(os.getenv("EMBEDDING_PRICE_PER_1M", "0.02"))

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "180"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "40"))
TOP_K = int(os.getenv("TOP_K", "4"))
EMBEDDING_BATCH_SIZE = 64


def allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def read_file(path):
    """Return a list of text sections, preserving PDF page numbers."""
    path = Path(path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        reader = PdfReader(str(path))
        sections = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                sections.append({"text": text, "page": page_number})
        return sections

    if extension == ".docx":
        document = WordDocument(str(path))
        parts = [paragraph.text.strip() for paragraph in document.paragraphs
                 if paragraph.text.strip()]
        # Include table content because many Word reports store key information in tables.
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        text = "\n".join(parts).strip()
        return [{"text": text, "page": None}] if text else []

    text = path.read_text(encoding="utf-8", errors="ignore").strip()
    return [{"text": text, "page": None}] if text else []


def chunk_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Split text into overlapping word windows."""
    words = text.split()
    if not words:
        return []

    size = max(1, size)
    overlap = min(max(0, overlap), size - 1)
    step = max(1, size - overlap)
    return [
        " ".join(words[start:start + size])
        for start in range(0, len(words), step)
        if words[start:start + size]
    ]


def cosine_similarity(vector_a, vector_b):
    dot = sum(a * b for a, b in zip(vector_a, vector_b))
    norm_a = math.sqrt(sum(value * value for value in vector_a))
    norm_b = math.sqrt(sum(value * value for value in vector_b))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorStore:
    """Thread-safe in-memory store for chunk text and embedding vectors."""

    def __init__(self, client):
        self.client = client
        self.chunks = []
        self.lock = threading.RLock()

    def embed(self, texts):
        """Embed a list of strings in batches; return vectors and token usage."""
        vectors = []
        total_tokens = 0

        for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
            batch = texts[start:start + EMBEDDING_BATCH_SIZE]
            response = self.client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=batch,
            )
            vectors.extend(item.embedding for item in response.data)
            if response.usage:
                total_tokens += response.usage.total_tokens

        return vectors, total_tokens

    def index_file_steps(self, path):
        """Index one document and yield status events for the UI."""
        path = Path(path)
        source = path.name

        yield {
            "step": "load", "status": "active",
            "detail": f"Reading {source}",
        }
        sections = read_file(path)
        total_words = sum(len(section["text"].split()) for section in sections)
        if not sections or total_words == 0:
            raise ValueError(
                f"No readable text was found in {source}. "
                "Scanned or image-only PDFs need OCR first."
            )
        yield {
            "step": "load", "status": "done",
            "detail": f"{total_words:,} words extracted",
        }

        yield {
            "step": "chunk", "status": "active",
            "detail": f"{CHUNK_SIZE}-word chunks with {CHUNK_OVERLAP}-word overlap",
        }
        pieces = []
        for section in sections:
            for piece in chunk_text(section["text"]):
                pieces.append({
                    "source": source,
                    "page": section["page"],
                    "text": piece,
                })
        if not pieces:
            raise ValueError(f"No text chunks could be created from {source}.")
        preview = pieces[0]["text"][:110]
        yield {
            "step": "chunk", "status": "done",
            "detail": f"{len(pieces)} chunk(s) created",
            "preview": preview + ("..." if len(pieces[0]["text"]) > 110 else ""),
        }

        yield {
            "step": "embed", "status": "active",
            "detail": f"Creating vectors with {EMBEDDING_MODEL}",
        }
        vectors, tokens = self.embed([piece["text"] for piece in pieces])
        if len(vectors) != len(pieces):
            raise RuntimeError("Embedding response did not match the chunk count.")
        dimensions = len(vectors[0]) if vectors else 0
        yield {
            "step": "embed", "status": "done",
            "detail": f"{len(vectors)} vector(s), {dimensions} dimensions, {tokens:,} tokens",
        }

        yield {
            "step": "store", "status": "active",
            "detail": "Updating the in-memory vector index",
        }
        with self.lock:
            retained = [item for item in self.chunks if item["source"] != source]
            for piece, vector in zip(pieces, vectors):
                retained.append({**piece, "embedding": vector})
            self.chunks = retained
            total_chunks = len(self.chunks)
            total_documents = len({item["source"] for item in self.chunks})

        yield {
            "step": "store", "status": "done",
            "detail": f"Index contains {total_chunks} chunk(s) from {total_documents} document(s)",
        }
        yield {
            "step": "result",
            "source": source,
            "chunks": len(pieces),
            "tokens": tokens,
        }

    def add_file(self, path):
        result = None
        for event in self.index_file_steps(path):
            if event["step"] == "result":
                result = event
        return result

    def load_folder(self, folder=DOCS_DIR):
        Path(folder).mkdir(parents=True, exist_ok=True)
        results = []
        for path in sorted(Path(folder).iterdir()):
            if path.is_file() and allowed_file(path.name):
                try:
                    results.append(self.add_file(path))
                except Exception:
                    # A bad document should not prevent the rest of the library loading.
                    continue
        return results

    def remove(self, source):
        with self.lock:
            previous_count = len(self.chunks)
            self.chunks = [
                item for item in self.chunks if item["source"] != source
            ]
            return len(self.chunks) != previous_count

    def list_documents(self):
        with self.lock:
            counts = {}
            for item in self.chunks:
                counts[item["source"]] = counts.get(item["source"], 0) + 1
        return [
            {"source": name, "chunks": count}
            for name, count in sorted(counts.items())
        ]

    def search(self, query, top_k=TOP_K):
        """Return the most semantically similar chunks and query token usage."""
        with self.lock:
            indexed_chunks = list(self.chunks)

        if not indexed_chunks:
            return [], 0

        query_vectors, tokens = self.embed([query])
        query_vector = query_vectors[0]

        scored = [
            (cosine_similarity(query_vector, item["embedding"]), item)
            for item in indexed_chunks
        ]
        scored.sort(key=lambda pair: pair[0], reverse=True)

        results = []
        for score, item in scored[:max(1, top_k)]:
            results.append({
                "source": item["source"],
                "page": item.get("page"),
                "score": round(float(score), 4),
                "text": item["text"],
            })
        return results, tokens
