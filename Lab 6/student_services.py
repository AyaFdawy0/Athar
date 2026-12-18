"""CSV-based student analysis and the assistant's student tools.

All demo data is fictional. Only Python's standard library is used here so the
logic is easy to read: file handling (csv), loops, conditions, lists and dicts.
"""
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STUDENT_CSV = BASE_DIR / "data" / "student_marks.csv"
PASS_MARK = 60
MARK_COLUMNS = ("assignment", "midterm", "final")
REQUIRED_COLUMNS = ("student_id", "student_name", "course") + MARK_COLUMNS

# Grade bands, highest first. These are demo rules, not official policy.
GRADE_BANDS = [(90, "A"), (80, "B"), (70, "C"), (60, "D"), (0, "F")]


def grade_for_average(average):
    """Return the letter grade for a numeric average."""
    for minimum, letter in GRADE_BANDS:
        if average >= minimum:
            return letter
    return "F"


def calculate_average(marks):
    """Average of a list of marks, using a simple loop."""
    if not marks:
        return 0.0
    total = 0.0
    for mark in marks:
        total += mark
    return total / len(marks)


def _parse_mark(row, column, line_number):
    raw = (row.get(column) or "").strip()
    try:
        mark = float(raw)
    except ValueError:
        raise ValueError(
            f"Line {line_number}: '{column}' must be a number (got '{raw or 'empty'}')."
        ) from None
    if mark < 0 or mark > 100:
        raise ValueError(f"Line {line_number}: '{column}' must be between 0 and 100.")
    return mark


def load_students(path=STUDENT_CSV):
    """Read fictional student records from CSV and calculate average/grade/status."""
    students = []
    seen_ids = set()
    with Path(path).open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        header = [name.strip() for name in (reader.fieldnames or [])]
        missing = [column for column in REQUIRED_COLUMNS if column not in header]
        if missing:
            raise ValueError("CSV is missing required column(s): " + ", ".join(missing) + ".")
        reader.fieldnames = header

        # Line 1 is the header, so data starts at line 2.
        for line_number, row in enumerate(reader, start=2):
            if not any((value or "").strip() for value in row.values() if isinstance(value, str)):
                continue  # skip blank lines
            student_id = (row.get("student_id") or "").strip()
            if not student_id:
                raise ValueError(f"Line {line_number}: student_id is empty.")
            if student_id.upper() in seen_ids:
                raise ValueError(f"Line {line_number}: duplicate student_id '{student_id}'.")
            seen_ids.add(student_id.upper())

            marks = [_parse_mark(row, column, line_number) for column in MARK_COLUMNS]
            average = calculate_average(marks)
            students.append({
                "student_id": student_id,
                "student_name": (row.get("student_name") or "").strip(),
                "course": (row.get("course") or "").strip(),
                "assignment": marks[0],
                "midterm": marks[1],
                "final": marks[2],
                "average": round(average, 2),
                "grade": grade_for_average(average),
                "status": "Pass" if average >= PASS_MARK else "Fail",
            })
    return students


def summarize(students):
    """Class-level statistics for a list of analysed students."""
    if not students:
        return {
            "total_students": 0, "class_average": 0, "passed": 0, "failed": 0,
            "pass_rate": 0, "highest": None, "lowest": None,
            "grade_distribution": {letter: 0 for _, letter in GRADE_BANDS},
        }

    distribution = {letter: 0 for _, letter in GRADE_BANDS}
    passed = 0
    for student in students:
        distribution[student["grade"]] += 1
        if student["status"] == "Pass":
            passed += 1

    best = max(students, key=lambda s: s["average"])
    worst = min(students, key=lambda s: s["average"])
    return {
        "total_students": len(students),
        "class_average": round(calculate_average([s["average"] for s in students]), 2),
        "passed": passed,
        "failed": len(students) - passed,
        "pass_rate": round(passed / len(students) * 100, 1),
        "highest": {k: best[k] for k in ("student_id", "student_name", "average")},
        "lowest": {k: worst[k] for k in ("student_id", "student_name", "average")},
        "grade_distribution": distribution,
    }


def course_breakdown(students):
    """Group students by course and summarize each group."""
    groups = {}
    for student in students:
        groups.setdefault(student["course"], []).append(student)
    result = []
    for course, members in sorted(groups.items()):
        summary = summarize(members)
        result.append({
            "course": course,
            "students": summary["total_students"],
            "average": summary["class_average"],
            "passed": summary["passed"],
            "failed": summary["failed"],
            "pass_rate": summary["pass_rate"],
        })
    return result


def analyze_students(path=STUDENT_CSV):
    students = load_students(path)
    return {
        "students": students,
        "summary": summarize(students),
        "courses": course_breakdown(students),
        "rules": {"pass_mark": PASS_MARK, "grade_bands": GRADE_BANDS},
    }


# --------------------------------------------------------------------------
# Assistant tools: plain Python functions the AI model can ask the app to run.
# --------------------------------------------------------------------------

def get_student_result(student_id, path=STUDENT_CSV):
    """Tool: one fictional student's marks, average, grade and pass status."""
    target = str(student_id).strip().upper()
    if not target:
        return None
    for student in load_students(path):
        if student["student_id"].upper() == target:
            return {key: student[key] for key in (
                "student_id", "student_name", "course", "assignment", "midterm",
                "final", "average", "grade", "status")}
    return None


def check_pass_status(student_id, path=STUDENT_CSV):
    """Tool: has the student passed? Returns a short explanation."""
    result = get_student_result(student_id, path)
    if result is None:
        return None
    passed = result["status"] == "Pass"
    return {
        "student_id": result["student_id"],
        "student_name": result["student_name"],
        "average": result["average"],
        "pass_mark": PASS_MARK,
        "passed": passed,
        "explanation": (
            f"Average {result['average']:.2f} is "
            f"{'at or above' if passed else 'below'} the pass mark of {PASS_MARK}."
        ),
    }


def get_class_summary(course=None, path=STUDENT_CSV):
    """Tool: class statistics, optionally filtered to one course (case-insensitive)."""
    students = load_students(path)
    if course:
        wanted = str(course).strip().lower()
        students = [s for s in students if wanted in s["course"].lower()]
        if not students:
            return None
    summary = summarize(students)
    summary["course_filter"] = course or "All courses"
    summary["courses"] = course_breakdown(students)
    return summary
