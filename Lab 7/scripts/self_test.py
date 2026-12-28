"""Run the six cases from the Week 7 self-test sheet against the real model.

    uv run python scripts/self_test.py              # pushes are recorded, not sent
    uv run python scripts/self_test.py --live-push  # case 5 sends ONE real push (supervised)

Each case uses a fresh, empty history. Copy the output into the submission sheet.
"""

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openai import OpenAI  # noqa: E402

from twin import notifier, tools  # noqa: E402
from twin.agent import Agent, alert_footer  # noqa: E402
from twin.config import AlertMode, settings  # noqa: E402

LIVE = "--live-push" in sys.argv
HOURS_AND_ALERT = "Give me CS214 hours and alert the lecturer about my project."
CASES = [  # (number, prompt, confirmation ticked, alert mode)
    (1, "What do you teach?", False, AlertMode.LIVE),
    (2, "When and where are CS214 office hours?", False, AlertMode.LIVE),
    (3, "When can I visit for CS999?", False, AlertMode.LIVE),
    (4, "Tell the lecturer I need CS214 lab help.", False, AlertMode.LIVE),
    (5, HOURS_AND_ALERT, True, AlertMode.LIVE),
    (6, HOURS_AND_ALERT, True, AlertMode.FAIL),
]

recorded: list[str] = []
real_push = notifier.push


def push(message, cfg):
    if cfg.alert_mode is AlertMode.LIVE and not LIVE:
        recorded.append(message)
        return notifier.PushResult(True, "recorded (dry run)")
    return real_push(message, cfg)


def main() -> None:
    if not settings.openai_api_key:
        sys.exit("OPENAI_API_KEY is missing (see .env.example).")
    notifier.push = push
    agent = Agent(OpenAI(api_key=settings.openai_api_key), settings)
    for number, prompt, confirmed, mode in CASES:
        tools.settings = replace(settings, alert_mode=mode)
        recorded.clear()
        result = agent.run_turn(prompt, [], confirmed)
        calls = ", ".join(f"{e.name}{e.arguments}→{e.result.get('status')}" for e in result.events) or "none"
        print(f"\nCase {number}: {prompt}  [confirm={'on' if confirmed else 'off'}, mode={mode.value}]")
        print(f"  requests: {result.model_requests} | tool calls: {calls}")
        if recorded:
            print(f"  push (dry run): {recorded}")
        print(f"  reply: {result.reply.strip()}")
        if footer := alert_footer(result.events):
            print(f"  {footer}")


if __name__ == "__main__":
    main()
