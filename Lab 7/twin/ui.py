"""Gradio interface, styled like the Week 6 Smart University Assistant.

Each browser session gets its own gr.State, so chat histories are never shared
between students. The UI only displays what the loop and tools return: the
alert status line and the tool-call trail are built from tool results alone."""

from __future__ import annotations

import html
import json
import threading
from datetime import date
from typing import Any

import gradio as gr
from openai import OpenAI

from .agent import Agent, ToolEvent, alert_footer
from .config import AlertMode, settings
from .profile import LECTURER_NAME

# (dot class, short label, explanation) for the sidebar status card
MODE_LABEL = {
    AlertMode.DISABLED: ("dot-off", "Live alerts off", "Demo mode: no push is ever sent."),
    AlertMode.LIVE: ("dot-live", "Live alerts ON", "Supervised test: one real push per confirmation."),
    AlertMode.FAIL: ("dot-fail", "Local test mode", "Pushes are simulated as failures."),
}

EXAMPLES = [
    "What do you teach?",
    "When and where are CS214 office hours?",
    "When can I visit for CS999?",
    "Tell the lecturer I need CS214 lab help.",
    "Give me CS214 hours and alert the lecturer about my project.",
]

OK_STATUSES = {"success", "found"}
WARN_STATUSES = {"permission_required", "blocked", "unknown course"}


class DailyCap:
    """A low, process-wide limit on student messages per day for the public demo."""

    def __init__(self, limit: int) -> None:
        self.limit, self.day, self.count = limit, date.today(), 0
        self._lock = threading.Lock()

    def take(self) -> bool:
        with self._lock:
            if date.today() != self.day:
                self.day, self.count = date.today(), 0
            if self.count >= self.limit:
                return False
            self.count += 1
            return True


_daily_cap = DailyCap(limit=200)
_agent: Agent | None = None


def get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = Agent(OpenAI(api_key=settings.openai_api_key), settings)
    return _agent


def new_session() -> dict[str, Any]:
    return {"history": [], "turns": 0, "input_tokens": 0, "output_tokens": 0}


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Cost = tokens / 1,000,000 x price per million."""
    return (input_tokens * settings.input_price_per_1m + output_tokens * settings.output_price_per_1m) / 1_000_000


# -- HTML fragments --------------------------------------------------------
def _esc(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return html.escape(text)


def _badge(result: dict[str, Any]) -> str:
    status = str(result.get("status", "?"))
    kind = "ok" if status in OK_STATUSES else "warn" if status in WARN_STATUSES else "no"
    return f'<span class="badge badge-{kind}">{html.escape(status)}</span>'


def format_trace(events: list[ToolEvent], requests: int, input_tokens: int = 0, output_tokens: int = 0) -> str:
    """The tool-call trail shown under the chat: every call, its arguments and
    the result our Python code returned, plus requests, tokens and cost."""
    meta = f"{requests} model request(s)"
    if input_tokens or output_tokens:
        meta += (f" · {input_tokens:,} in / {output_tokens:,} out tokens"
                 f" · ${estimate_cost(input_tokens, output_tokens):.5f}")
    if not events:
        body = '<p class="empty">No tool calls for this message.</p>'
    else:
        steps = "".join(
            f'<li class="step"><span class="step-no">{i}</span>'
            f'<div><code>{html.escape(e.name)}({_esc(e.arguments)})</code>'
            f'<span class="result">→ {_esc(e.result)}</span></div>{_badge(e.result)}</li>'
            for i, e in enumerate(events, 1)
        )
        body = f"<ol>{steps}</ol>"
    return (f'<div class="trail"><div class="trail-head"><h3>Tool-call trail · last message</h3>'
            f'<span class="trail-meta">{meta}</span></div>{body}</div>')


EMPTY_TRACE = ('<div class="trail"><div class="trail-head"><h3>Tool-call trail · last message</h3></div>'
               '<p class="empty">No messages yet. Every tool the model calls will appear here.</p></div>')


def render_stats(session: dict[str, Any]) -> str:
    """Sidebar card: per-session usage against the caps, tokens and cost."""
    used, cap = session.get("turns", 0), settings.max_turns_per_session
    tin, tout = session.get("input_tokens", 0), session.get("output_tokens", 0)
    pct = min(100, round(100 * used / cap)) if cap else 0
    return (
        '<div class="side-card"><h3>This session</h3>'
        f'<div class="stat-row"><span>Messages</span><b>{used} / {cap}</b></div>'
        f'<div class="meter" role="progressbar" aria-valuenow="{used}" aria-valuemax="{cap}" '
        f'aria-label="Messages used"><span style="width:{pct}%"></span></div>'
        f'<div class="stat-row"><span>Input tokens</span><b>{tin:,}</b></div>'
        f'<div class="stat-row"><span>Output tokens</span><b>{tout:,}</b></div>'
        f'<div class="stat-row"><span>Est. cost</span><b>${estimate_cost(tin, tout):.5f}</b></div>'
        f'<p class="muted">Max {settings.max_model_requests} model requests per message.</p></div>'
    )


def sidebar_header() -> str:
    dot, label, note = MODE_LABEL[settings.alert_mode]
    initials = "".join(w[0] for w in LECTURER_NAME.replace("Dr.", "").split())[:2]
    return (
        f'<div class="brand"><span class="brand-mark" aria-hidden="true">{initials}</span>'
        f'<span><strong>{LECTURER_NAME}</strong><small>AI twin · Fictional demo</small></span></div>'
        '<div class="side-card" style="margin-top:16px"><h3>Profile</h3>'
        '<p><b>CS214 · Data Structures</b></p>'
        '<p class="muted">Arrays, lists, stacks, queues, trees, heaps, hash tables and graphs. '
        'I am an AI assistant, not the lecturer.</p></div>'
        '<div class="side-card" style="margin-top:16px"><h3>Alert status</h3>'
        f'<div class="mode"><span class="dot {dot}" aria-hidden="true"></span><b>{label}</b></div>'
        f'<p class="muted">{note}</p>'
        f'<p class="muted">Model: <code>{html.escape(settings.model)}</code></p></div>'
    )


PAGE_HEADER = f"""
<header class="page-header">
  <div>
    <h1>Ask {LECTURER_NAME}'s AI twin</h1>
    <p class="lede">Ask about CS214 or office hours, or ask me to let the lecturer know you need
    help with your project or lab. Office hours come only from a tool call.</p>
  </div>
  <div class="pills"><span class="pill pill-ai">AI assistant</span>
  <span class="pill pill-safe">Fictional data only</span></div>
</header>
"""


# -- events ----------------------------------------------------------------
def respond(text: str, confirmed: bool, chat: list, session: dict):
    """Returns: textbox, checkbox (always cleared), chatbot, session, trace."""
    text = (text or "").strip()
    if not text:
        return "", False, chat, session, gr.update()

    def finish(reply: str, trace: str):
        chat_out = [*chat, {"role": "user", "content": text}, {"role": "assistant", "content": reply}]
        return "", False, chat_out, session, trace

    if not settings.openai_api_key:
        return finish("The assistant is not configured: OPENAI_API_KEY is missing.", EMPTY_TRACE)
    if session["turns"] >= settings.max_turns_per_session:
        return finish("This chat reached its message limit. Click **New chat** to start again.", EMPTY_TRACE)
    if not _daily_cap.take():
        return finish("The demo has reached today's usage limit. Please try again tomorrow.", EMPTY_TRACE)

    result = get_agent().run_turn(text, session["history"], confirmed=bool(confirmed))
    session = {
        "history": result.history,
        "turns": session["turns"] + 1,
        "input_tokens": session.get("input_tokens", 0) + result.input_tokens,
        "output_tokens": session.get("output_tokens", 0) + result.output_tokens,
    }
    footer = alert_footer(result.events)
    reply = f"{result.reply}\n\n{footer}" if footer else result.reply
    return finish(reply, format_trace(result.events, result.model_requests,
                                      result.input_tokens, result.output_tokens))


def build_demo() -> gr.Blocks:
    with gr.Blocks(title=f"{LECTURER_NAME} · AI twin", fill_width=True) as demo:
        session = gr.State(new_session)

        with gr.Row(elem_id="app-shell", equal_height=False):
            with gr.Column(elem_id="sidebar", scale=0, min_width=272):
                gr.HTML(sidebar_header())
                stats = gr.HTML(render_stats(new_session()))
                new_chat = gr.Button("＋ New chat", variant="secondary", elem_id="new-chat")

            with gr.Column(elem_id="main", scale=1):
                gr.HTML(PAGE_HEADER)
                chatbot = gr.Chatbot(
                    elem_id="chatbot", height=440, label="Chat", show_label=False,
                    placeholder="### 👋 Hi! I'm the AI twin of " + LECTURER_NAME + "\n"
                                "Try: *When can I see you about my project?*",
                )
                with gr.Row(elem_id="composer"):
                    message = gr.Textbox(placeholder="Type your question…", show_label=False,
                                         scale=5, autofocus=True, lines=1, max_lines=4)
                    send = gr.Button("Send", variant="primary", scale=1, elem_id="send-btn")
                confirm = gr.Checkbox(
                    label="I confirm: send ONE alert to the lecturer (clears after each message)",
                    value=False, elem_id="confirm-box",
                )
                trace = gr.HTML(EMPTY_TRACE)
                gr.Examples(examples=EXAMPLES, inputs=message, label="Self-test prompts")
                gr.HTML('<p class="foot">Gradio · OpenAI Chat Completions with a hand-written '
                        'tool loop (no agent framework) · two tools: lookup_hours, send_alert.</p>')

        io = dict(
            fn=respond,
            inputs=[message, confirm, chatbot, session],
            outputs=[message, confirm, chatbot, session, trace],
            concurrency_limit=2,
        )
        for trigger in (message.submit, send.click):
            trigger(**io).then(render_stats, inputs=session, outputs=stats)
        new_chat.click(
            lambda: ([], new_session(), False, EMPTY_TRACE, render_stats(new_session())),
            outputs=[chatbot, session, confirm, trace, stats],
        )
    return demo
