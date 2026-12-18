# Technical Documentation — Smart University Assistant

## 1. The idea
Students keep asking the administration the same questions about exams, registration, regulations and grades. This app is an AI assistant that answers those questions from the university's own documents, and gives staff quick analysis of a (fictional) student-marks CSV. It also shows what every AI call costs.

## 2. Requirements coverage

| Assignment requirement | Where it is implemented |
|---|---|
| 1. Student questions answered by an AI model | `/chat` in `app.py` — OpenAI Chat Completions; chat thread in the UI with follow-up questions |
| 2. Document search over university documents | `rag.py` (extract → chunk → embed → cosine search); sample documents in `documents/`; exposed to the model as the `search_university_documents` tool |
| 3. Read a CSV of marks, calculate averages, assign grades | `student_services.py` (`csv` module, loops, conditions); Student analytics section; `data/student_marks.csv` |
| 4. Track input/output tokens and estimate cost | `usage_tracker.py`; per-answer figures, session totals, `/usage` endpoint, `data/usage_log.csv` |
| 5. A tool the assistant can use | Real function calling: `get_student_result`, `check_pass_status`, `get_class_summary`, `search_university_documents` (`assistant_tools.py`) |
| Python basics | variables, conditions (`grade_for_average`), loops (`calculate_average`, `summarize`), functions, lists, dictionaries, file handling (CSV read/write, document reading) |
| Chat Completion API + token/cost tracking | `app.py` `call_model`, `usage_tracker.py` |
| RAG or tool calling | Both |
| Fictional data, no keys on GitHub | Fictional university "Suez Canal University"; `.env` git-ignored; `.env.example` provided |

## 3. Architecture

```
<<<<<<< HEAD
Browser (templates/*.html — one page per tool, static/app.js, static/style.css)
=======
Browser (templates/index.html, static/app.js, static/style.css)
>>>>>>> 5605b69 (create a smart university assistant)
   │  fetch JSON / NDJSON stream
   ▼
Flask app (app.py)
   ├── /chat ───────► tool-calling loop ──► OpenAI Chat Completions
   │                       │  tool calls
   │                       ▼
   │                assistant_tools.py ──► rag.py (vector search)  ──► OpenAI Embeddings
   │                                   └─► student_services.py (CSV)
   ├── /documents ──► rag.py (upload, index, delete; streamed progress)
   ├── /students, /students/upload, /students/tool ──► student_services.py
   └── /usage, /usage/reset ──► usage_tracker.py ──► data/usage_log.csv
```

### How a question is answered (University assistant mode)
1. The browser sends the question plus the last few turns of conversation.
2. `app.py` sends a system prompt, the history and the question to the chat model, with the four tool schemas.
3. If the model asks for a tool, `assistant_tools.run_tool` runs the Python function and sends the JSON result back to the model as a `tool` message. This repeats up to `MAX_TOOL_ROUNDS` times; the last round is sent without tools so the model has to answer.
4. Tokens from **every** round, plus embedding tokens used by document searches, are added up and priced.
5. The browser shows the answer, each tool call with its arguments and a one-line result, the source passages with similarity scores, and the token cost.

General chat mode sends the question with no tools and no documents.

### Document pipeline (`rag.py`)
Extract text (PDF per page, DOCX paragraphs and tables, TXT, MD) → 180-word chunks with a 40-word overlap → `text-embedding-3-small` vectors → kept in memory → cosine similarity, top 4. Upload progress is streamed to the sidebar as NDJSON.

## 4. Student data rules
`average = (assignment + midterm + final) / 3`. Grades: A ≥ 90, B ≥ 80, C ≥ 70, D ≥ 60, F < 60. Pass mark 60. Uploaded CSVs are fully validated (required columns, numeric marks from 0 to 100, no empty or duplicate IDs) before the current file is replaced.

## 5. Cost formula
`cost = tokens / 1,000,000 × price per million`, calculated separately for input, output and embedding tokens using the prices in `.env`. Token counts come from the `usage` field of each API response.

## 6. Files
| File | Purpose |
|---|---|
| `app.py` | Flask routes, tool-calling loop, configuration |
| `assistant_tools.py` | Tool JSON schemas and dispatcher |
| `rag.py` | Document extraction, chunking, embeddings, vector search |
| `student_services.py` | CSV reading, validation, averages, grades, statistics, student tools |
| `usage_tracker.py` | Token and cost totals, CSV usage log |
| `documents/` | Fictional university guide, exam regulations, academic policy, calendar |
| `data/student_marks.csv` | 10 fictional students |
| `tests/test_app.py` | 31 automated tests (fake OpenAI client) |
| `templates/`, `static/` | Front end |

## 7. Tools used to build it
Python 3, Flask, the OpenAI Python SDK (Chat Completions with function calling, Embeddings), pypdf, python-docx, pytest, and an AI coding agent (Claude Code) to help write, review and test the code.

## 8. Security and limitations
See [TESTING.md → Limitations](TESTING.md#limitations). In short: fictional data only, no authentication, in-memory index, estimated costs.
