# Smart University Assistant

A Flask web app that answers student questions from university documents (RAG), analyses a fictional student-marks CSV, lets the AI model call Python tools (function calling), and tracks every token and its estimated cost.

All data and the university itself ("Suez Canal University") are fictional.

## Features
- **Ask the assistant.** A chat thread with follow-up questions. The model decides which tools to call, and each answer shows the tool calls, the source passages and the cost.
- **Document search (RAG).** Upload PDF, DOCX, TXT or MD files. Text is chunked, embedded with `text-embedding-3-small` and searched by cosine similarity. Four sample university documents are included and indexed on start-up.
- **Student data analysis.** Reads `data/student_marks.csv`, then calculates averages, grades, pass/fail, pass rate, grade distribution, per-course results and the highest and lowest students. The table can be searched, filtered and sorted. A replacement CSV can be uploaded and is validated first.
- **AI tools.** `get_student_result`, `check_pass_status`, `get_class_summary` and `search_university_documents`. The model calls them through OpenAI function calling, and you can also run them directly from the dashboard.
- **Usage tracking.** Input, output and embedding tokens with estimated cost for each answer and for the whole session, plus a recent-requests table and a persistent `data/usage_log.csv`.
- **Responsive and accessible UI.** Works from phone (360px) to desktop, with keyboard focus rings and readable text sizes.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # Windows: Copy-Item .env.example .env
# edit .env: add your API key, check the model ID and prices
python app.py
```

Open http://127.0.0.1:5000.

### Configuration (`.env`)
| Variable | Default | Notes |
|---|---|---|
| `OPENAI_API_KEY` | — | Required. Never commit it. |
| `OPENAI_MODEL` | `gpt-6-luna` | Must support function calling |
| `REASONING_EFFORT` | `none` | Sent with tool-calling requests (gpt-6-luna needs `none` on Chat Completions). Leave empty for models without this parameter. |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | |
| `INPUT_PRICE_PER_1M` / `OUTPUT_PRICE_PER_1M` / `EMBEDDING_PRICE_PER_1M` | 0.10 / 0.50 / 0.02 | USD per million tokens. Check current pricing. |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` / `TOP_K` | 180 / 40 / 4 | RAG settings |
| `MAX_TOOL_ROUNDS` | 4 | Upper limit on tool-calling rounds per question |

## Try it
- "When is the final examination timetable published?"
- "What should I bring to an exam?"
- "What is the average and grade of student S1001?"
- "Did S1004 pass?", then the follow-up "And what grade did they get?"
- "Give me a summary of the Database Fundamentals class."
- "What is the parking policy?" (not in the documents, so the assistant should say so)

Recorded live answers, token counts and costs are in [SAMPLE_QA.md](SAMPLE_QA.md).

## Tests
```bash
pip install pytest
python -m pytest -v      # 31 tests; uses a fake OpenAI client, no key or cost
```
Results and limitations are in [TESTING.md](TESTING.md).

## Project structure
```text
Smart_University_Assistant/
├── app.py                    # Flask routes + tool-calling loop
├── assistant_tools.py        # tool schemas + dispatcher
├── rag.py                    # extract, chunk, embed, search
├── student_services.py       # CSV analysis + student tools
├── usage_tracker.py          # token / cost tracking + CSV log
├── documents/                # fictional university documents
│   ├── university_student_guide.md
│   ├── exam_regulations.txt
│   ├── academic_policy_and_grading.md
│   └── academic_calendar_2026_2027.md
├── data/student_marks.csv    # 10 fictional students
<<<<<<< HEAD
├── templates/                # base.html + one page per tool:
│                             #   / dashboard, /assistant, /library, /analytics, /lookup, /costs
=======
├── templates/index.html
>>>>>>> 5605b69 (create a smart university assistant)
├── static/app.js, static/style.css
├── tests/test_app.py
├── .env.example              # copy to .env (git-ignored)
├── README.md
├── TECHNICAL_DOCUMENTATION.md  # idea, architecture, tools, requirements coverage
├── SAMPLE_QA.md                # sample questions and answers
├── TESTING.md                  # test results and limitations
└── BRIDGE_CHECKLIST.md
```

## Safety
- Use fictional student data only. Never upload real student records.
- `.env` is listed in `.gitignore`. Commit only `.env.example`, and never commit an API key.
- There is no login: this is a learning prototype, not a production student information system.
- Costs shown are estimates, not a bill.
