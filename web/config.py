"""Settings for the web page, from .env in the foundry folder."""
import os
from pathlib import Path

try:
    from dotenv import dotenv_values
except ImportError:  # the rest of the page needs nothing outside the standard library
    dotenv_values = None

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def setting(name):
    values = dotenv_values(ENV_FILE) if dotenv_values else {}
    return values.get(name) or os.environ.get(name, "")


def api_key():
    """Read on each question, so a key added to .env needs no restart."""
    return setting("CLAUDE_API_KEY")


def tailnet():
    """(host, sign-in) allowed through `tailscale serve`, or None. Both are needed."""
    host, user = setting("FOUNDRY_WEB_HOST").lower(), setting("FOUNDRY_WEB_USER").lower()
    return (host, user) if host and user else None
