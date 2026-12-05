"""The API key for Claude calls made from the tools (the `??` explainer).

The key comes from the shell or the private folder's .env (tools/paths.py); the shell wins.
"""

from __future__ import annotations

import os
from pathlib import Path

import paths

DOTENV = paths.env_file()   # the private folder's, never a public repository's (tools/paths.py)


class GraderError(Exception):
    pass


def load_dotenv(path: Path = DOTENV) -> None:
    """Fill environment variables from a .env file, never overriding the shell."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        os.environ.setdefault(key, value.strip().strip("'\""))


def has_key() -> bool:
    """True if an API credential is in the environment or the private folder's .env."""
    load_dotenv(DOTENV)
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
