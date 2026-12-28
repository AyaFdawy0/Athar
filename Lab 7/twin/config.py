"""Settings read once from the environment (.env locally, Space secrets online)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum

from dotenv import load_dotenv

load_dotenv()


class AlertMode(str, Enum):
    """How send_alert delivers a notification."""

    DISABLED = "disabled"  # default: nothing is sent, the tool reports failure
    LIVE = "live"  # real Pushover push (supervised tests only)
    FAIL = "fail"  # local test mode: simulate a push failure


def _float(name: str, default: float) -> float:
    try:Week
        return float(os.getenv(name, default))
    except ValueError:
        return default


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    model: str
    reasoning_effort: str
    max_model_requests: int
    max_history_turns: int
    max_turns_per_session: int
    alert_mode: AlertMode
    pushover_token: str
    pushover_user: str
    input_price_per_1m: float = 0.10
    output_price_per_1m: float = 0.50

    @classmethod
    def from_env(cls) -> "Settings":
        raw_mode = os.getenv("ALERT_MODE", AlertMode.DISABLED.value).strip().lower()
        try:
            mode = AlertMode(raw_mode)
        except ValueError:
            mode = AlertMode.DISABLED
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            model=os.getenv("OPENAI_MODEL", "gpt-6-luna").strip(),
            # gpt-6-luna rejects function tools on Chat Completions unless this is "none".
            # Set REASONING_EFFORT= (empty) for models that do not accept the parameter.
            reasoning_effort=os.getenv("REASONING_EFFORT", "none").strip(),
            # The task caps model requests at five per turn: never allow more.
            max_model_requests=min(max(_int("MAX_MODEL_REQUESTS", 5), 1), 5),
            max_history_turns=_int("MAX_HISTORY_TURNS", 10),
            max_turns_per_session=_int("MAX_TURNS_PER_SESSION", 20),
            alert_mode=mode,
            pushover_token=os.getenv("PUSHOVER_TOKEN", "").strip(),
            pushover_user=os.getenv("PUSHOVER_USER", "").strip(),
            input_price_per_1m=_float("INPUT_PRICE_PER_1M", 0.10),
            output_price_per_1m=_float("OUTPUT_PRICE_PER_1M", 0.50),
        )


settings = Settings.from_env()
