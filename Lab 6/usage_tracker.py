"""Track API token usage and estimated cost.

Totals are kept in memory for the running server, and every request is also
appended to data/usage_log.csv so usage survives a restart (file handling).
"""
import csv
import os
import threading
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
USAGE_LOG = BASE_DIR / "data" / "usage_log.csv"
LOG_COLUMNS = ["timestamp", "kind", "model", "input_tokens", "output_tokens",
               "embedding_tokens", "input_cost", "output_cost", "embedding_cost",
               "total_cost", "description"]

INPUT_PRICE_PER_1M = float(os.getenv("INPUT_PRICE_PER_1M", "0.10"))
OUTPUT_PRICE_PER_1M = float(os.getenv("OUTPUT_PRICE_PER_1M", "0.50"))
EMBEDDING_PRICE_PER_1M = float(os.getenv("EMBEDDING_PRICE_PER_1M", "0.02"))


def token_cost(tokens, price_per_million):
    """Cost = (tokens / 1,000,000) x price per million tokens."""
    return (tokens / 1_000_000) * price_per_million


def estimate(input_tokens=0, output_tokens=0, embedding_tokens=0):
    input_cost = token_cost(input_tokens, INPUT_PRICE_PER_1M)
    output_cost = token_cost(output_tokens, OUTPUT_PRICE_PER_1M)
    embedding_cost = token_cost(embedding_tokens, EMBEDDING_PRICE_PER_1M)
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "embedding_tokens": embedding_tokens,
        "total_tokens": input_tokens + output_tokens + embedding_tokens,
        "input_cost": input_cost,
        "output_cost": output_cost,
        "embedding_cost": embedding_cost,
        "total_cost": input_cost + output_cost + embedding_cost,
    }


class UsageTracker:
    def __init__(self, log_path=USAGE_LOG, keep=50):
        self.log_path = Path(log_path)
        self.keep = keep
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        with getattr(self, "lock", threading.Lock()):
            self.totals = estimate()
            self.requests = 0
            self.history = []

    def record(self, kind, model, input_tokens=0, output_tokens=0,
               embedding_tokens=0, description=""):
        entry = estimate(input_tokens, output_tokens, embedding_tokens)
        entry.update({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "kind": kind,
            "model": model,
            "description": description[:120],
        })
        with self.lock:
            for key in ("input_tokens", "output_tokens", "embedding_tokens", "total_tokens",
                        "input_cost", "output_cost", "embedding_cost", "total_cost"):
                self.totals[key] += entry[key]
            self.requests += 1
            self.history.insert(0, entry)
            del self.history[self.keep:]
        self._append_to_log(entry)
        return entry

    def _append_to_log(self, entry):
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            new_file = not self.log_path.exists()
            with self.log_path.open("a", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=LOG_COLUMNS, extrasaction="ignore")
                if new_file:
                    writer.writeheader()
                writer.writerow(entry)
        except OSError:
            pass  # logging must never break a user request

    def snapshot(self):
        with self.lock:
            return {
                "totals": dict(self.totals),
                "requests": self.requests,
                "history": list(self.history),
                "prices_per_1m": {
                    "input": INPUT_PRICE_PER_1M,
                    "output": OUTPUT_PRICE_PER_1M,
                    "embedding": EMBEDDING_PRICE_PER_1M,
                },
            }
