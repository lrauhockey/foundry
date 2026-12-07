"""Settings for the web chat. The key comes from .env in the foundry folder."""
import os
from pathlib import Path

try:
    from dotenv import dotenv_values
except ImportError:  # the rest of the page needs nothing outside the standard library
    dotenv_values = None

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def api_key():
    """Read on each question, so a key added to .env needs no restart."""
    values = dotenv_values(ENV_FILE) if dotenv_values else {}
    return values.get("CLAUDE_API_KEY") or os.environ.get("CLAUDE_API_KEY", "")
