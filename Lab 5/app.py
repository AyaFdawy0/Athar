import json
import logging
import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request
from openai import OpenAI
from werkzeug.utils import secure_filename

from rag import (
    DOCS_DIR,
    EMBEDDING_MODEL,
    EMBEDDING_PRICE_PER_1M,
    VectorStore,
    allowed_file,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "15")) * 1024 * 1024

API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
INPUT_PRICE_PER_1M = float(os.getenv("INPUT_PRICE_PER_1M", "0.10"))
OUTPUT_PRICE_PER_1M = float(os.getenv("OUTPUT_PRICE_PER_1M", "0.50"))

if not API_KEY:
    raise RuntimeError(
        "OPENAI_API_KEY is missing. Create a .env file from .env.example "
        "and add your API key."
    )

client = OpenAI(api_key=API_KEY)
store = VectorStore(client)
_index_lock = threading.Lock()
_indexed = False

RAG_SYSTEM_PROMPT = """You are a careful document-grounded assistant.
Answer the user's question using ONLY the supplied document context.
Do not use outside knowledge to fill gaps.
If the context does not contain enough information, clearly say that the
uploaded documents do not provide the answer.
When you use information, cite its source exactly as shown in the context,
for example [company_handbook.md, page 2].
Do not invent quotations, page numbers, document names, or facts.
Explain the answer clearly and organize it when useful."""

CHAT_SYSTEM_PROMPT = (
    "You are a helpful AI assistant. Give accurate, clear, and concise answers."
)


def ensure_indexed():
    """Load documents already present in documents/ once per server process."""
    global _indexed
    if _indexed:
        return
    with _index_lock:
        if not _indexed:
            store.load_folder()
            _indexed = True


def token_cost(tokens, price_per_million):
    return (tokens / 1_000_000) * price_per_million


@app.errorhandler(413)
def file_too_large(_error):
    limit = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
    return jsonify({"error": f"Upload is too large. Maximum file size is {limit} MB."}), 413


@app.route("/")
def home():
    return render_template("index.html", model=MODEL)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": MODEL})


@app.route("/documents", methods=["GET"])
def list_documents():
    try:
        ensure_indexed()
        documents = store.list_documents()
        return jsonify({
            "documents": documents,
            "document_count": len(documents),
            "chunk_count": sum(item["chunks"] for item in documents),
            "embedding_model": EMBEDDING_MODEL,
        })
    except Exception:
        app.logger.exception("Could not load the knowledge base")
        return jsonify({"error": "Could not load the document library."}), 500


@app.route("/documents", methods=["POST"])
def upload_documents():
    files = request.files.getlist("files")
    selected = [file for file in files if file and file.filename]

    if not selected:
        return jsonify({"error": "Choose at least one document."}), 400

    ensure_indexed()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    saved = []
    skipped = []
    for uploaded in selected:
        filename = secure_filename(uploaded.filename or "")
        if not filename or not allowed_file(filename):
            skipped.append(uploaded.filename or "Unknown file")
            continue

        destination = DOCS_DIR / filename
        uploaded.save(destination)
        saved.append((filename, destination, destination.stat().st_size))

    def event_stream():
        def emit(payload):
            return json.dumps(payload, ensure_ascii=False) + "\n"

        indexed_files = []
        total = len(saved)

        for number, (filename, path, size) in enumerate(saved, start=1):
            base_event = {"type": "step", "file": filename,
                          "index": number, "total": total}
            yield emit({
                **base_event, "step": "upload", "status": "done",
                "detail": f"Saved {size / 1024:.1f} KB"
            })

            current_step = "load"
            try:
                for event in store.index_file_steps(path):
                    current_step = event.get("step", current_step)
                    if event.get("step") == "result":
                        indexed_files.append({
                            "source": event["source"],
                            "chunks": event["chunks"],
                            "tokens": event["tokens"],
                        })
                    else:
                        yield emit({**base_event, **event})
            except Exception as error:
                app.logger.exception("Indexing failed for %s", filename)
                store.remove(filename)
                if path.exists():
                    path.unlink()
                skipped.append(f"{filename}: {str(error)}")
                yield emit({
                    **base_event, "step": current_step, "status": "error",
                    "detail": str(error)[:240]
                })

        embedding_tokens = sum(item["tokens"] for item in indexed_files)
        documents = store.list_documents()
        yield emit({
            "type": "complete",
            "indexed": indexed_files,
            "skipped": skipped,
            "embedding_tokens": embedding_tokens,
            "embedding_cost": token_cost(
                embedding_tokens, EMBEDDING_PRICE_PER_1M
            ),
            "documents": documents,
            "document_count": len(documents),
            "chunk_count": sum(item["chunks"] for item in documents),
        })

    return Response(
        event_stream(),
        mimetype="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/documents/<name>", methods=["DELETE"])
def delete_document(name):
    filename = secure_filename(name)
    if not filename or filename != name:
        return jsonify({"error": "Invalid document name."}), 400

    removed_from_index = store.remove(filename)
    path = DOCS_DIR / filename
    removed_from_disk = path.is_file()
    if removed_from_disk:
        path.unlink()

    if not removed_from_index and not removed_from_disk:
        return jsonify({"error": "Document not found."}), 404

    documents = store.list_documents()
    return jsonify({
        "documents": documents,
        "document_count": len(documents),
        "chunk_count": sum(item["chunks"] for item in documents),
    })


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    use_rag = bool(data.get("use_rag", True))

    if not prompt:
        return jsonify({"error": "Enter a question first."}), 400
    if len(prompt) > 6000:
        return jsonify({"error": "Your question is too long. Keep it under 6,000 characters."}), 400

    embedding_tokens = 0
    sources = []
    tool_log = []

    try:
        messages = []
        if use_rag:
            ensure_indexed()
            if not store.list_documents():
                return jsonify({
                    "error": "Your knowledge base is empty. Upload a PDF, TXT, or MD document before using RAG."
                }), 400

            sources, embedding_tokens = store.search(prompt)
            tool_log.append({
                "tool": "search_documents",
                "arguments": {"query": prompt},
                "result_count": len(sources),
            })

            context_parts = []
            for index, source in enumerate(sources, start=1):
                location = (
                    f", page {source['page']}" if source.get("page") else ""
                )
                context_parts.append(
                    f"[Source {index}: {source['source']}{location}]\n"
                    f"{source['text']}"
                )
            context = "\n\n---\n\n".join(context_parts)

            user_content = (
                f"DOCUMENT CONTEXT:\n{context}\n\n"
                f"USER QUESTION:\n{prompt}\n\n"
                "Answer using the document context and cite the source."
            )
            messages = [
                {"role": "system", "content": RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ]
        else:
            messages = [
                {"role": "system", "content": CHAT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ]

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
        )

        answer = response.choices[0].message.content or (
            "The model returned an empty response."
        )
        input_tokens = response.usage.prompt_tokens if response.usage else 0
        output_tokens = response.usage.completion_tokens if response.usage else 0
        total_tokens = input_tokens + output_tokens

        input_cost = token_cost(input_tokens, INPUT_PRICE_PER_1M)
        output_cost = token_cost(output_tokens, OUTPUT_PRICE_PER_1M)
        embedding_cost = token_cost(embedding_tokens, EMBEDDING_PRICE_PER_1M)

        return jsonify({
            "answer": answer,
            "model": MODEL,
            "mode": "rag" if use_rag else "chat",
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "embedding_tokens": embedding_tokens,
            "input_cost": input_cost,
            "output_cost": output_cost,
            "embedding_cost": embedding_cost,
            "total_cost": input_cost + output_cost + embedding_cost,
            "tool_calls": tool_log,
            "sources": sources,
        })

    except Exception:
        app.logger.exception("Chat request failed")
        return jsonify({
            "error": "The AI request failed. Check your API key, model ID, connection, and API access, then try again."
        }), 500


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(
        host="127.0.0.1",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
