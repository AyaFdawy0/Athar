import json
import logging
import os
import threading
from pathlib import Path

from dotenv import load_dotenv

# Load .env BEFORE importing modules that read configuration at import time.
load_dotenv()

from flask import Flask, Response, jsonify, render_template, request  # noqa: E402
from openai import BadRequestError, OpenAI  # noqa: E402
from werkzeug.utils import secure_filename  # noqa: E402

from assistant_tools import TOOL_SCHEMAS, run_tool, summarize_tool_result  # noqa: E402
from rag import DOCS_DIR, EMBEDDING_MODEL, VectorStore, allowed_file  # noqa: E402
from student_services import (  # noqa: E402
    STUDENT_CSV, analyze_students, check_pass_status, get_student_result, load_students,
)
from usage_tracker import UsageTracker, estimate  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "15")) * 1024 * 1024

API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
MAX_TOOL_ROUNDS = int(os.getenv("MAX_TOOL_ROUNDS", "4"))
MAX_HISTORY_MESSAGES = 8
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none").strip()

if not API_KEY:
    raise RuntimeError(
        "OPENAI_API_KEY is missing. Create a .env file from .env.example "
        "and add your API key."
    )

client = OpenAI(api_key=API_KEY)
store = VectorStore(client)
usage = UsageTracker()
_index_lock = threading.Lock()
_indexed = False

ASSISTANT_SYSTEM_PROMPT = """You are the Smart University Assistant for a fictional university.
You help students and administrators.

Tools available to you:
- search_university_documents: university rules, exams, registration, calendar, grading, policies.
- get_student_result / check_pass_status: one fictional student's marks and result by ID.
- get_class_summary: class or course statistics from the student marks CSV.

Rules:
1. For any question about university information, ALWAYS call search_university_documents first
   and answer ONLY from the returned passages. Cite sources like [exam_regulations.txt].
   If the passages do not contain the answer, say the university documents do not cover it.
2. For questions about student marks, grades, averages or pass/fail, call the student tools.
   Never guess or invent marks.
3. Do not invent document names, page numbers, dates or numbers.
4. Be concise and well organised. Use short bullet lists when helpful."""

CHAT_SYSTEM_PROMPT = (
    "You are a helpful AI assistant. Give accurate, clear, and concise answers. "
    "You have no access to university documents or student records in this mode."
)


def ensure_indexed():
    """Index documents already present in documents/ once per server process."""
    global _indexed
    if _indexed:
        return
    with _index_lock:
        if not _indexed:
            results = [r for r in store.load_folder() if r]
            tokens = sum(r["tokens"] for r in results)
            if tokens:
                usage.record("indexing", EMBEDDING_MODEL, embedding_tokens=tokens,
                             description=f"Startup indexing of {len(results)} document(s)")
            _indexed = True


def library_payload():
    documents = store.list_documents()
    return {
        "documents": documents,
        "document_count": len(documents),
        "chunk_count": sum(item["chunks"] for item in documents),
        "embedding_model": EMBEDDING_MODEL,
    }


def clean_history(raw_history):
    """Keep only the last few well-formed user/assistant turns from the client."""
    history = []
    if not isinstance(raw_history, list):
        return history
    for item in raw_history[-MAX_HISTORY_MESSAGES:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = str(item.get("content", "")).strip()
        if role in ("user", "assistant") and content:
            history.append({"role": role, "content": content[:4000]})
    return history


@app.errorhandler(413)
def file_too_large(_error):
    limit = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
    return jsonify({"error": f"Upload is too large. Maximum file size is {limit} MB."}), 413


<<<<<<< HEAD
# One page per tool. Each entry: (endpoint, url, template, nav label, icon, short description).
# Page URLs are separate from the JSON API routes (/documents, /students, /usage, /chat).
PAGES = [
    ("home", "/", "dashboard.html", "Dashboard", "◫", "Overview of every tool at a glance."),
    ("assistant_page", "/assistant", "assistant.html", "Ask the assistant", "✦",
     "Ask questions answered from university documents and student tools."),
    ("library_page", "/library", "library.html", "University documents", "▤",
     "Upload, index and remove the guides the assistant searches."),
    ("analytics_page", "/analytics", "analytics.html", "Student analytics", "▦",
     "Class results, grade distribution and the full marks table."),
    ("lookup_page", "/lookup", "lookup.html", "Student lookup", "⌕",
     "Run get_student_result or check_pass_status directly, with no token cost."),
    ("costs_page", "/costs", "costs.html", "Usage & cost", "$",
     "Tokens and estimated cost of every API request."),
]
NAV = [{"endpoint": e, "url": u, "label": label, "icon": icon, "description": d}
       for e, u, _t, label, icon, d in PAGES]


def _make_page(template, endpoint):
    def view():
        return render_template(template, model=MODEL, nav=NAV, active=endpoint)
    view.__name__ = endpoint
    return view


for _endpoint, _url, _template, *_rest in PAGES:
    app.add_url_rule(_url, _endpoint, _make_page(_template, _endpoint), methods=["GET"])
=======
@app.route("/")
def home():
    return render_template("index.html", model=MODEL)
>>>>>>> 5605b69 (create a smart university assistant)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": MODEL})


@app.route("/documents", methods=["GET"])
def list_documents():
    try:
        ensure_indexed()
        return jsonify(library_payload())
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

    saved, skipped = [], []
    for uploaded in selected:
        filename = secure_filename(uploaded.filename or "")
        if not filename or not allowed_file(filename):
            skipped.append(f"{uploaded.filename or 'Unknown file'}: unsupported file type")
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
            base_event = {"type": "step", "file": filename, "index": number, "total": total}
            yield emit({**base_event, "step": "upload", "status": "done",
                        "detail": f"Saved {size / 1024:.1f} KB"})
            current_step = "load"
            try:
                for event in store.index_file_steps(path):
                    current_step = event.get("step", current_step)
                    if event.get("step") == "result":
                        indexed_files.append({"source": event["source"],
                                              "chunks": event["chunks"],
                                              "tokens": event["tokens"]})
                    else:
                        yield emit({**base_event, **event})
            except Exception as error:
                app.logger.exception("Indexing failed for %s", filename)
                store.remove(filename)
                if path.exists():
                    path.unlink()
                skipped.append(f"{filename}: {error}")
                yield emit({**base_event, "step": current_step, "status": "error",
                            "detail": str(error)[:240]})

        embedding_tokens = sum(item["tokens"] for item in indexed_files)
        cost = estimate(embedding_tokens=embedding_tokens)
        if embedding_tokens:
            usage.record("indexing", EMBEDDING_MODEL, embedding_tokens=embedding_tokens,
                         description="Indexed " + ", ".join(i["source"] for i in indexed_files))
        yield emit({"type": "complete", "indexed": indexed_files, "skipped": skipped,
                    "embedding_tokens": embedding_tokens,
                    "embedding_cost": cost["embedding_cost"], **library_payload()})

    return Response(event_stream(), mimetype="application/x-ndjson",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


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
    return jsonify(library_payload())


@app.route("/students/upload", methods=["POST"])
def upload_student_csv():
    """Validate and replace the fictional student-marks CSV file."""
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "Choose a CSV file first."}), 400
    filename = secure_filename(uploaded.filename)
    if Path(filename).suffix.lower() != ".csv":
        return jsonify({"error": "Student data must be uploaded as a .csv file."}), 400

    data_dir = STUDENT_CSV.parent
    data_dir.mkdir(parents=True, exist_ok=True)
    temporary_path = data_dir / "student_marks_upload.tmp"
    try:
        uploaded.save(temporary_path)
        # Validate the whole file before replacing the current dataset.
        students = load_students(temporary_path)
        if not students:
            raise ValueError("The CSV file contains no student records.")
        temporary_path.replace(STUDENT_CSV)
        result = analyze_students()
        result["message"] = f"Imported {len(students)} student record(s)."
        return jsonify(result)
    except (OSError, ValueError, TypeError, UnicodeDecodeError) as error:
        if temporary_path.exists():
            temporary_path.unlink()
        return jsonify({"error": str(error)}), 400
    except Exception:
        app.logger.exception("Student CSV upload failed")
        if temporary_path.exists():
            temporary_path.unlink()
        return jsonify({"error": "Could not process this CSV file."}), 500


@app.route("/students", methods=["GET"])
def students_dashboard():
    try:
        return jsonify(analyze_students())
    except (OSError, ValueError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/students/tool", methods=["POST"])
def student_result_tool():
    """Run a student tool directly (without the AI model)."""
    data = request.get_json(silent=True) or {}
    student_id = str(data.get("student_id", "")).strip()
    tool = data.get("tool", "get_student_result")
    if not student_id:
        return jsonify({"error": "Enter a student ID."}), 400
    functions = {"get_student_result": get_student_result, "check_pass_status": check_pass_status}
    if tool not in functions:
        return jsonify({"error": "Unknown tool."}), 400
    try:
        result = functions[tool](student_id)
    except (OSError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    if result is None:
        return jsonify({"error": f"Student ID '{student_id}' was not found in the fictional dataset."}), 404
    return jsonify({"tool": tool, "result": result})


@app.route("/usage", methods=["GET"])
def usage_summary():
    return jsonify(usage.snapshot())


@app.route("/usage/reset", methods=["POST"])
def usage_reset():
    usage.reset()
    return jsonify(usage.snapshot())


def call_model(messages, use_tools):
    kwargs = {"model": MODEL, "messages": messages}
    if use_tools:
        kwargs["tools"] = TOOL_SCHEMAS
        kwargs["tool_choice"] = "auto"
        # Some reasoning models only allow function tools on Chat Completions
        # when reasoning is disabled. Leave REASONING_EFFORT empty for models
        # that do not accept the parameter.
        if REASONING_EFFORT:
            kwargs["reasoning_effort"] = REASONING_EFFORT
    try:
        return client.chat.completions.create(**kwargs)
    except BadRequestError as error:
        if "reasoning_effort" in kwargs and "reasoning_effort" in str(error):
            kwargs.pop("reasoning_effort")
            return client.chat.completions.create(**kwargs)
        raise


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()
    use_tools = bool(data.get("use_tools", data.get("use_rag", True)))
    history = clean_history(data.get("history"))

    if not prompt:
        return jsonify({"error": "Enter a question first."}), 400
    if len(prompt) > 6000:
        return jsonify({"error": "Your question is too long. Keep it under 6,000 characters."}), 400

    input_tokens = output_tokens = embedding_tokens = 0
    sources, tool_log = [], []
    system = ASSISTANT_SYSTEM_PROMPT if use_tools else CHAT_SYSTEM_PROMPT
    messages = [{"role": "system", "content": system}, *history,
                {"role": "user", "content": prompt}]

    try:
        if use_tools:
            ensure_indexed()

        answer = None
        for _round in range(MAX_TOOL_ROUNDS + 1):
            # On the final round, stop offering tools so the model must answer.
            allow_tools = use_tools and _round < MAX_TOOL_ROUNDS
            response = call_model(messages, allow_tools)
            if response.usage:
                input_tokens += response.usage.prompt_tokens or 0
                output_tokens += response.usage.completion_tokens or 0

            message = response.choices[0].message
            tool_calls = getattr(message, "tool_calls", None) or []
            if not tool_calls:
                answer = message.content
                break

            messages.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [{
                    "id": call.id, "type": "function",
                    "function": {"name": call.function.name,
                                 "arguments": call.function.arguments},
                } for call in tool_calls],
            })
            for call in tool_calls:
                result, found, tokens = run_tool(call.function.name,
                                                 call.function.arguments, store)
                embedding_tokens += tokens
                sources.extend(found)
                try:
                    arguments = json.loads(call.function.arguments or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                tool_log.append({
                    "tool": call.function.name,
                    "arguments": arguments,
                    "ok": "error" not in result,
                    "summary": summarize_tool_result(call.function.name, result),
                    "result_count": len(found),
                })
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": json.dumps(result, ensure_ascii=False)})

        answer = answer or "The model returned an empty response."
        entry = usage.record("chat", MODEL, input_tokens, output_tokens,
                             embedding_tokens, description=prompt)

        # De-duplicate sources that were retrieved more than once.
        unique, seen = [], set()
        for source in sorted(sources, key=lambda s: s["score"], reverse=True):
            key = (source["source"], source.get("page"), source["text"][:80])
            if key not in seen:
                seen.add(key)
                unique.append(source)

        return jsonify({
            "answer": answer,
            "model": MODEL,
            "mode": "assistant" if use_tools else "chat",
            **{k: entry[k] for k in ("input_tokens", "output_tokens", "embedding_tokens",
                                     "total_tokens", "input_cost", "output_cost",
                                     "embedding_cost", "total_cost")},
            "tool_calls": tool_log,
            "sources": unique,
            "session": usage.snapshot()["totals"],
        })
    except Exception:
        app.logger.exception("Chat request failed")
        return jsonify({
            "error": "The AI request failed. Check your API key, model ID, connection, "
                     "and API access, then try again."
        }), 500


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")),
            debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
