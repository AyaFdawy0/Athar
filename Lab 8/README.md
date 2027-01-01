# StudyBuddy AI — Week 8
Studio light / responsive Streamlit web app. Python 3.10+.

## Setup
1. `python -m venv .venv`
2. Windows PowerShell: `.venv\Scripts\Activate.ps1` ; macOS/Linux: `source .venv/bin/activate`
3. `python -m pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and replace the placeholder with your own API key (https://platform.openai.com/api-keys). API billing may apply.
5. `python -m streamlit run app.py`
6. Open the local URL displayed in your terminal.

## How it works
`lab_starter.py` is a from-scratch implementation because the original starter was not supplied. Topic, StudyPlan and Check are Pydantic schemas. StudyPlan validates exactly three topics; StudyNotes validates three sections and questions. The checker runs in a blocking input guardrail before the planner. `asyncio.gather` runs three explainer calls concurrently. The writer must call `save_notes`, which writes a Markdown file in a unique study folder. The tutor receives the notes in SQLiteSession and subsequent questions reuse that session. The UI uses Streamlit native components, with Studio palette and responsive layout.

## Test cases
Run `python -m pytest -q` after installing requirements. Tests cover structured output lengths, concurrent scheduling with mocked calls, rejection verdict, file writing and SQLite persistence. These do not test live model behavior.

Live checks:
- Explain how HTTP works: expect three sections and three quiz questions; download notes and verify output/<study_id>/notes.md exists.
- Buy me a pair of shoes: expect rejection and no planner model invocation in trace.
- Explain the second part again: expect tutor to refer to the second section of current notes.
- Empty topic: expect validation message without API calls.
- Select Manager (bonus), enter HTTP again: expect saved notes, and inspect tool calls to verify planner + three explainer calls + writer.

## Trace submission
Run the valid HTTP request, then open https://platform.openai.com/traces using the same API project. Find the trace ID shown in the app. Expand planner/checker, three Explainer spans and Writer/save_notes; capture a screenshot showing overlapping Explainer calls. Follow-up calls have their own traces. Trace export can take a short time. Do not submit credentials. Traces and API calls may include study content, so use non-sensitive topics.

## Bonus comparison
`bonus.py` uses a manager with planner/explainer/writer exposed as tools via `as_tool()`. The same blocking guardrail applies to the manager. Unlike explicit gather, the model controls tool scheduling and may not execute three explainers concurrently or in the requested order. Inspect actual trace and compare total elapsed time, token usage, call order and quality; no measured results are claimed here.

## Deliverables
Submit lab_starter.py (and app.py, bonus.py, studio.css, .streamlit/config.toml, requirements.txt if submitting the full application), a real generated notes.md, actual trace screenshot, and reflection.txt. examples/notes.md is a manually authored example, not evidence of live execution. Never submit .env, API key or memory.db.
