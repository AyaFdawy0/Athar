# REVIEW of the AI-generated grades.py

## 1. Wrong result: missing marks counted as 0 (step 2 version) — FIXED
**What:** the first version used `float(row[c] or 0)`, so an empty cell became a 0 and still counted in the average.
**Why it matters:** Salma Mostafa (S006, midterm empty) got `avg 57.0 grade F` instead of `avg 76.0 grade C`.
A silent failing grade is the worst kind of bug in a grading tool. It also broke SPEC edge case 2.
The same version accepted Laila Samir's `105` and gave her an A (98.8) with no warning (SPEC edge case 3).
**How I checked:** ran `python grades.py marks.csv` after step 2 and compared S006 with a hand calculation:
(72+80+76)/3 = 76.0, not (72+0+80+76)/4 = 57.0. Fixed in step 3; the output now shows
`S006  Salma Mostafa  avg  76.0  grade C (missing: midterm)` and stderr shows `S008 Laila Samir: invalid mark '105' in assignment`.

## 2. Doubt: printed average is rounded, the grade is not — LEFT (documented in SPEC)
**What:** the grade uses the exact average, but the average is printed with 1 decimal.
**Why it matters:** in marks.csv Nour Salem (S004) averages exactly 89.5 and gets a B; some schools would round that up to 90 = A. In a quick ad-hoc CSV
(not in the repo) with two marks of 59.99, the script printed `avg  60.0  grade F`. A student reading
"60.0 → F" would think the script is wrong. The AI silently picked "no rounding".
**How I checked:** ran `python grades.py marks.csv` and the ad-hoc 59.99 CSV; hand-checked
(85+91+88+94)/4 = 89.5. I kept the behaviour but wrote "grade uses the unrounded average" in SPEC.md. The rounding
policy is a decision for the teacher, not for the agent.

## 3. Silent assumption: header names match exactly — FIXED
**What:** the code assumed headers are exactly `student_id` and `name`. A header like `student_id, name ,quiz`
(spaces, common in Excel exports) crashed the script.
**Why it matters:** a crash with a Python traceback instead of grades. A file saved with a UTF-8 BOM has the same
problem; that one was already handled with `encoding="utf-8-sig"`.
**How I checked:** ran the script on a small CSV with spaces in the header (`student_id, name ,quiz`); it ended with `KeyError: 'name'`. After the fix
(headers are stripped and lower-cased), it prints `X1  Space Header  avg  80.0  grade B`.

**Also noticed (not fixed):** duplicate names (two students both called "Same Name") are printed as separate students
without a warning. A row with an extra trailing cell is silently ignored. The script exits with code 0 even when
some students were skipped as invalid. No made-up or outdated functions were found:
`csv.DictReader`, `utf-8-sig` and f-strings are all standard in Python 3.11.
