"""Helpers for tests/test_characterization_add_push.py: synthetic card files in a temporary tree, the
fake AnkiConnect with the note types the adders expect, and a temporary git repository for
push_card_edits (which reads a card file's committed versions with `git show` and `git log`).

Nothing here touches the real card files, the real collection or the private folder: every file is
written under the test's tmp_path, and every Anki request goes to tests/fake_anki.py.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from fake_anki import FakeAnki

CELL_FIELDS = ["Front", "Setup", "Solution", "Tests", "Notes", "Source", "Variants"]
CODE_FIELDS = ["Front", "Setup", "Answer", "Compare", "Notes", "Source", "Variants"]
LEAN_FIELDS = ["Front", "Kind", "Context", "Goal", "Target", "Answer", "After", "Notes", "Source", "Variants"]
MODELS = {"exec-cell-v1": CELL_FIELDS, "exec-python-v1": CODE_FIELDS, "exec-lean-v1": LEAN_FIELDS}
TEMPLATE = [{"Name": "Card 1", "Front": "{{Front}}", "Back": "{{Answer}}"}]


def fake(monkeypatch, *models: str, fields: dict | None = None) -> FakeAnki:
    """A FakeAnki routed in for anki_connect.request, holding the named note types (all three by
    default). Made directly, so the setup is not in `.calls`."""
    f = FakeAnki().install(monkeypatch)
    for name in models or MODELS:
        f.on_createModel(name, list((fields or {}).get(name, MODELS[name])), cardTemplates=TEMPLATE)
    return f


def write(root: Path, rel: str, cards) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cards, indent=1, ensure_ascii=False) + "\n")
    return p


def run(main, argv, capsys) -> tuple[int, str]:
    """A tool's main(argv): its exit code and everything it printed."""
    capsys.readouterr()
    rc = main([str(a) for a in argv])
    return rc, capsys.readouterr().out


def notes(f: FakeAnki) -> list[dict]:
    """Every note in the fake: note type, deck, every field, tags (sorted), suspended."""
    out = []
    for nid, n in sorted(f.notes.items()):
        decks = sorted({f.cards[c]["deck"] for c in n["cards"]})
        out.append({"id": nid, "model": n["model"], "deck": decks[0] if len(decks) == 1 else decks,
                    "fields": dict(n["fields"]), "tags": sorted(n["tags"]),
                    "suspended": all(f.cards[c]["queue"] == -1 for c in n["cards"])})
    return out


def actions(f: FakeAnki) -> list[str]:
    return [a for a, _ in f.calls]


def sent_notes(f: FakeAnki) -> list[dict]:
    """The notes the adder sent in its addNotes call(s), exactly as sent."""
    return [n for a, p in f.calls if a == "addNotes" for n in p["notes"]]


# ---------- git, for push_card_edits ----------

GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_AUTHOR_DATE": "2026-12-01T00:00:00Z",
           "GIT_COMMITTER_DATE": "2026-12-01T00:00:00Z"}


def git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                       env={**os.environ, **GIT_ENV}, check=True)
    return r.stdout.strip()


def repo(root: Path, monkeypatch) -> Path:
    """A fresh git repository at root, with git's global and system config kept out (for the tool's
    own git calls too)."""
    for k, v in GIT_ENV.items():
        monkeypatch.setenv(k, v)
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "commit.gpgsign", "false")
    return root


def commit(root: Path, msg: str = "cards") -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", msg)
    return git(root, "rev-parse", "HEAD")
