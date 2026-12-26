"""Support for tests/test_characterization_counts.py: a synthetic notebook tree, one shared Anki
collection holding every card state, and the switches that point the tools at both.

Everything here is invented. Nothing reads the repository's own notebooks, the private folder or a
real Anki: `point_at` sends every root the tools read (paths.REPO, paths.LABS, paths.PRIVATE, the
hold's default roots, the tracker's ROOT, card_load's own location) to a temporary folder.
"""

from __future__ import annotations

import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fake_anki import ROLLOVER, FakeAnki

CELL_FIELDS = ["Front", "Setup", "Solution", "Tests", "Notes", "Source", "Variants"]
CODE_FIELDS = ["Front", "Setup", "Answer", "Compare", "Notes", "Variants", "Source"]
DSA_DECK = "Boot Camp::Interview::Coding"
ML_DECK = "Boot Camp::ML"
TENSORS_DECK = "Boot Camp::Tensors"
DAY = 86400

# Far from any real date, so the 21-day stale rule reads the same whatever day the suite runs.
LONG_AGO = "2000-01-03"     # stale, once its cards are unshown
FAR_AHEAD = "2099-01-05"    # never stale while the cards are unshown


# ---------- time ----------

NOW = datetime(2026, 12, 23, 16, tzinfo=timezone.utc).timestamp()   # a Wednesday, 16:00 UTC: Anki's Dec 23
TODAY = date(2026, 12, 23)


class FrozenDatetime(datetime):
    """card_load reads the day from datetime.now(); this one stands still at NOW (in UTC)."""

    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(NOW, tz)


def freeze_card_load(monkeypatch) -> None:
    import card_load
    monkeypatch.setattr(card_load, "datetime", FrozenDatetime)


# ---------- the notebook tree ----------

def lesson_notebook(path: Path, results: list[bool | None], title: str) -> Path:
    """A notebook whose cells call check.exN(...); True/False/None: passed, failed, never run."""
    cells = [{"cell_type": "markdown", "metadata": {}, "source": [f"# {title}\n"]}]
    for n, ok in enumerate(results, 1):
        out = [] if ok is None else [{"output_type": "stream", "name": "stdout",
                                      "text": [f"Exercise {n}: correct.\n" if ok else f"Exercise {n}: not yet.\n"]}]
        cells.append({"cell_type": "code", "metadata": {}, "source": [f"check.ex{n}(f)"], "outputs": out})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}))
    return path


def dsa_notebook(folder: Path, nn: str, name: str, passes: list[bool | None], title: str) -> Path:
    """A DSA notebook the dsa_coverage way: exNN_name.py beside NN-name.ipynb, one %%try cell per
    exercise, passed when its saved output shows the check mark."""
    folder.mkdir(parents=True, exist_ok=True)
    exercises = ", ".join(f"{i}: E('1. One')" for i in range(len(passes)))
    (folder / f"ex{nn}_{name.replace('-', '_')}.py").write_text(
        "class E:\n    def __init__(self, section):\n        self.section = section\n"
        f"EXERCISES = {{{exercises}}}\nATOMS = ('atom-{nn}',)\n")
    cells = [{"cell_type": "markdown", "metadata": {}, "source": [f"# {title}\n"]}]
    cells += [{"cell_type": "code", "metadata": {}, "source": [f"%%try ex{i}\n", "def f(): ..."],
               "outputs": [{"output_type": "stream", "name": "stdout", "text": ["\u2705 passed" if ok else "\u274c not yet"]}]
               if ok is not None else []} for i, ok in enumerate(passes)]
    path = folder / f"{nn}-{name}.ipynb"
    path.write_text(json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}))
    return path


def index(folder: Path, title: str, entries: dict[str, dict[str, str]]) -> None:
    lines = [f"title: {title}", "notebooks:"]
    for name, fields in entries.items():
        lines.append(f"  {name}:")
        lines += [f"    {k}: {v}" for k, v in fields.items()]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.yaml").write_text("\n".join(lines) + "\n")


def build_tree(root: Path) -> Path:
    """The shared synthetic tree.

    arrays/   (the DSA series)  01 finished, completed long ago (stale if unshown); 02 finished, fresh;
                                03 unfinished (one try failing); 04 unfinished, reset for a redo;
                                05 finished long ago (its cards unshown: stale, redo first)
    cnns/     (an ML series)    01 finished, fresh; 02 half done; 03 untouched
    graphs/   (another DSA-style series, not in tracker.SUBJECTS["DSA"]) 03 finished lesson notebook
    """
    arrays, cnns, graphs = root / "arrays", root / "cnns", root / "graphs"
    dsa_notebook(arrays, "01", "walk", [True, True], "Arrays 1: walking an array")
    dsa_notebook(arrays, "02", "pairs", [True, True, True], "Arrays 2: pairs")
    dsa_notebook(arrays, "03", "window", [True, False], "Arrays 3: windows")
    dsa_notebook(arrays, "04", "spiral", [None, None], "Arrays 4: spirals")
    dsa_notebook(arrays, "05", "stack", [True], "Arrays 5: stacks")
    index(arrays, "Arrays", {"01-walk": {"status": "complete", "completed": LONG_AGO},
                             "02-pairs": {"status": "complete", "completed": FAR_AHEAD},
                             "03-window": {"status": "in-progress"},
                             "04-spiral": {"status": "in-progress", "completed": LONG_AGO, "reset": LONG_AGO},
                             "05-stack": {"status": "complete", "completed": LONG_AGO}})
    lesson_notebook(cnns / "01-layers.ipynb", [True, True], "CNNs 1: layers")
    lesson_notebook(cnns / "02-pooling.ipynb", [True, False, None], "CNNs 2: pooling")
    lesson_notebook(cnns / "03-strides.ipynb", [None, None], "CNNs 3: strides")
    index(cnns, "CNNs", {"01-layers": {"status": "complete", "completed": FAR_AHEAD},
                         "02-pooling": {"status": "in-progress"},
                         "03-strides": {"status": "draft"}})
    lesson_notebook(graphs / "03-bfs.ipynb", [True], "Graphs 3: breadth first")
    index(graphs, "Graphs", {"03-bfs": {"status": "complete", "completed": FAR_AHEAD}})
    return root


def point_at(monkeypatch, root: Path, private: Path) -> None:
    """Every place the counts code finds the repository or the private folder, sent to `root` and
    `private`. Defaults bound at import (card_hold's roots, schedule.stale's root) are swapped too."""
    import card_hold
    import card_load
    import dsa_coverage
    import paths
    import schedule
    import tracker

    monkeypatch.setattr(paths, "REPO", root)
    monkeypatch.setattr(paths, "LABS", root)
    monkeypatch.setattr(paths, "PRIVATE", private)
    monkeypatch.setattr(paths, "notebook_roots", lambda: (root,))
    monkeypatch.setattr(card_hold.finished, "__defaults__", ((root,),))
    monkeypatch.setattr(card_hold.released, "__defaults__", ((root,), None, None))
    d = schedule.stale.__defaults__
    monkeypatch.setattr(schedule.stale, "__defaults__", (d[0], d[1], root, d[3]))
    monkeypatch.setattr(tracker, "ROOT", root)
    monkeypatch.setattr(dsa_coverage, "ROOT", root)
    monkeypatch.setattr(card_load, "__file__", str(root / "tools" / "card_load.py"))


def utc(monkeypatch) -> None:
    """The tools turn Anki's epoch times into dates with local time; the fake's day is UTC's."""
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()


# ---------- the shared collection ----------

def _card(fake: FakeAnki, nid: int) -> int:
    return fake.notes[nid]["cards"][0]


def _review_at(fake: FakeAnki, cid: int, at: float, ease: int, ivl: int, last: int, kind: int) -> None:
    rid = int(at * 1000) + len(fake.revlog)          # distinct ids, in time order
    fake.revlog.append({"id": rid, "cid": cid, "usn": -1, "ease": ease, "factor": 2500, "time": 0,
                        "ivl": ivl, "lastIvl": last, "type": kind})
    fake.revlog.sort(key=lambda r: r["id"])


def put(fake: FakeAnki, cid: int, state: str, ivl: int = 0, due_in: int = 0, first_days_ago: int | None = None,
        ease: int = 3) -> None:
    """Give a card a state as Anki holds it, with a review log consistent with it.

    state: new | learning | relearning | review | buried | suspended-review
    due_in: days from today (reviews), or minutes from now (learning steps)
    first_days_ago: when the card was first answered (0: introduced today); None for a new card
    """
    c = fake.cards[cid]
    today = fake.today()
    if state == "learning":
        c.update(type=1, queue=1, ivl=0, due=int(fake.now) + due_in * 60, reps=1)
    elif state == "relearning":
        c.update(type=3, queue=1, ivl=ivl, due=int(fake.now) + due_in * 60, reps=3, lapses=1, factor=2500)
    elif state in ("review", "buried", "suspended-review"):
        c.update(type=2, queue={"review": 2, "buried": -3, "suspended-review": -1}[state], ivl=ivl,
                 due=today + due_in, reps=2, factor=2500)
    if first_days_ago is not None:
        _review_at(fake, cid, fake.now - first_days_ago * DAY - 3600, ease, -600 if state == "learning" else max(ivl, 1), 0, 0)


def cell_note(fake, deck, front, tags, source, suspended=False) -> int:
    nid = fake.add_note("exec-cell-v1", deck, {f: (front if f == "Front" else source if f == "Source" else
                                                    "x = 1" if f in ("Solution", "Setup") else "")
                                                for f in CELL_FIELDS}, tags=tags, suspended=suspended)
    return _card(fake, nid)


def code_note(fake, front, tags, source="") -> int:
    nid = fake.add_note("exec-python-v1", TENSORS_DECK, {f: (front if f == "Front" else source if f == "Source" else
                                                             "1" if f == "Answer" else "") for f in CODE_FIELDS}, tags=tags)
    return _card(fake, nid)


EX = "src::notebook-exercise"


def shared_collection(fake: FakeAnki) -> dict[str, int]:
    """One collection holding every state a count can disagree on. {name: card id}.

    DSA (deck Interview::Coding), all tagged nb::arrays/01 unless named otherwise:
      new_a, new_b          new
      new_susp              new, suspended
      learn_today           learning, first shown today (ivl 0)
      relearn_3             relearning, ivl 3, first shown 20 days ago
      relearn_10            relearning, ivl 10 (a lapsed settled card)
      young_3               review, ivl 3, due in 2 days
      review_7              review, ivl 7, due today
      review_30             review, ivl 30, due 5 days ago (overdue)
      buried_3              review, ivl 3, buried
      susp_review_2         review, ivl 2, suspended
      easy_today            review, ivl 4, first shown today (Easy on a new card)
      drafted_01            new, drafted from arrays/01 (src::notebook::arrays-01); new_a and new_b haven't passed
      ex_02                 review ivl 2 (passed Good), arrays/02's one exercise card
      drafted_02            new, drafted from arrays/02: released, its exercise card has passed
      new_03, new_04        new, from unfinished arrays/03 and reset-and-unfinished arrays/04
      new_05a, new_05b      new, from arrays/05: finished long ago, nothing shown: stale
      no_nb                 new, no nb:: tag
      graphs_03             new, nb::graphs/03 (finished), Source dsa/graphs/03-bfs: in the DSA deck
    ML (deck Boot Camp::ML):
      ml_new_tag_other      new, tagged nb::cnns/01 but its Source names cnns/02 (tag and Source disagree)
      ml_new_arena          new, tagged nb::cnns/01, Source an ARENA section (no notebook by Source)
      ml_review_9           review, ivl 9, tagged nb::cnns/01, Source cnns/01
    Tensors (deck Boot Camp::Tensors, note exec-python-v1):
      t_new, t_young_1      new; review ivl 1 first shown 3 days ago
    """
    ids = {}
    tag = ["exec::cell", "nb::arrays/01", EX]
    src = "dsa/arrays/01-walk"
    for name in ("new_a", "new_b"):
        ids[name] = cell_note(fake, DSA_DECK, f"Walk the array ({name})", tag, src)
    ids["new_susp"] = cell_note(fake, DSA_DECK, "Walk backward", tag, src, suspended=True)
    for name in ("learn_today", "relearn_3", "relearn_10", "young_3", "review_7", "review_30", "buried_3",
                 "susp_review_2", "easy_today"):
        ids[name] = cell_note(fake, DSA_DECK, f"Walk ({name})", tag, src)
    put(fake, ids["learn_today"], "learning", due_in=10, first_days_ago=0)
    put(fake, ids["relearn_3"], "relearning", ivl=3, due_in=10, first_days_ago=20)
    put(fake, ids["relearn_10"], "relearning", ivl=10, due_in=10, first_days_ago=40)
    put(fake, ids["young_3"], "review", ivl=3, due_in=2, first_days_ago=6)
    put(fake, ids["review_7"], "review", ivl=7, due_in=0, first_days_ago=15)
    put(fake, ids["review_30"], "review", ivl=30, due_in=-5, first_days_ago=60)
    put(fake, ids["buried_3"], "buried", ivl=3, due_in=1, first_days_ago=8)
    put(fake, ids["susp_review_2"], "suspended-review", ivl=2, due_in=1, first_days_ago=9)
    put(fake, ids["easy_today"], "review", ivl=4, due_in=4, first_days_ago=0, ease=4)
    # the hold's cases, all new
    ids["drafted_01"] = cell_note(fake, DSA_DECK, "Walk twice", ["exec::cell", "nb::arrays/01", "src::notebook::arrays-01"], src)
    ids["ex_02"] = cell_note(fake, DSA_DECK, "Count pairs", ["exec::cell", "nb::arrays/02", EX], "dsa/arrays/02-pairs")
    put(fake, ids["ex_02"], "review", ivl=2, due_in=2, first_days_ago=2)
    ids["drafted_02"] = cell_note(fake, DSA_DECK, "Count pairs twice", ["exec::cell", "nb::arrays/02", "src::notebook::arrays-02"],
                                  "dsa/arrays/02-pairs")
    ids["new_03"] = cell_note(fake, DSA_DECK, "Slide a window", ["exec::cell", "nb::arrays/03", EX], "dsa/arrays/03-window")
    ids["new_04"] = cell_note(fake, DSA_DECK, "Spiral out", ["exec::cell", "nb::arrays/04", EX], "dsa/arrays/04-spiral")
    for name in ("new_05a", "new_05b"):
        ids[name] = cell_note(fake, DSA_DECK, f"Push and pop ({name})", ["exec::cell", "nb::arrays/05", EX], "dsa/arrays/05-stack")
    ids["no_nb"] = cell_note(fake, DSA_DECK, "Reverse in place", ["exec::cell", EX], "dsa/arrays/06-reverse")
    ids["graphs_03"] = cell_note(fake, DSA_DECK, "Visit by levels", ["exec::cell", "nb::graphs/03", EX], "dsa/graphs/03-bfs")
    ml = ["exec::cell", "nb::cnns/01"]
    ids["ml_new_tag_other"] = cell_note(fake, ML_DECK, "A pooling layer", ml, "cnns/02-pooling, *CNNs 2: pooling*")
    ids["ml_new_arena"] = cell_note(fake, ML_DECK, "A residual block", ml, "ARENA 0.2, residual networks")
    ids["ml_review_9"] = cell_note(fake, ML_DECK, "A linear layer", ml, "cnns/01-layers, *CNNs 1: layers*")
    put(fake, ids["ml_review_9"], "review", ivl=9, due_in=3, first_days_ago=30)
    ids["t_new"] = code_note(fake, "t.zeros(3)", ["exec::python", "nb::cnns/01"])
    ids["t_young_1"] = code_note(fake, "t.ones(3)", ["exec::python", "nb::cnns/01"])
    put(fake, ids["t_young_1"], "review", ivl=1, due_in=1, first_days_ago=3)
    return ids


def queries(fake: FakeAnki, action: str = "findCards") -> list[str]:
    return [p["query"] for a, p in fake.calls if a == action]


def actions(fake: FakeAnki) -> list[str]:
    return [a for a, _ in fake.calls]
