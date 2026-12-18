"""Tools the AI model can call through the Chat Completions function-calling API.

Each tool is described by a JSON schema (TOOL_SCHEMAS) and implemented by a
plain Python function. `run_tool` dispatches a model's tool call to the
matching function and returns a JSON-serialisable result.
"""
import json

from student_services import check_pass_status, get_class_summary, get_student_result

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_university_documents",
            "description": (
                "Search the university knowledge base (student guide, exam regulations, "
                "registration procedures, academic calendar, policies). Use this for ANY "
                "question about university rules, schedules, procedures or information."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "A focused search query, e.g. 'exam timetable publication date'.",
                    }
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_student_result",
            "description": (
                "Look up one fictional student by ID (e.g. S1001) and return their "
                "assignment, midterm and final marks, average, letter grade and Pass/Fail status."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student ID such as S1001."}
                },
                "required": ["student_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_pass_status",
            "description": "Check whether a fictional student passed, compared with the pass mark.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student ID such as S1004."}
                },
                "required": ["student_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_class_summary",
            "description": (
                "Class statistics from the student marks CSV: number of students, class average, "
                "pass/fail counts, pass rate, grade distribution, highest and lowest student. "
                "Optionally filter by course name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course": {
                        "type": "string",
                        "description": "Optional course name or part of it, e.g. 'Python'.",
                    }
                },
                "additionalProperties": False,
            },
        },
    },
]


def run_tool(name, raw_arguments, store):
    """Execute one tool call. Returns (result_dict, sources, embedding_tokens)."""
    try:
        arguments = json.loads(raw_arguments or "{}")
        if not isinstance(arguments, dict):
            raise ValueError
    except (json.JSONDecodeError, ValueError):
        return {"error": "Tool arguments were not valid JSON."}, [], 0

    try:
        if name == "search_university_documents":
            query = str(arguments.get("query", "")).strip()
            if not query:
                return {"error": "A search query is required."}, [], 0
            if not store.list_documents():
                return {"error": "The knowledge base is empty. No documents are indexed."}, [], 0
            sources, tokens = store.search(query)
            passages = [
                {
                    "source": item["source"],
                    "page": item.get("page"),
                    "score": item["score"],
                    "text": item["text"],
                }
                for item in sources
            ]
            return {"query": query, "passages": passages}, sources, tokens

        if name == "get_student_result":
            result = get_student_result(arguments.get("student_id", ""))
            return (result or {"error": "Student ID was not found in the fictional dataset."}), [], 0

        if name == "check_pass_status":
            result = check_pass_status(arguments.get("student_id", ""))
            return (result or {"error": "Student ID was not found in the fictional dataset."}), [], 0

        if name == "get_class_summary":
            result = get_class_summary(arguments.get("course"))
            return (result or {"error": "No students matched that course."}), [], 0

        return {"error": f"Unknown tool '{name}'."}, [], 0
    except (OSError, ValueError) as error:
        return {"error": str(error)}, [], 0


def summarize_tool_result(name, result):
    """One-line, human-readable summary of a tool result for the UI."""
    if "error" in result:
        return result["error"]
    if name == "search_university_documents":
        names = sorted({p["source"] for p in result.get("passages", [])})
        return f"{len(result.get('passages', []))} passage(s) from {', '.join(names) or 'no documents'}"
    if name == "get_student_result":
        return (f"{result['student_name']} ({result['student_id']}): average "
                f"{result['average']:.2f}, grade {result['grade']}, {result['status']}")
    if name == "check_pass_status":
        return f"{result['student_name']}: {'passed' if result['passed'] else 'did not pass'} — {result['explanation']}"
    if name == "get_class_summary":
        return (f"{result['course_filter']}: {result['total_students']} students, average "
                f"{result['class_average']:.2f}, pass rate {result['pass_rate']}%")
    return "Done"
