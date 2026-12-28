"""The child process of tests/sameness.py: one phase of the sameness proof, on one tree.

Started by tests/sameness.py as

    python -P tests/sameness_support/runner.py --tree T --out O --phase N --seed S

with TZ=UTC and PYTHONHASHSEED=0 in its environment and the private folder pointed inside O.
It imports the code of the tree T (T/tools and T first on sys.path), never the harness's own
tree, apart from the fake AnkiConnect (tests/fake_anki.py beside this folder), which is the
harness's. Before anything of T is imported it makes the process deterministic: a fake clock
(time.time, time.monotonic, datetime.now, date.today), uuid4 from a counter, a fixed host name,
random.Random() and the global random seeded, no network, `git` asked about T answering
"not a repository" (logged), so the old and the new tree are run the same way whatever their git
state, numpy and torch imported up front and wall-clock alarms (code_checks' time limits) ringing
SLACK times later, so a busy machine never decides a check. Everything written goes under O; the transcripts have T, O and the Python prefix replaced
by <TREE>, <OUT> and <PY>, and memory addresses by 0x?, so two runs into two folders compare.

It prints one line at the end: the phase, and how many files it wrote.
"""

from __future__ import annotations

# Standard modules that capture a clock or a random source at import are imported first, so
# what they capture is the real one (subprocess's and threading's timeouts stay real).
import argparse
import builtins
import contextlib
import datetime as _dt
import hashlib
import importlib
import importlib.util
import io
import json
import os
import random
import re
import runpy
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading  # noqa: F401
import time
import traceback
import uuid
from pathlib import Path

KEYS = ("code", "lean", "dsa", "ml", "shader", "rust", "math")   # drill_core.kind() keys: the public interface
CODE_FIELDS = ["Front", "Setup", "Answer", "Compare", "Notes", "Source", "Variants"]   # exec-python-v1 as in Anki
ML_SUBJECTS = ("cnns", "optimization", "linear-algebra", "tensors", "rays")   # cell files here go to Boot Camp::ML
GRAPHICS_CODE = ("shaders",)                                                   # one-line files here go to Boot Camp::Graphics
DAY = 86400
START = 0.0           # the seed's clock: 08:00 UTC on --start (main sets it)
STEP = 17           # seconds the fake clock moves per line typed or cell submitted
WEEK = 7
STOP_DAYS = {2: "before", 5: "after"}   # the day's Stop: KeyboardInterrupt in answerCards, before or after it lands
STOP_AT = 3                             # on that sitting's third answerCards
EDIT_FILES = ("arrays/cards01-exercises.json", "tensors/cards01.json", "cnns/cards01.json")

A: argparse.Namespace
TREE: Path
OUT: Path
SCRATCH: Path
FAKE = None
GIT_CALLS: list = []
VERDICTS: list = []


# ---------------------------------------------------------------- determinism


class Clock:
    """Until the fake Anki exists, the clock is START; then it is the fake's."""
    def __call__(self) -> float:
        return FAKE.now if FAKE is not None else START


CLOCK = Clock()
_RealDateTime = _dt.datetime


class FakeDateTime(_RealDateTime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(CLOCK(), tz)

    @classmethod
    def today(cls):
        return cls.fromtimestamp(CLOCK())

    @classmethod
    def utcnow(cls):
        return cls.fromtimestamp(CLOCK(), _dt.timezone.utc).replace(tzinfo=None)


class FakeDate(_dt.date):
    @classmethod
    def today(cls):
        return _RealDateTime.fromtimestamp(CLOCK()).date()


_RealRandom = random.Random


class DetRandom(_RealRandom):
    """random.Random() with no seed takes the next of a fixed sequence of seeds."""
    _n = 0

    @classmethod
    def _next(cls) -> int:
        cls._n += 1
        return 0x5A3E0000 + cls._n

    def __init__(self, x=None):
        super().__init__(DetRandom._next() if x is None else x)

    def seed(self, a=None, version=2):
        super().seed(DetRandom._next() if a is None else a, version)


_uuid_n = 0


def _uuid4():
    global _uuid_n
    _uuid_n += 1
    return uuid.UUID(bytes=hashlib.sha256(f"sameness-{_uuid_n}".encode()).digest()[:16], version=4)


def _no_network(self, *args, **kwargs):
    raise OSError("network is off in the sameness harness")


_real_run = subprocess.run


def _git_guard(args, *rest, **kw):
    """`git` run inside the tree answers "not a repository", and is logged: the old checkout and a
    copy of the tree (no .git) are then read the same way. git elsewhere (the day-3 edit repo) runs."""
    cmd = list(args) if isinstance(args, (list, tuple)) else [args]
    if cmd and os.path.basename(str(cmd[0])) == "git":
        cwd = Path(kw.get("cwd") or os.getcwd()).resolve()
        if cwd == TREE or TREE in cwd.parents:
            GIT_CALLS.append({"args": [str(x) for x in cmd[1:]], "cwd": cwd.relative_to(TREE).as_posix()})
            text = kw.get("text") or kw.get("universal_newlines") or kw.get("encoding")
            err = "fatal: not a git repository (sameness harness)\n"
            return subprocess.CompletedProcess(cmd, 128, "" if text else b"", err if text else err.encode())
    return _real_run(args, *rest, **kw)


def install_determinism(seed: int) -> None:
    time.time = CLOCK
    time.monotonic = CLOCK
    _dt.datetime = FakeDateTime
    _dt.date = FakeDate
    random.Random = DetRandom
    random.seed(seed)
    tempfile._Random = DetRandom          # temporary names: a fixed sequence too
    tempfile._name_sequence = None
    uuid.uuid4 = _uuid4
    socket.gethostname = lambda: "sameness-host"
    socket.socket.connect = _no_network
    socket.socket.connect_ex = _no_network
    subprocess.run = _git_guard
    signal.setitimer = _slack_timer


_real_setitimer = signal.setitimer
SLACK = 10          # real-time limits (code_checks' per-case alarms) are this many times longer


def _slack_timer(which, seconds, interval=0.0):
    """A wall-clock time limit fires late enough that a busy machine never decides a check: the
    limit a message names is unchanged, only when the alarm rings."""
    if which == signal.ITIMER_REAL and seconds:
        seconds *= SLACK
    return _real_setitimer(which, seconds, interval)


# ---------------------------------------------------------------- output


def norm(text: str) -> str:
    for path, name in ((str(SCRATCH), "<SCRATCH>"), (str(OUT), "<OUT>"), (str(TREE), "<TREE>"),
                       (sys.prefix, "<PY>"), (sys.base_prefix, "<PY>"), (str(Path.home()), "<HOME>")):
        if path:
            text = text.replace(path, name)
    return re.sub(r"0x[0-9a-fA-F]{6,}", "0x?", text)


def write(rel: str, text: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(norm(text))


def write_json(rel: str, obj) -> None:
    write(rel, json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n")


def snapshot(rel: str) -> None:
    write_json(rel, FAKE.snapshot())


class Wire:
    """The fake's requests, as JSON lines, with a marker line where each segment starts."""
    def __init__(self, rel: str):
        self.rel, self.lines = rel, []

    def mark(self, name: str) -> None:
        self.flush()
        self.lines.append(json.dumps({"segment": name}))

    def flush(self) -> None:
        for action, params in FAKE.calls:
            self.lines.append(json.dumps({"action": action, "params": params}, sort_keys=True, ensure_ascii=False))
        FAKE.calls.clear()
        if GIT_CALLS:
            self.lines += [json.dumps({"git": g}, sort_keys=True) for g in GIT_CALLS]
            GIT_CALLS.clear()

    def save(self) -> None:
        self.flush()
        if FAKE.unsupported:
            self.lines += [json.dumps({"unsupported": u}) for u in FAKE.unsupported]
            FAKE.unsupported.clear()
        write(self.rel, "\n".join(self.lines) + "\n")


class Transcript:
    """What he would see, segment by segment: stdout as printed, then stderr if any."""
    def __init__(self, rel: str, wire: Wire):
        self.rel, self.wire, self.parts = rel, wire, []

    @contextlib.contextmanager
    def segment(self, name: str):
        out, err = io.StringIO(), io.StringIO()
        self.wire.mark(name)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    yield
                except Exception as e:      # a harness-level failure in one segment is a line, not a crash
                    print(f"»» [harness] {name} raised {type(e).__name__}: {e}")
                    tb = traceback.extract_tb(e.__traceback__)
                    where = [f"{Path(f.filename).name}:{f.name}" for f in tb[-4:]]   # names, not line numbers
                    print(f"»» [harness] at {' < '.join(reversed(where))}")
        finally:
            self.parts.append(f"══════ {name}\n{out.getvalue()}"
                              + (f"────── stderr\n{err.getvalue()}" if err.getvalue() else ""))
            self.wire.flush()

    def save(self) -> None:
        write(self.rel, "".join(self.parts))


def say(text: str) -> None:
    """A harness line in a transcript: what was typed or done, as distinct from what the tools printed."""
    print(f"»» {text}")


# ---------------------------------------------------------------- the tree


def load_tree() -> None:
    global FAKE
    for name in ("numpy", "torch", "einops", "matplotlib.pyplot"):
        try:        # imported once up front, so no import runs inside a card's time limit
            importlib.import_module(name)
        except ImportError:
            pass
    sys.path[:0] = [str(TREE / "tools"), str(TREE)]
    spec = importlib.util.spec_from_file_location("fake_anki", Path(A.harness) / "fake_anki.py")
    fake_anki = importlib.util.module_from_spec(spec)
    sys.modules["fake_anki"] = fake_anki
    spec.loader.exec_module(fake_anki)            # imports the tree's anki_connect
    FAKE = fake_anki.FakeAnki(START)
    import anki_connect
    anki_connect.request = FAKE.request
    anki_connect.pin = lambda: "fake://anki"
    anki_connect._load_env = lambda: None          # as tests/conftest.py: no .env is read
    for name in ("_current", "_pinned"):
        setattr(anki_connect, name, None)

    import explainer
    def complete(system, messages, *, client=None, model=None):
        """The `??` explainer's one Claude call, stubbed: a fixed text that depends on what it was told."""
        told = hashlib.sha256(json.dumps([system, messages], ensure_ascii=False).encode()).hexdigest()[:12]
        last = messages[-1]["content"].splitlines()
        return (f"(Stub explanation {told}, round {len(messages) // 2 + 1}.) "
                f"It was told {len(messages)} message(s); the last opens: {last[0][:60] if last else ''}")
    explainer.complete = complete

    import lean_check
    def goal_text(context, goal, after, world=""):
        """Lean isn't installed here: the goal as the harness prints it (stands in for Lean's)."""
        hyps = "\n".join(line.strip() for line in (context or "").splitlines() if line.strip())
        return (hyps + "\n" if hyps else "") + "⊢ " + " ".join((goal or "").split())
    lean_check.goal_text = goal_text
    wrap_kinds()


# ---------------------------------------------------------------- watching the kinds


class Observer:
    inside_present = inside_check = False
    serial = 0
    kind = None
    card = None
    shown = None
    segment = ""


OBS = Observer()


def wrap_kinds() -> None:
    """Wrap each kind class's present and check (class level, so both front ends' instances are
    seen): the harness learns what is on screen, and records every verdict. A check or a present
    that raises anything but BrokenCard is recorded as an exception line and turned into an
    undecided verdict or a BrokenCard, so one bad card never ends the run."""
    import drill_core
    for key in KEYS:
        try:
            cls = type(drill_core.kind(key))
        except Exception as e:
            print(f"»» [harness] kind {key!r} can't be made: {type(e).__name__}: {e}", file=sys.stderr)
            continue
        for name, maker in (("present", _wrap_present), ("check", _wrap_check)):
            have = getattr(cls, name)
            if getattr(have, "_sameness", False):
                continue
            wrapped = maker(have)
            wrapped._sameness = True
            setattr(cls, name, wrapped)


def _wrap_present(orig):
    def present(self, card, rng):
        import drill_core
        if OBS.inside_present:            # a kind's present calling its base class's: the outer call records
            return orig(self, card, rng)
        OBS.inside_present = True
        try:
            shown = orig(self, card, rng)
        except drill_core.BrokenCard as e:
            VERDICTS.append({"segment": OBS.segment, "kind": self.key, "card": card.card_id, "state": "broken",
                             "message": norm(str(e))[:400]})
            raise
        except Exception as e:
            VERDICTS.append({"segment": OBS.segment, "kind": self.key, "card": card.card_id, "state": "exception",
                             "where": "present", "message": norm(f"{type(e).__name__}: {e}")[:400]})
            raise drill_core.BrokenCard(f"[harness] present raised {type(e).__name__}: {e}") from None
        finally:
            OBS.inside_present = False
        OBS.serial += 1
        OBS.kind, OBS.card, OBS.shown = self, card, shown
        return shown
    return present


def _wrap_check(orig):
    def check(self, card, answer):
        import drill_core
        if OBS.inside_check:              # as in present: only the outermost call is recorded
            return orig(self, card, answer)
        OBS.inside_check = True
        try:
            v = orig(self, card, answer)
        except Exception as e:
            VERDICTS.append({"segment": OBS.segment, "kind": self.key, "card": card.card_id,
                             "variant": getattr(card, "variant", None), "state": "exception", "where": "check",
                             "message": norm(f"{type(e).__name__}: {e}")[:400]})
            return drill_core.Verdict("undecided", f"[harness] check raised {type(e).__name__}: {e}")
        finally:
            OBS.inside_check = False
        VERDICTS.append({"segment": OBS.segment, "kind": self.key, "card": card.card_id,
                         "variant": getattr(card, "variant", None), "state": v.state,
                         "message": norm(str(v.message))[:400], "matched": v.matched,
                         "answer": hashlib.sha256(answer.encode()).hexdigest()[:10]})
        return v
    return check


# ---------------------------------------------------------------- answers and the policy


DEF = re.compile(r"^(?:def|class)\s+(\w+)", re.M)


def reference(kind, shown) -> str:
    return kind.answer_text(shown)


def wrong(kind, shown) -> str:
    """An answer that runs and is wrong, for each kind."""
    ref = reference(kind, shown)
    if kind.key in ("dsa", "ml"):
        names = DEF.findall(ref)
        return ref + (f"\n\n{names[-1]} = lambda *args, **kwargs: None\n" if names
                      else "\nraise ValueError('a wrong answer (harness)')\n")
    return {"code": "None", "math": "0", "lean": "rfl", "rust": "fn harness_wrong() -> i32 { 0 }",
            "shader": "fn shade(pos: vec2f) -> vec3f { return vec3f(0.0); }"}.get(kind.key, "None")


def typo(kind, shown) -> str:
    return {"code": "(", "rust": "fn (", "lean": "rw [", "shader": "fn ("}.get(kind.key, "def (")


class Policy:
    """Per card: pass ~70%, wrong then pass ~15%, give up ~5%, skip ~5%, explain ~2%, a typo ~2%."""
    CUTS = ((0.70, "pass"), (0.85, "wrong"), (0.90, "giveup"), (0.95, "skip"), (0.97, "explain"), (0.99, "typo"))

    def __init__(self, rng=None):
        self.rng = rng            # None: always pass with the reference (phase 2)

    def choose(self) -> str:
        if self.rng is None:
            return "pass"
        r = self.rng.random()
        return next((what for cut, what in self.CUTS if r < cut), "pass")


def cell_plan(what: str, kind, shown) -> list[str]:
    ref = reference(kind, shown)
    return {"pass": [ref], "wrong": [wrong(kind, shown), ref], "giveup": ["give_up()", ref], "skip": ["skip()"],
            "explain": ["eli5()", ref], "typo": [typo(kind, shown), ref]}[what]


def terminal_plan(what: str, kind, shown) -> list[str]:
    def lines(text):      # a multi-line answer is typed a line at a time and ended by "."
        return text.split("\n") + ["."] if kind.is_multiline(shown) else [text]
    ref = reference(kind, shown)
    return {"pass": lines(ref), "wrong": lines(wrong(kind, shown)) + lines(ref), "giveup": ["?"] + lines(ref),
            "skip": ["s"], "explain": ["??"] + lines(ref), "typo": lines(typo(kind, shown)) + lines(ref)}[what]


class Reader:
    """builtins.input for the terminal drill: the plan for the card on screen, a line at a time,
    echoed as a terminal shows it. The "Enter when you're ready" pause is answered with Enter."""
    def __init__(self, policy: Policy):
        self.policy, self.serial, self.queue, self.count = policy, None, [], 0

    def __call__(self, prompt: str = "") -> str:
        if "ready to answer from memory" in prompt:
            typed = ""
        else:
            if OBS.serial != self.serial:
                self.serial, self.count = OBS.serial, 0
                what = self.policy.choose()
                self.queue = terminal_plan(what, OBS.kind, OBS.shown)
                print(f"»» plan: {what}")
            self.count += 1
            typed = self.queue.pop(0) if self.queue else ("s" if self.count < 40 else "q")
        FAKE.advance(STEP)
        print(f"{prompt}{typed}")
        return typed


def drive_cell(policy: Policy, budget: int = 5000) -> str:
    """Answer the cell drill's cards with %%submit cells until its queue is done. "stopped" on a Stop."""
    import cell_cards
    serial, plan, tries = None, [], 0
    while cell_cards.SESSION.review is not None and budget > 0:
        budget -= 1
        r = cell_cards.SESSION.review
        if OBS.serial != serial:
            serial, tries = OBS.serial, 0
            what = policy.choose()
            plan = cell_plan(what, r.kind, r.shown)
            say(f"plan: {what}")
        tries += 1
        if plan:
            text = plan.pop(0)
        elif tries > 8 or r.owed:
            text = "finish()"
        else:
            text = "skip()" if r.pending is None else "next_card()"
        print("»» %%submit\n" + "\n".join("»»   " + line for line in text.split("\n")))
        FAKE.advance(STEP)
        try:
            cell_cards.submit_cell(text)
        except KeyboardInterrupt:
            say("Stop (KeyboardInterrupt) during that cell")
            return "stopped"
    return "done"


# ---------------------------------------------------------------- phase 1: the seed


def card_files() -> list[str]:
    try:
        import card_drift
        files = card_drift.card_files(TREE)
    except (ImportError, AttributeError):     # compatibility: the same walk, by hand
        files = sorted(TREE.glob("*/cards*.json")) + sorted(TREE.glob("cards/*/*.json"))
    return [Path(f).resolve().relative_to(TREE).as_posix() for f in files]


def file_kind(rel: str, cards: list) -> str:
    import push_card_edits
    return push_card_edits.kind(rel, cards[0]) if cards else "empty"


ADDER = {"code": "add_code_cards", "cell": "add_cell_cards", "lean": "add_lean_cards", "shader": "add_shader_cards",
         "rust": "add_rust_cards", "math": "add_math_cards"}


def deck_args(rel: str, kind: str) -> list[str]:
    top = rel.split("/")[0]
    if kind == "cell" and top in ML_SUBJECTS:
        return ["--deck", "Boot Camp::ML"]
    if kind == "code" and top in GRAPHICS_CODE:
        return ["--deck", "Boot Camp::Graphics"]
    return []


@contextlib.contextmanager
def patched(pairs):
    """Set module attributes for a while: [(module, name, value)]."""
    old = [(m, n, getattr(m, n)) for m, n, _ in pairs]
    try:
        for m, n, v in pairs:
            setattr(m, n, v)
        yield
    finally:
        for m, n, v in old:
            setattr(m, n, v)


def validation_stubs(kind: str):
    """What this machine can't run, for an adder's main: its reference check, stubbed to pass."""
    if kind == "lean":
        import lean_cards
        return [(lean_cards, "validate", lambda drafts: [])], "lean isn't installed: validation stubbed"
    if kind == "shader":
        import shader_cards
        return ([(shader_cards, "_gpu_problem", lambda: ""), (shader_cards, "problems", lambda drafts: [])],
                "no wgpu here: rendering stubbed")
    if kind == "rust":
        import rust_cards
        import rust_run
        return ([(rust_run, "rustc", lambda: "rustc"), (rust_cards, "reference_problem", lambda d: "")],
                "rustc missing: validation stubbed")
    return None, ""


def builder_add(rel: str, kind: str, cards: list, deck: list[str]) -> str:
    """The last resort for a file its adder refuses (an unseeded setup, no nb, a module not installed
    here): the fields its adder would write (push_card_edits.fields, which asks the adders) and the
    adder's tag rule, added through exec_cards.add_notes as the adders add."""
    import cell_cards
    import exec_cards
    import lean_cards
    import push_card_edits
    kind_tag = {"code": exec_cards.TAG, "cell": cell_cards.CELL_TAG, "lean": lean_cards.LEAN_TAG,
                "shader": "exec::wgsl", "rust": "exec::rust", "math": "exec::math"}[kind]
    model = {"code": exec_cards.MODEL, "lean": lean_cards.LEAN_MODEL}.get(kind, cell_cards.CELL_MODEL)
    default = {"code": "Boot Camp::Tensors", "cell": cell_cards.CELL_DECK, "lean": lean_cards.LEAN_DECK,
               "shader": "Boot Camp::Graphics", "rust": "Boot Camp::Rust", "math": "Boot Camp::Math"}[kind]
    name = deck[1] if deck else default
    notes = []
    for c in cards:
        tags = set(push_card_edits.tags(c)) | {kind_tag}
        if kind in ("code", "lean"):
            tags -= {t for t in tags if t.startswith("ex::") and t not in c.get("tags", [])}
        notes.append({"deckName": name, "modelName": model, "fields": push_card_edits.fields(rel, c),
                      "tags": sorted(tags)})
    exec_cards.anki("createDeck", deck=name)
    ids = exec_cards.add_notes(notes)
    print(f"[harness builder] Added {sum(1 for i in ids if i)} of {len(cards)} cards to {name}.")
    return f"builder ({sum(1 for i in ids if i)} of {len(cards)})"


def run_main(module: str, argv: list[str]) -> int:
    mod = importlib.import_module(module)
    try:
        rc = mod.main(argv)
    except SystemExit as e:
        rc = e.code
    return rc


def seed(wire: Wire, record: bool = True) -> None:
    t = Transcript("1-seed/models.txt", wire)
    with t.segment("models"):
        FAKE.on_createModel("exec-python-v1", CODE_FIELDS, cardTemplates=[
            {"Name": "Card 1", "Front": "{{Front}}", "Back": "{{FrontSide}}<hr id=answer>{{Answer}}"}],
            css=".card { font-family: monospace; }")
        say("created exec-python-v1 (harness; no tool makes it)")
        for script in ("make_cell_model.py", "make_lean_model.py"):
            say(f"run tools/{script}")
            runpy.run_path(str(TREE / "tools" / script), run_name="__main__")
    files = card_files()
    dry = Transcript("1-seed/dry-run.txt", wire)
    add = Transcript("1-seed/add.txt", wire)
    table, counts = [], {}
    loaded = {rel: json.loads((TREE / rel).read_text()) for rel in files}
    for rel in files:
        kind = file_kind(rel, loaded[rel])
        with dry.segment(rel):
            if kind not in ADDER:
                say(f"no adder for kind {kind}")
                continue
            rc = run_main(ADDER[kind], [rel, *deck_args(rel, kind), "--dry-run"])
            say(f"exit {rc}")
    for rel in files:
        kind, cards = file_kind(rel, loaded[rel]), loaded[rel]
        deck = deck_args(rel, kind)
        how = ""
        with add.segment(rel):
            if kind not in ADDER:
                say(f"no adder for kind {kind}")
                continue
            before = len(FAKE.notes)
            rc = run_main(ADDER[kind], [rel, *deck])
            say(f"exit {rc}")
            how = f"{ADDER[kind]}.main"
            if len(FAKE.notes) == before and cards:
                stubs, why = validation_stubs(kind)
                if stubs:
                    say(f"again with {why}")
                    with patched(stubs):
                        rc = run_main(ADDER[kind], [rel, *deck])
                    say(f"exit {rc}")
                    how = f"{ADDER[kind]}.main, {why}"
            if len(FAKE.notes) == before and cards:
                say("the adder added nothing: the harness's builder adds the file")
                how = builder_add(rel, kind, cards, deck) + f" after {how} refused (exit {rc})"
            counts[kind] = counts.get(kind, 0) + len(FAKE.notes) - before
        table.append(f"{rel}\t{kind}\t{len(cards)} cards\t{len(FAKE.notes) - before} notes\t{how}")
    if record:
        dry.save()
        add.save()
        t.save()
        write("1-seed/add-paths.txt", "file\tkind\tcards\tnotes added\thow\n" + "\n".join(table) + "\n")
        write_json("1-seed/notes-by-kind.json", counts)
        snapshot("1-seed/snapshot.json")


def fresh_from_seed() -> None:
    FAKE.load(json.loads((OUT / "1-seed" / "snapshot.json").read_text()))
    FAKE.calls.clear()


# ---------------------------------------------------------------- phase 2: every card once


def all_due() -> None:
    """The seed, with every card in review and due today: the kinds' own due() then returns all of
    them, with no hold and no work-in-progress limit in the way."""
    fresh_from_seed()
    for c in FAKE.cards.values():
        c.update(type=2, queue=2, ivl=1, due=FAKE.today(), factor=2500, reps=1)


def phase2() -> None:
    import cell_cards
    import drill_core
    import exec_cards
    wire = Wire("2-cards/wire.jsonl")
    coverage = {}
    for front in ("notebook", "terminal"):
        t = Transcript(f"2-cards/{front}.txt", wire)
        for key in KEYS:
            all_due()
            random.seed(A.seed)
            OBS.segment = f"{front}-{key}"
            before = len(VERDICTS)
            with t.segment(f"{front} {key}"):
                kind = drill_core.kind(key)
                why = kind.unavailable()
                if front == "notebook":
                    cell_cards.SESSION = cell_cards.Session([])
                    cell_cards.start(kinds=[key])
                    if not why:
                        drive_cell(Policy())
                else:
                    cards = kind.due(0)
                    if why:
                        say(f"{key}: unavailable here: {why} ({len(cards)} due cards not shown)")
                    else:
                        builtins.input = Reader(Policy())
                        tally = {3: 0, 2: 0, 1: 0}
                        quit_ = exec_cards.input_round(kind, cards, False, tally, read=builtins.input,
                                                       rng=random.Random(A.seed))
                        say(f"input_round returned {quit_}; tally {tally}")
            seen = VERDICTS[before:]
            coverage[f"{front} {key}"] = {
                "cards checked": len({v["card"] for v in seen if v["state"] not in ("broken", "exception")}),
                "passed": len({v["card"] for v in seen if v["state"] == "passed"}),
                "failed": len({v["card"] for v in seen if v["state"] == "failed"}),
                "broken": len({v["card"] for v in seen if v["state"] == "broken"}),
                "undecided": len({v["card"] for v in seen if v["state"] == "undecided"}),
                "typo": len({v["card"] for v in seen if v["state"] == "typo"}),
                "exceptions": sum(1 for v in seen if v["state"] == "exception"),
                "unavailable": why,
            }
        t.save()
        snapshot(f"2-cards/snapshot-{front}-last-kind.json")
    wire.save()
    write("2-cards/verdicts.jsonl", "".join(json.dumps(v, sort_keys=True, ensure_ascii=False) + "\n" for v in VERDICTS))
    write_json("2-cards/coverage.json", coverage)
    save_private("2-cards/private")


# ---------------------------------------------------------------- phase 3: the recorded week


def private_root() -> Path:
    import paths
    return paths.day_file_root()


def day_path(day) -> Path:
    return private_root() / f"{day.year}" / f"{day.month:02d}" / f"{day.day:02d}.md"


def day_text(day, rng) -> tuple[str, dict]:
    n = {"Tensors": rng.randint(3, 6), "DSA": rng.randint(2, 5), "ML": rng.randint(2, 4), "Lean": rng.randint(1, 2),
         "Shaders": rng.randint(1, 2), "Rust": rng.randint(1, 2), "Math": rng.randint(0, 1)}
    first = sorted(TREE.glob("arrays/[0-9][0-9]-*.ipynb"))
    item = f"- [ ] Arrays: `{first[0].relative_to(TREE).as_posix()}`\n" if first else ""
    lines = [f"# {day.isoformat()}", "", "## Givens", "", "- [ ] Anki review:"]
    lines += [f"  - [ ] {label}: {rng.randint(0, 9)} + {k}" for label, k in n.items()]
    return "\n".join(lines) + "\n" + item + "\n## Deep\n\n## Medium\n\n## Light\n", n


def save_private(rel: str) -> None:
    root = private_root()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            write(f"{rel}/{p.relative_to(root).as_posix()}", p.read_text())


def stop_hook(mode: str):
    """The day's Stop: the STOP_AT-th answerCards of the sitting raises KeyboardInterrupt, before
    the grade lands ("before") or after it has ("after"), as Stop pressed while Anki hung."""
    orig = FAKE.on_answerCards
    count = {"n": 0}

    def on_answerCards(answers):
        count["n"] += 1
        if count["n"] == STOP_AT:
            if mode == "after":
                orig(answers)
            print(f"»» [harness] Stop pressed during answerCards ({mode} it landed)")
            raise KeyboardInterrupt
        return orig(answers)
    return on_answerCards


def evening(t: Transcript, d: int, day) -> None:
    import card_drift
    import card_load
    import cell_cards
    import schedule
    import today
    import tracker
    with t.segment("card_load.main"):
        say(f"exit {card_load.main([])}")
    with t.segment("schedule.main"):
        say(f"exit {schedule.main()}")
    with t.segment("schedule.plan"):
        found = schedule.plan(TREE, day, schedule.read_counts(card_load.anki))
        write_json(f"3-week/day{d}/schedule-plan.json", {
            s: [{"key": nb.key, "status": nb.status, "finished": nb.finished, "stale": nb.stale,
                 "started": nb.started, "reason": nb.reason, "cards": [nb.cards.total, nb.cards.shown, nb.cards.settled],
                 "last_pass": str(nb.last_pass), "title": nb.title} for nb in nbs] for s, nbs in found.items()})
        print("\n".join(schedule.view(found)))
    with t.segment("tracker.main"):
        say(f"exit {tracker.main()}")
    with t.segment("cell_cards.unseen"):
        cell_cards.unseen()
    with t.segment("today.build"):
        pages = {}

        def capture(path, markdown, images=None):
            pages["md"], pages["images"] = markdown, images or {}
        with patched([(today, "write", capture)]):
            built = today.build(day, root=TREE)
        say(f"built {Path(built).name}")
        write(f"3-week/day{d}/today.md", pages.get("md", ""))
        for name, png in sorted(pages.get("images", {}).items()):
            (OUT / f"3-week/day{d}/today-{name}").write_bytes(png)
    with t.segment("card_drift.main"):
        say(f"exit {card_drift.main([])}")


def git(*args, cwd: Path) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "sameness", "GIT_AUTHOR_EMAIL": "sameness@example.invalid",
           "GIT_COMMITTER_NAME": "sameness", "GIT_COMMITTER_EMAIL": "sameness@example.invalid",
           "GIT_AUTHOR_DATE": "2026-12-01T00:00:00+00:00", "GIT_COMMITTER_DATE": "2026-12-01T00:00:00+00:00"}
    return _real_run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True).stdout


def edits(t: Transcript) -> None:
    """Day 3: three real card files, copied into a little git repository of their own, edited (a
    notes line on each, a passing test, a reworded front, a failing test), then push_card_edits
    dry and real, a commit, and a reconcile dry and real."""
    import push_card_edits
    repo = SCRATCH / "edits"
    shutil.rmtree(repo, ignore_errors=True)
    repo.mkdir(parents=True)
    files = [f for f in EDIT_FILES if (TREE / f).is_file()]
    git("init", "-q", "-b", "main", cwd=repo)
    for f in files:
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TREE / f, repo / f)
    git("add", "-A", cwd=repo)
    git("commit", "-q", "-m", "the cards as they are", cwd=repo)
    changes = []
    for f in files:
        cards = json.loads((repo / f).read_text())
        cards[0]["notes"] = (cards[0].get("notes") or "") + " Edited on day 3."
        changes.append(f"{f}: card 1 notes")
        if "tests" in cards[0]:
            tests = cards[0]["tests"]
            if f.startswith("cnns/"):
                extra = "assert False, 'a test the reference fails (harness)'"
                changes.append(f"{f}: card 1 a failing test")
            else:
                extra = tests[0] if isinstance(tests, list) else tests.split("\n\n")[0]
                changes.append(f"{f}: card 1 its first test again")
            cards[0]["tests"] = tests + [extra] if isinstance(tests, list) else tests.rstrip("\n") + "\n\n" + extra
        elif len(cards) > 1:
            cards[1]["front"] = cards[1]["front"].rstrip() + " (reworded)"
            changes.append(f"{f}: card 2 front reworded")
        (repo / f).write_text(json.dumps(cards, indent=2, ensure_ascii=False) + "\n")
    here = os.getcwd()
    os.chdir(repo)
    try:
        with t.segment("edits"):
            print("\n".join(changes))
        for argv in ([*files, "--dry-run"], [*files]):
            with t.segment("push_card_edits " + " ".join(argv)):
                say(f"exit {push_card_edits.main(argv)}")
        git("commit", "-q", "-am", "edits, committed", cwd=repo)
        # Then an edit the auto-commit job commits before it is pushed: reconcile's case.
        f = files[0]
        cards = json.loads((repo / f).read_text())
        if len(cards) > 1:
            cards[1]["notes"] = (cards[1].get("notes") or "") + " Committed before it was pushed."
            (repo / f).write_text(json.dumps(cards, indent=2, ensure_ascii=False) + "\n")
            git("commit", "-q", "-am", "an edit, committed by the auto-commit job", cwd=repo)
            with t.segment("edits, committed before a push"):
                print(f"{f}: card 2 notes")
        for argv in (["--reconcile", *files, "--dry-run"], ["--reconcile", *files]):
            with t.segment("push_card_edits " + " ".join(argv)):
                say(f"exit {push_card_edits.main(argv)}")
    finally:
        os.chdir(here)


def phase3() -> None:
    import cell_cards
    import exec_cards
    fresh_from_seed()
    FAKE.now = START
    rng = random.Random(A.seed * 7919 + 3)
    for d in range(1, WEEK + 1):
        FAKE.now = START + d * DAY + 3600       # 09:00 UTC on day d
        day = _RealDateTime.fromtimestamp(FAKE.now, _dt.timezone.utc).date()
        random.seed(A.seed * 1000 + d)
        text, numbers = day_text(day, rng)
        day_path(day).parent.mkdir(parents=True, exist_ok=True)
        day_path(day).write_text(text)
        wire = Wire(f"3-week/day{d}/wire.jsonl")
        policy = Policy(random.Random(A.seed * 31 + d))

        t = Transcript(f"3-week/day{d}/cell.txt", wire)
        OBS.segment = f"day{d}-cell"
        stop = STOP_DAYS.get(d)
        hook = [(FAKE, "on_answerCards", stop_hook(stop))] if stop else []
        with patched(hook) if hook else contextlib.nullcontext():
            with t.segment("start_today"):
                cell_cards.start_today()
                state = drive_cell(policy)
                say(f"sitting: {state}")
        if state == "stopped":
            with t.segment("start_today again, after the Stop"):
                cell_cards.start_today()
                say(f"sitting: {drive_cell(policy)}")
        with t.segment("finish"):
            cell_cards.finish()
        t.save()

        FAKE.advance(1800)                          # half an hour later: the 10-minute steps are due
        t = Transcript(f"3-week/day{d}/terminal.txt", wire)
        OBS.segment = f"day{d}-terminal"
        builtins.input = Reader(policy)
        with t.segment("exec_cards.drill"):
            exec_cards.drill(new={"code": numbers["Tensors"], "lean": numbers["Lean"], "math": numbers["Math"]})
        t.save()

        FAKE.now = START + d * DAY + 13 * 3600      # the evening
        t = Transcript(f"3-week/day{d}/evening.txt", wire)
        OBS.segment = f"day{d}-evening"
        evening(t, d, day)
        if d == 3:
            edits(t)
        t.save()
        wire.save()
        snapshot(f"3-week/day{d}/snapshot.json")
        save_private(f"3-week/day{d}/private")
    write("3-week/verdicts.jsonl", "".join(json.dumps(v, sort_keys=True, ensure_ascii=False) + "\n" for v in VERDICTS))


# ---------------------------------------------------------------- main


def main() -> int:
    global A, TREE, OUT, SCRATCH, START
    p = argparse.ArgumentParser()
    p.add_argument("--tree", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--phase", type=int, required=True, choices=(1, 2, 3))
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--harness", required=True, help="the folder holding fake_anki.py")
    p.add_argument("--start", default="2026-11-26", help="the seed's day; the week is the seven days after it")
    A = p.parse_args()
    START = _RealDateTime.fromisoformat(A.start).replace(hour=8, tzinfo=_dt.timezone.utc).timestamp()
    TREE, OUT = Path(A.tree).resolve(), Path(A.out).resolve()
    SCRATCH = OUT / "scratch"
    os.chdir(TREE)
    install_determinism(A.seed)
    load_tree()
    before = sum(1 for _ in OUT.rglob("*"))
    if A.phase == 1:
        wire = Wire("1-seed/wire.jsonl")
        seed(wire)
        wire.save()
    elif A.phase == 2:
        phase2()
    else:
        phase3()
    print(f"phase {A.phase}: {sum(1 for _ in OUT.rglob('*')) - before} new paths", file=sys.__stdout__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
