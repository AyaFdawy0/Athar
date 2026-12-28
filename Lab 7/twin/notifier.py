"""Push notifications through Pushover (https://pushover.net)."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from .config import AlertMode, Settings

log = logging.getLogger(__name__)

PUSHOVER_URL = "https://api.pushover.net/1/messages.json"


@dataclass(frozen=True)
class PushResult:
    ok: bool
    detail: str


def push(message: str, cfg: Settings) -> PushResult:
    """Send one push. Never raises: every failure becomes PushResult(ok=False)."""
    if cfg.alert_mode is AlertMode.FAIL:
        return PushResult(False, "simulated push failure (local test mode)")
    if cfg.alert_mode is not AlertMode.LIVE:
        return PushResult(False, "live alerts are disabled on this deployment")
    if not (cfg.pushover_token and cfg.pushover_user):
        return PushResult(False, "push service is not configured")

    try:
        response = httpx.post(
            PUSHOVER_URL,
            data={"token": cfg.pushover_token, "user": cfg.pushover_user, "message": message},
            timeout=10,
        )
        if response.status_code == 200 and response.json().get("status") == 1:
            return PushResult(True, "delivered to the push service")
        log.warning("Pushover rejected the push: HTTP %s", response.status_code)
        return PushResult(False, f"push service returned HTTP {response.status_code}")
    except (httpx.HTTPError, ValueError) as error:
        log.warning("Pushover request failed: %s", error)
        return PushResult(False, "could not reach the push service")
