"""Print each student's average mark and letter grade from a CSV (see SPEC.md)."""
import csv
import sys

BANDS = [(90, "A"), (80, "B"), (70, "C"), (60, "D")]


def letter(avg):
    for low, grade in BANDS:
        if avg >= low:
            return grade
    return "F"


def parse_mark(value):
    """Return a float in 0..100, None for an empty cell, or raise ValueError."""
    value = value.strip()
    if value == "":
        return None
    mark = float(value)
    if not 0 <= mark <= 100:
        raise ValueError(value)
    return mark


def grade_row(row, mark_cols):
    sid, name = row["student_id"].strip(), row["name"].strip()
    marks, missing = [], []
    for col in mark_cols:
        try:
            mark = parse_mark(row.get(col) or "")
        except ValueError:
            print(f"{sid} {name}: invalid mark '{row[col].strip()}' in {col}", file=sys.stderr)
            return
        if mark is None:
            missing.append(col)
        else:
            marks.append(mark)
    note = f" (missing: {', '.join(missing)})" if missing else ""
    if not marks:
        print(f"{sid}  {name:<20}  no marks{note}")
        return
    avg = sum(marks) / len(marks)
    print(f"{sid}  {name:<20}  avg {avg:5.1f}  grade {letter(avg)}{note}")


def main(path="marks.csv"):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames:
            reader.fieldnames = [c.strip().lower() for c in reader.fieldnames]
        rows = list(reader)
        if not reader.fieldnames or not rows:
            print("No student data found.", file=sys.stderr)
            return 1
        mark_cols = [c for c in reader.fieldnames if c not in ("student_id", "name")]
        for row in rows:
            grade_row(row, mark_cols)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
