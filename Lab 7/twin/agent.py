"""The tool-calling loop in plain Python: no agent framework."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from openai import AuthenticationError, BadRequestError, OpenAIError

from .config import Settings
from .profile import SYSTEM_PROMPT
from .tools import TOOL_FUNCTIONS, TOOL_SCHEMAS, validate_arguments

log = logging.getLogger(__name__)

Message = dict[str, Any]


@dataclass
class ToolEvent:
    """One tool call the model asked for, and what our code answered."""

    name: str
    arguments: Any
    result: dict[str, Any]


@dataclass
class TurnResult:
    reply: str
    history: list[Message]
    events: list[ToolEvent] = field(default_factory=list)
    model_requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def alert_events(self) -> list[ToolEvent]:
        return [event for event in self.events if event.name == "send_alert"]


class AlertGate:
    """Python-side permission for send_alert: the box must be ticked for this
    turn, and it allows a single attempt (a failed push uses it up too)."""

    def __init__(self, confirmed: bool) -> None:
        self.confirmed = confirmed
        self.used = False

    def refusal(self) -> dict[str, Any] | None:
        if not self.confirmed:
            return {
                "status": "permission_required",
                "reason": "the student has not ticked the one-use confirmation box",
            }
        if self.used:
            return {"status": "blocked", "reason": "only one alert is allowed per confirmation"}
        self.used = True
        return None


class Agent:
    def __init__(self, client: Any, cfg: Settings) -> None:
        self.client = client
        self.cfg = cfg

    # -- model -----------------------------------------------------------
    def _request(self, messages: list[Message]) -> Any:
        kwargs: dict[str, Any] = {
            "model": self.cfg.model,
            "messages": messages,
            "tools": TOOL_SCHEMAS,
            "tool_choice": "auto",
        }
        if self.cfg.reasoning_effort:
            kwargs["reasoning_effort"] = self.cfg.reasoning_effort
        try:
            return self.client.chat.completions.create(**kwargs)
        except BadRequestError as error:
            # Some models reject reasoning_effort: retry once without it.
            if "reasoning_effort" in kwargs and "reasoning_effort" in str(error):
                kwargs.pop("reasoning_effort")
                return self.client.chat.completions.create(**kwargs)
            raise

    # -- tools -----------------------------------------------------------
    def _execute(self, call: Any, gate: AlertGate) -> ToolEvent:
        name = call.function.name
        if name not in TOOL_FUNCTIONS:
            return ToolEvent(name, call.function.arguments, {"status": "error", "reason": f"unknown tool '{name}'"})
        try:
            args = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError:
            return ToolEvent(name, call.function.arguments, {"status": "error", "reason": "arguments are not valid JSON"})

        error = validate_arguments(name, args)
        if error:
            return ToolEvent(name, args, {"status": "error", "reason": error})

        if name == "send_alert":
            refusal = gate.refusal()
            if refusal:
                return ToolEvent(name, args, refusal)

        try:
            result = TOOL_FUNCTIONS[name](**args)
        except Exception:  # a tool bug must not crash the chat
            log.exception("Tool %s failed", name)
            result = {"status": "error", "reason": "the tool failed unexpectedly"}
        return ToolEvent(name, args, result)

    # -- loop ------------------------------------------------------------
    def run_turn(self, user_text: str, history: list[Message], confirmed: bool) -> TurnResult:
        """Answer one student message. `history` is never mutated: the new
        history is returned so each Gradio session keeps its own copy."""
        gate = AlertGate(confirmed)
        turn: list[Message] = [{"role": "user", "content": user_text}]
        events: list[ToolEvent] = []
        tokens = {"input_tokens": 0, "output_tokens": 0}  # summed over this turn's requests

        for request_no in range(1, self.cfg.max_model_requests + 1):
            messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history, *turn]
            try:
                response = self._request(messages)
            except AuthenticationError:
                log.error("OpenAI rejected the API key (401). Check OPENAI_API_KEY.")
                return TurnResult(
                    "The assistant is misconfigured: the OpenAI API key was rejected. "
                    "Please tell the course team.", history, events, request_no, **tokens,
                )
            except OpenAIError as error:
                log.error("Model request failed: %s", error)
                return TurnResult(
                    "Sorry, I can't reach the language model right now. Please try again shortly.",
                    history, events, request_no, **tokens,
                )

            usage = getattr(response, "usage", None)
            if usage is not None:
                tokens["input_tokens"] += getattr(usage, "prompt_tokens", 0) or 0
                tokens["output_tokens"] += getattr(usage, "completion_tokens", 0) or 0

            message = response.choices[0].message
            tool_calls = message.tool_calls or []

            if not tool_calls:  # final answer
                turn.append({"role": "assistant", "content": message.content or ""})
                return TurnResult(message.content or "", trim(history + turn, self.cfg.max_history_turns),
                                  events, request_no, **tokens)

            if request_no == self.cfg.max_model_requests:
                break  # no budget left to send results back: don't run these calls

            turn.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {"id": c.id, "type": "function",
                     "function": {"name": c.function.name, "arguments": c.function.arguments}}
                    for c in tool_calls
                ],
            })
            for call in tool_calls:  # every call ID gets an answer
                event = self._execute(call, gate)
                events.append(event)
                turn.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(event.result)})

        stop = (f"I stopped because I reached the limit of {self.cfg.max_model_requests} "
                "model requests for one message. Please rephrase or ask one thing at a time.")
        # The unanswered calls were never added, so the history stays valid.
        turn.append({"role": "assistant", "content": stop})
        return TurnResult(stop, trim(history + turn, self.cfg.max_history_turns),
                          events, self.cfg.max_model_requests, **tokens)


def trim(history: list[Message], max_turns: int) -> list[Message]:
    """Keep the last `max_turns` student turns, cutting only at user messages
    so tool calls and their results are never separated."""
    user_indexes = [i for i, m in enumerate(history) if m["role"] == "user"]
    if len(user_indexes) <= max_turns:
        return history
    return history[user_indexes[-max_turns]:]


def alert_footer(events: list[ToolEvent]) -> str:
    """A status line built from tool results only, never from model text."""
    lines = []
    for event in events:
        if event.name != "send_alert":
            continue
        status = event.result.get("status")
        if status == "success":
            lines.append(f"✅ Alert sent: {event.result['course']} · {event.result['topic']}")
        else:
            lines.append(f"⚠️ Alert not sent: {event.result.get('reason', status)}")
    return "\n".join(lines)
