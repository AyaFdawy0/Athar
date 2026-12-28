"""Entry point (Hugging Face Spaces runs app.py)."""

import logging

from twin.theme import CSS, THEME
from twin.ui import build_demo

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
for noisy in ("httpx", "httpx2"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

demo = build_demo()

if __name__ == "__main__":
    # Gradio 6 takes the theme and CSS at launch time.
    demo.launch(theme=THEME, css=CSS)
