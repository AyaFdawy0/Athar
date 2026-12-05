# SPEC: grades.py

**Input:** a CSV file (default `marks.csv`, or a path given as the first argument) with a header row
`student_id,name,<mark columns...>`. Every column after `name` is a mark from 0 to 100 (synthetic data only).

**Output:** one line per student, in file order:
`S001  Ahmed Hassan          avg  91.2  grade A`
The average is the mean of that student's valid marks, printed with 1 decimal place.
The grade uses the **unrounded** average.

**Grade bands:** 90 and above = A, 80–89.99 = B, 70–79.99 = C, 60–69.99 = D, below 60 = F.

**Edge cases**
1. *Empty file* (no header or no data rows): print `No student data found.` to stderr, exit code 1.
2. *Missing mark* (empty cell): skip it, average the remaining marks, and add `(missing: <column>)` to the line.
   If a student has no valid marks at all, print `no marks` instead of an average.
3. *Mark above 100 (or below 0, or not a number)*: the student is not graded; print
   `<id> <name>: invalid mark '<value>' in <column>` to stderr and continue with the next student.

**Checks** (run from the repo root)
1. `python grades.py marks.csv` → 9 graded lines + 1 error line; S001 shows `avg  91.2  grade A`.
2. `python grades.py marks.csv` → S006 shows `avg  76.0  grade C (missing: midterm)`.
3. `python grades.py marks.csv` → stderr has `S008 Laila Samir: invalid mark '105' in assignment`.
4. `python grades.py marks.csv` → S004 (average exactly 89.5) shows `avg  89.5  grade B` (no rounding up).
5. Create an empty file yourself (`touch empty.csv`, not kept in the repo) and run `python grades.py empty.csv` → `No student data found.`, exit code 1.
