from dataclasses import replace

import pytest

from twin import notifier, tools
from twin.config import AlertMode


def test_lookup_known_course():
    assert tools.lookup_hours("cs 214") == {
        "course": "CS214", "status": "found", "office_hours": "Tuesday, 10:00–11:00, Room B12",
    }


def test_lookup_unknown_course():
    assert tools.lookup_hours("CS999")["status"] == "unknown course"
    assert "office_hours" not in tools.lookup_hours("CS999")


def test_hours_not_in_system_prompt():
    from twin.profile import SYSTEM_PROMPT
    assert "B12" not in SYSTEM_PROMPT and "10:00" not in SYSTEM_PROMPT


@pytest.mark.parametrize("args, error", [
    ({"course": "CS214"}, "missing"),
    ({"course": "CS214", "topic": "exam"}, "must be one of"),
    ({"course": "CS101", "topic": "lab"}, "must be one of"),
    ({"course": "CS214", "topic": "lab", "text": "hi"}, "unexpected"),
    ({"course": 214, "topic": "lab"}, "non-empty string"),
    (["CS214"], "JSON object"),
])
def test_send_alert_validation(args, error):
    assert error in tools.validate_arguments("send_alert", args)


def test_send_alert_sends_only_code_and_topic(monkeypatch):
    sent = []
    monkeypatch.setattr(tools.notifier, "push", lambda msg, cfg: sent.append(msg) or notifier.PushResult(True, "ok"))
    assert tools.send_alert("CS214", "Project")["status"] == "success"
    assert sent == ["CS214 project"]


def test_send_alert_failure_reported(monkeypatch):
    monkeypatch.setattr(tools, "settings", replace(tools.settings, alert_mode=AlertMode.FAIL))
    result = tools.send_alert("CS214", "lab")
    assert result["status"] == "failure" and "simulated" in result["reason"]


def test_push_disabled_by_default():
    cfg = replace(tools.settings, alert_mode=AlertMode.DISABLED)
    assert notifier.push("CS214 lab", cfg).ok is False


def test_live_push_without_credentials_fails():
    cfg = replace(tools.settings, alert_mode=AlertMode.LIVE, pushover_token="", pushover_user="")
    assert notifier.push("CS214 lab", cfg).ok is False
