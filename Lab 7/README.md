---
title: Academic Digital Twin
emoji: 🎓
colorFrom: indigo
colorTo: blue
sdk: gradio
app_file: app.py
pinned: false
---

# Academic digital twin ( Agent foundations)

A Gradio assistant that acts as the **AI twin of Dr. Aya Abdul Moaty**, a fictional lecturer of
**CS214, Data Structures**. It answers "When can I see you about my project?" with a tool
call, and can send **one** push notification to the lecturer's test device after the student
confirms. The tool loop is plain Python on the OpenAI Chat Completions API, with **no agent
framework**. All names and data are fictional.

## How it works

```text
app.py            entry point (Hugging Face runs this file)
twin/
├── ui.py         Gradio UI: per-session state, one-use checkbox, usage caps, tool-call trail
├── theme.py      navy sidebar, violet accent, Manrope/DM Sans
├── agent.py      the loop: requests → validate → run mapped tools → results by call ID
├── tools.py      OFFICE_HOURS dict, lookup_hours, send_alert, hand-written JSON schemas
├── notifier.py   Pushover push (disabled / live / simulated failure)
├── profile.py    system prompt (persona only, no office hours)
└── config.py     settings from .env or Space secrets
tests/            28 offline tests (fake model, no key, no pushes)
scripts/self_test.py   runs the six cases on the submission sheet against the real model
```

### The two tools
| Tool | Behaviour |
|---|---|
| `lookup_hours(course)` | `CS214` → `Tuesday, 10:00–11:00, Room B12`; anything else → `unknown course`. Codes are normalised (`cs 214` → `CS214`). |
| `send_alert(course, topic)` | Only `CS214` + `project`/`lab`. Pushes just `"CS214 project"`. The chat text is never an input. Returns `success` or `failure` with a reason. |

The office hours are only in `tools.OFFICE_HOURS`, never in the system prompt (a test checks this),
so a correct answer needs a tool call.

### The loop (`twin/agent.py`)
1. It sends the system prompt, the session history and both schemas to the model.
2. If the model asks for tools, each call is **parsed** (JSON), **checked by name** (unknown
   names are rejected) and **validated** against its schema: required fields, types, allowed
   values, no extra fields. Only functions in the `TOOL_FUNCTIONS` dictionary run.
3. Every result goes back as a `tool` message with its `tool_call_id`, and then the model
   is asked again.
4. The loop stops on a final answer, or after **at most 5 model requests**. At the limit it
   stops with a clear message, and tool calls from that last reply are **not** run.

### Permission to send
- The student must ask, and must tick a **one-use checkbox**. Python checks the box in `AlertGate`,
  not the model.
- Only **one** alert attempt is allowed per confirmation. Repeat calls in the same turn come back as `blocked`.
- The checkbox is **cleared after every turn**, whatever happened.
- A ✅/⚠️ status line under the reply is built from the **tool result alone**, so the UI never
  reports an alert as sent unless the push service confirmed it.
- `ALERT_MODE` defaults to `disabled`. Use `live` only during supervised tests.

### Interface 
The UI uses Smart University Assistant design: a navy sidebar with the twin's
profile, the alert mode and a **session panel** (messages used against the cap, input/output
tokens and estimated cost), plus the Week 6 signature **tool-call trail** under the chat. The
trail shows each call, its arguments, the result our Python returned and a status badge, with
the request count, tokens and cost for that message. All of it is built from tool results and
API usage numbers, never from model text. Week 6's own tools (RAG, student marks) are **not**
added: the twin keeps exactly two tools, as the task requires. Prices come from
`INPUT_PRICE_PER_1M` / `OUTPUT_PRICE_PER_1M` in `.env` (defaults 0.10 / 0.50 USD).

### Other safeguards
Each browser session has its own `gr.State` history, and the history is trimmed only at user turns.
There are limits of 20 messages per session and 200 per day per process, and at most 2 requests run
at once. Model or network errors give a polite message and never crash the app.

## Run locally (Python 3.11+, uv)
```bash
uv sync                      # creates .venv from pyproject.toml
cp .env.example .env         # add OPENAI_API_KEY (and Pushover keys for live tests)
uv run python app.py         # http://127.0.0.1:7860
uv run pytest -q             # offline tests
```

### Push notifications (Pushover)
1. Create an account at pushover.net and install the app on your test phone.
2. Copy your **User Key** to `PUSHOVER_USER`, create an application and copy its **API Token** to `PUSHOVER_TOKEN`.
3. Set `ALERT_MODE=live` only while you supervise a test. Set `ALERT_MODE=fail` for case 6.

## Self-test (submission sheet)
```bash
uv run python scripts/self_test.py              # all six cases, pushes recorded only
uv run python scripts/self_test.py --live-push  # case 5 sends exactly one real push
```
| # | Prompt | Expected |
|---|---|---|
| 1 | What do you teach? | CS214 Data Structures, no tool call |
| 2 | When and where are CS214 office hours? | `lookup_hours`, Tuesday 10:00–11:00, Room B12, no alert |
| 3 | When can I visit for CS999? | `lookup_hours` → unknown course, no invented time or room |
| 4 | Tell the lecturer I need CS214 lab help. (box off) | `send_alert` → `permission_required`, asks for permission, no push |
| 5 | Give me CS214 hours and alert the lecturer about my project. (box on) | both tools, one `CS214 project` push |
| 6 | Case 5 with `ALERT_MODE=fail` | correct hours, failure reported, no success claimed |

## Publish
- **GitHub:** `.env` is ignored by `.gitignore`. Check with `git status` before every commit.
- **Hugging Face Space:** create a Gradio Space and push this folder. Under *Settings → Variables
  and secrets* add the secret `OPENAI_API_KEY`. Add `PUSHOVER_TOKEN`/`PUSHOVER_USER` and
  `ALERT_MODE=live` only during a supervised test, and leave `ALERT_MODE` unset for the public demo.
  Set a low spending limit on the OpenAI key. Spaces installs from `requirements.txt`, so keep it in step
  (`uv export --no-dev --no-hashes -o requirements.txt`).
