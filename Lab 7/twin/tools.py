"""The model's two tools: data, hand-written JSON schemas and the name->function map."""

from __future__ import annotations

from typing import Any, Callable

from . import notifier
from .config import settings

# Office hours live here only, never in the system prompt (fictional data).
OFFICE_HOURS: dict[str, str] = {
    "CS214": "Tuesday, 10:00–11:00, Room B12",
}

ALERT_COURSES = ("CS214",)
ALERT_TOPICS = ("project", "lab")


def normalize_course(course: str) -> str:
    """'cs 214' -> 'CS214'."""
    return "".join(str(course).split()).upper()


def lookup_hours(course: str) -> dict[str, Any]:
    code = normalize_course(course)
    hours = OFFICE_HOURS.get(code)
    if hours is None:
        return {"course": code, "status": "unknown course"}
    return {"course": code, "status": "found", "office_hours": hours}


def send_alert(course: str, topic: str) -> dict[str, Any]:
    """Push only the course code and topic. The chat text is never an input here."""
    code = normalize_course(course)
    topic = str(topic).strip().lower()
    if code not in ALERT_COURSES or topic not in ALERT_TOPICS:
        return {"status": "failure", "reason": "only CS214 with topic 'project' or 'lab' is supported"}

    result = notifier.push(f"{code} {topic}", settings)
    if result.ok:
        return {"status": "success", "course": code, "topic": topic}
    return {"status": "failure", "course": code, "topic": topic, "reason": result.detail}


# Hand-written schemas (OpenAI Chat Completions "tools" format).
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_hours",
            "description": (
                "Look up the lecturer's office hours (day, time and room) for a course code. "
                "Returns 'unknown course' when there is no record. Always use this for "
                "questions about office hours or when the student can visit."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course": {
                        "type": "string",
                        "description": "Course code exactly as the student gave it, e.g. 'CS214'.",
                    }
                },
                "required": ["course"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_alert",
            "description": (
                "Send one push notification to the lecturer saying a student needs help. "
                "Only the course code and topic are sent. Use only when the student asks "
                "you to let the lecturer know. Returns success or failure."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "course": {
                        "type": "string",
                        "enum": list(ALERT_COURSES),
                        "description": "Course code. Only CS214 is supported.",
                    },
                    "topic": {
                        "type": "string",
                        "enum": list(ALERT_TOPICS),
                        "description": "What the student needs help with.",
                    },
                },
                "required": ["course", "topic"],
                "additionalProperties": False,
            },
        },
    },
]

TOOL_FUNCTIONS: dict[str, Callable[..., dict[str, Any]]] = {
    "lookup_hours": lookup_hours,
    "send_alert": send_alert,
}

SCHEMAS_BY_NAME = {schema["function"]["name"]: schema["function"]["parameters"] for schema in TOOL_SCHEMAS}


def validate_arguments(name: str, args: Any) -> str | None:
    """Check parsed arguments against the tool's schema. Returns an error or None."""
    schema = SCHEMAS_BY_NAME[name]
    if not isinstance(args, dict):
        return "arguments must be a JSON object"
    missing = [key for key in schema["required"] if key not in args]
    if missing:
        return f"missing required field(s): {', '.join(missing)}"
    extra = sorted(set(args) - set(schema["properties"]))
    if extra:
        return f"unexpected field(s): {', '.join(extra)}"
    for key, value in args.items():
        spec = schema["properties"][key]
        if not isinstance(value, str) or not value.strip():
            return f"'{key}' must be a non-empty string"
        allowed = spec.get("enum")
        if allowed:
            normalized = normalize_course(value) if key == "course" else value.strip().lower()
            if normalized not in allowed:
                return f"'{key}' must be one of {allowed}"
    return None
