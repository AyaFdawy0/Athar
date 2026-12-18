# Sample Questions and Answers

Real answers recorded on 2026-12-18 from a live run against `gpt-6-luna` (University assistant mode unless noted). Wording may vary between runs; the tools called and the facts should not.

| # | Question | Tool(s) the model called | Answer (abridged) | Tokens in / out / embedding | Est. cost |
|---|---|---|---|---|---|
| 1 | When is the final examination timetable published? | `search_university_documents` | Published on the Student Portal at least three weeks before the final examination period begins. [exam_regulations.txt] | 2,061 / 56 / 8 | $0.000234 |
| 2 | What should a student bring to an examination? | `search_university_documents` | Valid Student ID card (or a temporary pass), blue/black pens, pencil, eraser; a non-programmable calculator only if permitted. Phones, smart watches and earphones are not allowed. [exam_regulations.txt] | 2,175 / 140 / 10 | $0.000288 |
| 3 | How do students register for courses? | `search_university_documents` | Online via Student Portal → Academic > Course Registration, after the advisor approves the study plan; opens two weeks before classes, closes end of week 1; prerequisites must be passed. [university_student_guide.md] | 2,197 / 112 / 8 | $0.000276 |
| 4 | What is the average and grade of student S1001? | `get_student_result(S1001)` | Average **91.67**, grade **A**. | 1,184 / 44 / 0 | $0.000140 |
| 5 | Did student S1004 pass? | `check_pass_status(S1004)` | No. Average 51.67, below the pass mark of 60. | 1,161 / 45 / 0 | $0.000139 |
| 6 | Give me a summary of the Database Fundamentals class. | `get_class_summary(Database Fundamentals)` | 5 students, average 74.73, 4 passed / 1 failed (80%), grades 1 A · 2 B · 1 D · 1 F, highest S1010 (92.33), lowest S1009 (51.67). | 1,291 / 115 / 0 | $0.000187 |
| 7 | What is the university's parking policy? *(not in the documents)* | `search_university_documents` | "The available university documents do not cover the parking policy." No invented answer. | 2,111 / 49 / 9 | $0.000236 |
| 8 | *(follow-up after #5)* And what grade did they get? | `get_student_result(S1004)` | S1004 received an **F**. (Conversation history resolved "they".) | 1,236 / 33 / 0 | $0.000140 |
| 9 | Explain what a REST API is in two sentences. *(General chat mode)* | none | A REST API lets systems communicate over HTTP using methods like GET/POST/PUT/DELETE, organising data as resources identified by URLs, usually exchanged as JSON. | 50 / 66 / 0 | $0.000038 |

Costs use the default prices in `.env.example` (input $0.10, output $0.50, embedding $0.02 per 1M tokens). Check your provider's current prices.

## Direct tool calls (no AI model, no cost)

| Input | Tool | Result |
|---|---|---|
| `S1001` | `get_student_result` | Maya Hassan · Introduction to Python · 95 / 88 / 92 · average 91.67 · A · Pass |
| `S1004` | `check_pass_status` | Adam Samir · average 51.67 · pass mark 60 · did not pass |
| `S9999` | `get_student_result` | 404 — "Student ID 'S9999' was not found in the fictional dataset." |
| *(empty)* | any | 400 — "Enter a student ID." |
