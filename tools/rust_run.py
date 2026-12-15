"""Compile and run a Rust program with rustc: the one place the Rust notebooks (and later the Rust
cards) reach the compiler. Standard library only, no Cargo, no crates.

    result = compile_and_run(source)        # Built: .ok, .errors (first first), .stdout, .stderr
    result = compile_only(source)           # the same, without running the program

Programs are built in a fresh temporary folder outside this repository (edition 2024, debug, so
integer overflow panics). Diagnostics come back with the file's path replaced by `cell`, so the
line numbers read against the cell as typed.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

EDITION = "2024"
COMPILE_TIMEOUT = 30
RUN_TIMEOUT = 10
QUIET = ["-A", "dead_code", "-A", "unused"]   # the lessons are about errors, not warnings


@dataclass
class Diagnostic:
    code: str          # "E0597", or "" (a parse error has none)
    message: str
    rendered: str      # what rustc would print, with `cell` for the file


@dataclass
class Built:
    ok: bool                     # compiled (and, when run, exited 0 within the time limit)
    compiled: bool
    errors: list = field(default_factory=list)
    stdout: str = ""
    stderr: str = ""
    note: str = ""               # a timeout, or no rustc


def rustc() -> str | None:
    """The rustc to use: $RUSTC, then PATH, then ~/.cargo/bin, then Homebrew's rustup."""
    for candidate in (os.environ.get("RUSTC"), shutil.which("rustc"),
                      str(Path.home() / ".cargo" / "bin" / "rustc"), "/opt/homebrew/opt/rustup/bin/rustc"):
        if candidate and Path(candidate).exists():
            return candidate
    return None


def _diagnostics(stderr: str, src: Path) -> list[Diagnostic]:
    out = []
    for line in stderr.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("$message_type") != "diagnostic" or d.get("level") not in ("error", "error: internal compiler error"):
            continue
        if d.get("message", "").startswith("aborting due to"):
            continue
        rendered = (d.get("rendered") or d.get("message", "")).replace(str(src), "cell")
        out.append(Diagnostic((d.get("code") or {}).get("code", ""), d.get("message", ""), rendered.rstrip()))
    return out


def _build(source: str, run: bool) -> Built:
    exe = rustc()
    if exe is None:
        return Built(False, False, note="rustc isn't installed or can't be found (set RUSTC to its path).")
    with tempfile.TemporaryDirectory(prefix="rust-cell-") as tmp:
        src, binary = Path(tmp) / "main.rs", Path(tmp) / "main"
        src.write_text(source)
        try:
            p = subprocess.run([exe, "--edition", EDITION, "--error-format=json", *QUIET, "-o", str(binary), str(src)],
                               capture_output=True, text=True, timeout=COMPILE_TIMEOUT, cwd=tmp)
        except subprocess.TimeoutExpired:
            return Built(False, False, note=f"rustc took longer than {COMPILE_TIMEOUT} s.")
        errors = _diagnostics(p.stderr, src)
        if p.returncode != 0:
            return Built(False, False, errors or [Diagnostic("", "rustc failed", p.stderr.strip())])
        if not run:
            return Built(True, True)
        try:
            r = subprocess.run([str(binary)], capture_output=True, text=True, timeout=RUN_TIMEOUT, cwd=tmp)
        except subprocess.TimeoutExpired:
            return Built(False, True, note=f"The program ran longer than {RUN_TIMEOUT} s.")
        return Built(r.returncode == 0, True, stdout=r.stdout, stderr=r.stderr.replace(str(src), "cell"))


def compile_and_run(source: str) -> Built:
    return _build(source, run=True)


def compile_only(source: str) -> Built:
    return _build(source, run=False)


def first_error(built: Built) -> str:
    """The first error as rustc prints it, or the panic, or the note: what a hint shows."""
    if built.note:
        return built.note
    if built.errors:
        return built.errors[0].rendered
    return built.stderr.strip()
