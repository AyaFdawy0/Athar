# Testing and Validation — Smart University Assistant

Two kinds of testing were done on 2026-12-18:

1. **Automated tests** (`tests/test_app.py`, 31 tests) — the OpenAI client is replaced with a fake, so they run offline with no key and no cost.
2. **Live tests** — the real app with a real API key and the `gpt-6-luna` model. Answers are in [`SAMPLE_QA.md`](SAMPLE_QA.md).

## Run the automated tests

```bash
pip install pytest
python -m pytest -v
```

Result recorded: **31 passed**.

## Test results

| ID | Test | Input / action | Expected | Observed | Status |
|---|---|---|---|---|---|
| T01 | Start application | `python app.py` | Flask starts; dashboard opens; the 4 sample documents are indexed | `/health` ok; `/documents` → 4 documents, 13 chunks | Pass (live) |
| T02 | University RAG question | "When is the final examination timetable published?" | Answer from exam regulations, cited | Called `search_university_documents`; "three weeks before…" [exam_regulations.txt] | Pass (live + automated) |
| T03 | Registration question | "How do students register for courses?" | Grounded in student guide | Cited university_student_guide.md | Pass (live) |
| T04 | CSV loading | Open Student analytics | 10 records, class summary | 10 students, average 76.93, 8 pass / 2 fail, 80% | Pass (automated + screenshot) |
| T05 | Average and grade | S1001 | 91.67, A, Pass | 91.67, A, Pass | Pass (automated) |
| T06 | Student tool | S1004 | 51.67, F, Fail | 51.67, F, Fail | Pass (live + automated) |
| T07 | Unknown student | S9999 | Clear not-found, no crash | HTTP 404 with message | Pass (automated) |
| T08 | Empty student ID | blank | Validation message | HTTP 400 "Enter a student ID." | Pass (automated) |
| T09 | General chat | Document/tools off, "What is a REST API?" | No tools sent, no retrieval | `tools` not sent to the API; no sources | Pass (live + automated) |
| T10 | Token/cost tracking | Ask questions | Input/output/embedding tokens and cost shown; totals accumulate | Per-answer and session totals shown; multi-round tool calls are summed; rows appended to `data/usage_log.csv` | Pass (live + automated) |
| T11 | Unsupported document upload | `virus.exe` | Rejected | Skipped with "unsupported file type" | Pass (automated) |
| T12 | AI decides which tool to call | "Average and grade of S1001?" | Model calls `get_student_result` | Called `get_student_result(S1001)` | Pass (live) |
| T13 | Question not in the documents | "Parking policy?" | Says documents don't cover it | "The available university documents do not cover the parking policy." | Pass (live) |
| T14 | Follow-up question | "And what grade did they get?" after asking about S1004 | Uses conversation history | Called `get_student_result(S1004)` → F | Pass (live) |
| T15 | Tool-loop safety | Model keeps asking for tools | Stops after `MAX_TOOL_ROUNDS` and answers | Final round sent without tools; answer returned | Pass (automated) |
| T16 | Valid student CSV upload | Correct columns | Imported, dashboard refreshes | Imported; class average recalculated | Pass (automated) |
| T17 | Invalid student CSV | Missing column / non-numeric / out of range / duplicate ID | Rejected; existing data unchanged | Rejected with a line-specific message; data unchanged | Pass (automated) |
| T18 | Wrong file type for CSV | `marks.pdf` | CSV-only message | HTTP 400 | Pass (automated) |
| T19 | API failure | Network or model error | Clean error, no crash | HTTP 500 with a helpful message | Pass (automated) |
| T20 | UI layout & accessibility | Browser gate at 390 / 768 / 1024 / 1440 px | No sideways scroll, overflow, low contrast, tiny targets or hidden focus | Gate PASS; screenshots reviewed | Pass |

## Bug found during live testing (fixed)

`gpt-6-luna` rejects function tools on `/v1/chat/completions` unless `reasoning_effort` is `none`. The app now sends `REASONING_EFFORT` (default `none`) with tool-calling requests, and retries without it for models that do not accept the parameter.

## Limitations

- All student data, university rules and the university itself are fictional.
- Grade bands and the pass mark are demo assumptions, not official rules.
- No login or roles: anyone who can open the page can see all student marks and replace the CSV. Not suitable for real student data.
- The vector index is kept in memory and re-embedded at every start-up (a small embedding cost each time).
- Scanned/image-only PDFs need OCR first. DOCX page numbers are not kept.
- Similarity ranking does not guarantee correctness; the model can still misread a passage.
- Cost figures are estimates based on the prices in `.env`; they are not a bill.
- Usage totals reset when the server restarts (the CSV log keeps history).
- Single-user lab app: Flask's development server, no rate limiting.
