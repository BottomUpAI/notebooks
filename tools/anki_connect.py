"""Where AnkiConnect is: the one place the tools learn it.

Every tool that talks to Anki sends its request through `request()`. The order:

1. `ANKI_URL`, if set, with `ANKI_API_KEY` as AnkiConnect's key: the primary Anki, an always-on
   headless one that syncs with AnkiWeb.
2. The Anki on this machine (`ANKI_LOCAL_URL`, default http://localhost:8765), with no key.
3. `ANKI_FALLBACK_URL`, if set, with the same key: a remote Anki tried after this machine's.

The settings come from the shell or the private folder's .env (tools/paths.py), never from this
repository. A quick read-only `version` call picks the first that answers, and it is used until it
stops answering (refused, or a proxy saying it's down). A timeout is raised, not retried elsewhere, so
a grade is never sent twice. While not on the first choice, the first is checked again each minute.

A drill session pins its Anki (`pin()`, at each start): every request goes to the one it started on,
for the session's whole life, with no recheck and no fallback. A queue read from one collection and
graded in another loses grades (a card the other doesn't hold yet) or doubles reviews after a sync.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

import claude_client

LOCAL = "http://localhost:8765"
PROBE_TIMEOUT = 15     # seconds, for the read-only check that picks an Anki: longer than lefford's AnkiWeb sync,
                       # which holds AnkiConnect, so a sync doesn't send the drill elsewhere
RECHECK = 60           # seconds between checks for this machine's Anki while on the fallback

_current: tuple[str, str | None] | None = None
_checked = 0.0
_pinned: tuple[str, str | None] | None = None    # the drill session's Anki, see pin()


def _load_env() -> None:
    claude_client.load_dotenv(claude_client.DOTENV)


def endpoints() -> list[tuple[str, str | None]]:
    """(url, key) pairs in the order they are tried."""
    _load_env()
    key = os.environ.get("ANKI_API_KEY") or None
    primary, fallback = os.environ.get("ANKI_URL"), os.environ.get("ANKI_FALLBACK_URL")
    return ([(primary, key)] if primary else []) + [(os.environ.get("ANKI_LOCAL_URL") or LOCAL, None)] + (
        [(fallback, key)] if fallback else [])


def _unreachable(e: BaseException) -> bool:
    """True when the request never reached an Anki: safe to try the next one.
    A timeout is not: the request may have arrived, and a grade must never be sent twice."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code in (404, 502, 503)          # a proxy in front of an Anki that is down
    if not isinstance(e, urllib.error.URLError):  # failed after connecting (a reset reply): it may have arrived
        return False
    reason = getattr(e, "reason", e)
    return isinstance(reason, OSError) and not isinstance(reason, TimeoutError)


def _post(url: str, key: str | None, action: str, params: dict, timeout: float | None) -> dict:
    body = {"action": action, "version": 6, "params": params}
    if key:
        body["key"] = key
    req = urllib.request.Request(url, json.dumps(body).encode())
    kw = {} if timeout is None else {"timeout": timeout}
    with urllib.request.urlopen(req, **kw) as r:
        return json.load(r)


def _answers(url: str, key: str | None) -> bool:
    """A read-only `version` call with a short timeout: is this Anki up, and does it take our key?"""
    try:
        return not _post(url, key, "version", {}, PROBE_TIMEOUT).get("error")
    except (OSError, ValueError):
        return False


def _choose() -> tuple[str, str | None] | None:
    global _checked
    _checked = time.monotonic()
    return next((e for e in endpoints() if _answers(*e)), None)


def pin() -> str:
    """Choose an Anki for a drill session and send every request there until the next pin().
    Returns its URL; raises an OSError (URLError) when none answers."""
    global _pinned, _current
    _pinned = None
    _current = _choose()
    if _current is None:
        raise urllib.error.URLError("no Anki answered: " + ", ".join(u for u, _ in endpoints()))
    _pinned = _current
    return _pinned[0]


def unpin() -> None:
    global _pinned
    _pinned = None


def request(action: str, params: dict | None = None, timeout: float | None = None) -> dict:
    """AnkiConnect's reply ({"result": ..., "error": ...}) from the first Anki that answers, or from the
    pinned one. Raises an OSError (URLError) when none does."""
    global _current
    params = params or {}
    if _pinned:
        try:
            return _post(*_pinned, action, params, timeout)
        except OSError as e:
            if not _unreachable(e):
                raise
            raise urllib.error.URLError(f"the Anki this drill started on stopped answering ({e}); "
                                        "start the drill again once it is back") from e
    if _current and _current != endpoints()[0] and time.monotonic() - _checked > RECHECK:
        _current = None                         # not on the first choice: see whether it is back
    if _current:
        try:
            return _post(*_current, action, params, timeout)
        except OSError as e:
            if not _unreachable(e):
                raise
            _current = None
    _current = _choose()
    if _current is None:
        raise urllib.error.URLError("no Anki answered: " + ", ".join(u for u, _ in endpoints()))
    return _post(*_current, action, params, timeout)


def gateway(timeout: float, prefix: str = ""):
    """A checked call to AnkiConnect: `anki = gateway(30)`, then `anki("findCards", query=...)` returns the
    reply's result, and raises RuntimeError(f"{prefix}{action}: {error}") when Anki answers with an error.
    `timeout` is for each request (a timed-out request is raised, never resent, see `request`)."""
    def anki(action: str, **params):
        reply = request(action, params, timeout=timeout)
        if reply["error"]:
            raise RuntimeError(f"{prefix}{action}: {reply['error']}")
        return reply["result"]
    return anki
