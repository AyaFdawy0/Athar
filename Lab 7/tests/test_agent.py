"""Loop tests with a scripted fake model: no API key, no cost, no pushes."""

import json
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest

from twin import tools
from twin.agent import Agent, alert_footer, trim
from twin.config import AlertMode, settings

CFG = replace(settings, max_model_requests=5, reasoning_effort="")


def call(name, args, cid="call_1"):
    raw = args if isinstance(args, str) else json.dumps(args)
    return NS(id=cid, type="function", function=NS(name=name, arguments=raw))


def reply(content=None, calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=calls))])


class FakeClient:
    def __init__(self, script):
        self.script, self.requests = list(script), []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(json.loads(json.dumps(kwargs["messages"])))
        return self.script.pop(0)


@pytest.fixture
def pushes(monkeypatch):
    """Record pushes instead of sending them; mode decides success."""
    sent = []

    def fake_push(message, cfg):
        if cfg.alert_mode is AlertMode.FAIL:
            return tools.notifier.PushResult(False, "simulated push failure (local test mode)")
        sent.append(message)
        return tools.notifier.PushResult(True, "ok")

    monkeypatch.setattr(tools.notifier, "push", fake_push)
    monkeypatch.setattr(tools, "settings", replace(settings, alert_mode=AlertMode.LIVE))
    return sent


def test_case1_profile_answer_without_tools():
    client = FakeClient([reply("I teach CS214, Data Structures.")])
    result = Agent(client, CFG).run_turn("What do you teach?", [], confirmed=False)
    assert result.events == [] and result.model_requests == 1
    assert "CS214" in result.reply


def test_case2_hours_tool_result_returned_with_call_id(pushes):
    client = FakeClient([reply(calls=[call("lookup_hours", {"course": "CS214"}, "abc")]),
                         reply("Tuesday, 10:00–11:00, Room B12.")])
    result = Agent(client, CFG).run_turn("When are CS214 office hours?", [], confirmed=False)
    tool_msg = client.requests[1][-1]
    assert tool_msg["role"] == "tool" and tool_msg["tool_call_id"] == "abc"
    assert json.loads(tool_msg["content"])["office_hours"] == "Tuesday, 10:00–11:00, Room B12"
    assert pushes == []


def test_case4_no_confirmation_blocks_push(pushes):
    client = FakeClient([reply(calls=[call("send_alert", {"course": "CS214", "topic": "lab"})]),
                         reply("Please tick the confirmation box.")])
    result = Agent(client, CFG).run_turn("Tell the lecturer I need CS214 lab help.", [], confirmed=False)
    assert result.events[0].result["status"] == "permission_required"
    assert pushes == []
    assert "not sent" in alert_footer(result.events)


def test_case5_both_tools_exactly_one_push(pushes):
    script = [
        reply(calls=[call("lookup_hours", {"course": "CS214"}, "a"),
                     call("send_alert", {"course": "CS214", "topic": "project"}, "b")]),
        reply(calls=[call("send_alert", {"course": "CS214", "topic": "project"}, "c")]),  # repeat attempt
        reply("Hours: Tuesday 10:00–11:00, B12. Alert sent."),
    ]
    result = Agent(FakeClient(script), CFG).run_turn("hours + alert", [], confirmed=True)
    assert pushes == ["CS214 project"]
    statuses = [e.result["status"] for e in result.events]
    assert statuses == ["found", "success", "blocked"]
    assert alert_footer(result.events).startswith("✅ Alert sent: CS214 · project")


def test_case6_simulated_failure_never_claims_success(pushes, monkeypatch):
    monkeypatch.setattr(tools, "settings", replace(settings, alert_mode=AlertMode.FAIL))
    script = [reply(calls=[call("lookup_hours", {"course": "CS214"}, "a"),
                           call("send_alert", {"course": "CS214", "topic": "project"}, "b")]),
              reply("Hours are Tuesday 10:00–11:00, Room B12. The alert failed.")]
    result = Agent(FakeClient(script), CFG).run_turn("hours + alert", [], confirmed=True)
    assert pushes == []
    assert result.events[1].result["status"] == "failure"
    assert "✅" not in alert_footer(result.events)


def test_unknown_tool_and_bad_json_rejected(pushes):
    script = [reply(calls=[call("delete_db", {}, "x"), call("lookup_hours", "{not json", "y")]),
              reply("done")]
    client = FakeClient(script)
    result = Agent(client, CFG).run_turn("hi", [], confirmed=True)
    assert [e.result["status"] for e in result.events] == ["error", "error"]
    answered = [m["tool_call_id"] for m in client.requests[1] if m["role"] == "tool"]
    assert answered == ["x", "y"]


def test_stops_at_five_requests_and_skips_last_calls(pushes):
    looping = [reply(calls=[call("lookup_hours", {"course": "CS214"}, f"c{i}")]) for i in range(4)]
    looping.append(reply(calls=[call("send_alert", {"course": "CS214", "topic": "lab"}, "last")]))
    client = FakeClient(looping)
    result = Agent(client, CFG).run_turn("loop", [], confirmed=True)
    assert len(client.requests) == 5 and result.model_requests == 5
    assert "limit of 5" in result.reply
    assert pushes == []  # calls from the 5th reply never run
    assert result.history[-1] == {"role": "assistant", "content": result.reply}


def test_history_is_not_mutated_and_sessions_are_separate():
    shared = []
    client = FakeClient([reply("one"), reply("two")])
    agent = Agent(client, CFG)
    a = agent.run_turn("first", shared, confirmed=False)
    b = agent.run_turn("second", shared, confirmed=False)
    assert shared == []
    assert [m["content"] for m in b.history] == ["second", "two"]
    assert len(a.history) == 2


def test_trim_cuts_at_user_messages():
    history = []
    for i in range(5):
        history += [{"role": "user", "content": str(i)},
                    {"role": "assistant", "content": None, "tool_calls": []},
                    {"role": "tool", "content": "{}"}]
    kept = trim(history, 2)
    assert kept[0] == {"role": "user", "content": "3"} and len(kept) == 6


def test_token_usage_summed_over_requests():
    first = reply(calls=[call("lookup_hours", {"course": "CS214"})])
    first.usage = NS(prompt_tokens=100, completion_tokens=10)
    second = reply("Tuesday, 10:00–11:00, Room B12.")
    second.usage = NS(prompt_tokens=150, completion_tokens=20)
    result = Agent(FakeClient([first, second]), CFG).run_turn("hours?", [], False)
    assert (result.input_tokens, result.output_tokens) == (250, 30)
