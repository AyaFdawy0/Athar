from dataclasses import replace

from twin import ui
from twin.agent import ToolEvent, TurnResult


class StubAgent:
    def __init__(self):
        self.seen = []

    def run_turn(self, text, history, confirmed):
        self.seen.append(confirmed)
        events = [ToolEvent("send_alert", {}, {"status": "success", "course": "CS214", "topic": "lab"})]
        return TurnResult("Done.", history + [{"role": "user", "content": text}], events, 2)


def test_checkbox_cleared_and_verified_footer(monkeypatch):
    stub = StubAgent()
    monkeypatch.setattr(ui, "_agent", stub)
    monkeypatch.setattr(ui, "settings", replace(ui.settings, openai_api_key="test"))
    text, confirm, chat, session, trace = ui.respond("alert please", True, [], ui.new_session())
    assert (text, confirm) == ("", False)
    assert stub.seen == [True]
    assert chat[-1]["content"].endswith("✅ Alert sent: CS214 · lab")
    assert session["turns"] == 1 and "2 model request" in trace


def test_sessions_do_not_share_history(monkeypatch):
    monkeypatch.setattr(ui, "_agent", StubAgent())
    monkeypatch.setattr(ui, "settings", replace(ui.settings, openai_api_key="test"))
    s1, s2 = ui.new_session(), ui.new_session()
    *_, s1, _ = ui.respond("hello", False, [], s1)
    assert s1["history"] and s2["history"] == []


def test_session_turn_limit(monkeypatch):
    monkeypatch.setattr(ui, "settings", replace(ui.settings, openai_api_key="test", max_turns_per_session=1))
    _, _, chat, _, _ = ui.respond("hi", False, [], {"history": [], "turns": 1})
    assert "limit" in chat[-1]["content"]


class TokenAgent(StubAgent):
    def run_turn(self, text, history, confirmed):
        result = super().run_turn(text, history, confirmed)
        result.input_tokens, result.output_tokens = 1000, 200
        return result


def test_session_tokens_and_cost(monkeypatch):
    monkeypatch.setattr(ui, "_agent", TokenAgent())
    monkeypatch.setattr(ui, "settings", replace(ui.settings, openai_api_key="test",
                                                input_price_per_1m=1.0, output_price_per_1m=2.0))
    *_, session, trace = ui.respond("hi", False, [], ui.new_session())
    *_, session, _ = ui.respond("again", False, [], session)
    assert (session["input_tokens"], session["output_tokens"]) == (2000, 400)
    assert "$0.00140" in trace  # 1000*1/1M + 200*2/1M for the last message
    assert "$0.00280" in ui.render_stats(session)


def test_trace_escapes_model_supplied_text():
    event = ToolEvent("lookup_hours", {"course": "<script>x</script>"}, {"status": "unknown course"})
    out = ui.format_trace([event], 1)
    assert "<script>" not in out and "&lt;script&gt;" in out
