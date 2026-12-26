"""Characterization tests: what the COUNTS and RULES code does today, bugs included.

Step 1 of the slow refactor in docs/card-code-design.md. These pin, against the in-memory AnkiConnect
(tests/fake_anki.py) at the wire and a synthetic notebook tree (tests/char_counts_support.py):

  - the WIP limit (tools/wip.py), its room, cap, left_today, unsettled and shown_today, and the
    three other places that count "unsettled" or "settled" (card_load.fetch_counts,
    schedule.counts_for, schedule.read_counts, notebook_cards' tally), side by side on ONE collection;
  - drill_core.wip_cap / new_line / plan / unseen_line, and the new-card count for the day through
    cell_cards.start(new=...) and start_today() (both day-file forms);
  - the notebook hold (tools/card_hold.py), stale redo (schedule.stale), released_by_notebook,
    new_by_notebook, exercises_first and the waiting lines;
  - schedule.plan / view / locked / status_text; notebook_cards by Source against the nb:: tags;
  - card_load.render and card_load.main (the `Room under the WIP limit` line is read by a parser
    outside this repository: it is pinned character for character); tracker.main; the today page.

Every expected value is what the code did when these were written. A `# PINNED BUG:` comment marks a
number or a line that looks wrong; it is pinned as it is, for Nathan to decide (docs/card-code-found.md).
Only public entry points are called, and Anki is reached only through anki_connect.request (the fake),
so the tests survive the code moving between modules.
"""

from __future__ import annotations

import os
import time
from collections import Counter
from datetime import date

import pytest

import card_hold
import card_load
import cell_cards
import day_cards
import drill_core
import exec_cards
import notebook_cards
import progress
import schedule
import today
import tracker
import wip
from char_counts_support import (DSA_DECK, LONG_AGO, ML_DECK, NOW, TODAY, build_tree, cell_note, freeze_card_load,
                                 point_at, put, queries, shared_collection, utc)
from fake_anki import FakeAnki

# conftest silences these for every test; the tests below that need the real code path put them back.
REAL_TODAY_COUNTS = today._counts
REAL_NOTEBOOK_FETCH = notebook_cards._fetch
REAL_PROGRESS_FETCH = progress._fetch

DSA_BASE = 'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1'
ML_BASE = 'deck:"Boot Camp::ML" note:exec-cell-v1'
TENSORS_BASE = 'deck:"Boot Camp" note:exec-python-v1'
CELL_NEW = '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:new -is:suspended'
ML_NEW = '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:new -is:suspended'


def counts_of(key):
    """schedule.counts_for's three searches for one notebook, as the hold sends them."""
    base = f"tag:nb::{key} -is:suspended"
    return [base, base + " -is:new", base + " -is:new prop:ivl>=7"]


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The synthetic tree, the private folder in tmp, and the shared collection in a fake Anki."""
    tz = os.environ.get("TZ")
    utc(monkeypatch)
    root = build_tree(tmp_path / "repo")
    private = tmp_path / "private"
    (private / "drill").mkdir(parents=True)
    point_at(monkeypatch, root, private)
    fake = FakeAnki(NOW).install(monkeypatch)
    ids = shared_collection(fake)
    fake.calls.clear()

    class World:
        pass
    w = World()
    w.root, w.private, w.fake, w.ids, w.mp = root, private, fake, ids, monkeypatch
    yield w
    assert fake.unsupported == []
    if tz is None:                 # put the process's zone back (monkeypatch restores only the variable)
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = tz
    time.tzset()


def names(w, card_ids):
    by_id = {v: k for k, v in w.ids.items()}
    return [by_id.get(c, c) for c in card_ids]


# ======================================================================================
# 1. The WIP limit's arithmetic (tools/wip.py), no Anki
# ======================================================================================

def test_wip_limit_room_cap_and_left_today(monkeypatch):
    assert wip.LIMIT == 15 and wip.LIMITS == {}
    assert [wip.limit(k) for k in ("DSA", "ML", "Tensors", "Lean", "Shaders", "Rust", "Math", "nope")] == [15] * 8
    assert [wip.room("DSA", u) for u in (0, 3, 14, 15, 16, 40)] == [15, 12, 1, 0, 0, 0]
    assert [wip.cap("DSA", asked, 3) for asked in (0, 5, 12, 13, 20)] == [0, 5, 12, 12, 12]
    assert wip.cap("DSA", 5, 20) == 0
    assert wip.cap("DSA", -2, 3) == -2          # a negative ask passes straight through cap
    assert [wip.left_today(5, s) for s in (0, 1, 4, 5, 6, 50)] == [5, 4, 1, 0, 0, 0]
    assert wip.left_today(0, 0) == 0
    monkeypatch.setitem(wip.LIMITS, "DSA", 20)
    assert (wip.limit("DSA"), wip.limit("ML"), wip.room("DSA", 15), wip.room("ML", 15)) == (20, 15, 5, 0)


def test_wip_line_wording_differs_from_the_drills_new_line():
    """wip.line is the older wording; the drill prints drill_core.new_line. Both are pinned."""
    assert wip.line("DSA", 5, 3) == ""
    assert wip.line("DSA", 5, 13) == "DSA: 13 unsettled of 15, 2 new today instead of 5"
    assert wip.line("DSA", 5, 15) == "DSA: 15 unsettled of 15, no new today"
    assert wip.line("DSA", 5, 40) == "DSA: 40 unsettled of 15, no new today"
    assert wip.line("DSA", 0, 40) == ""
    assert drill_core.new_line("DSA", 5, 0, 13, 2) == "DSA: 2 new to come today (13 still settling, limit 15)"


def test_wip_queries_per_kind_character_for_character():
    assert {label: wip.query(label) for label, _, _ in card_load.KINDS} == {
        "Tensors": 'deck:"Boot Camp" note:exec-python-v1 -is:new -is:suspended prop:ivl<7',
        "DSA": 'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7',
        "ML": 'deck:"Boot Camp::ML" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7',
        "Lean": 'deck:"Boot Camp::Formal" note:exec-lean-v1 -is:new -is:suspended prop:ivl<7',
        "Shaders": 'deck:"Boot Camp::Graphics" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7',
        "Rust": 'deck:"Boot Camp::Rust" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7',
        "Math": 'deck:"Boot Camp::Math" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7',
    }
    assert wip.base("Tensors") == 'deck:"Boot Camp" note:exec-python-v1'   # the whole Boot Camp deck, any tag
    with pytest.raises(KeyError):
        wip.base("tensors")                      # the day-file name, not the drill's key


# ======================================================================================
# 2. One collection, every definition side by side
# ======================================================================================

def test_unsettled_and_shown_today_on_the_shared_collection(world):
    w = world
    assert wip.unsettled("DSA") == 6
    assert sorted(names(w, w.fake.search(wip.query("DSA")))) == sorted(
        # learning, relearning ivl 3, young review ivl 3, BURIED ivl 3, introduced today ivl 4, arrays/02's ivl 2
        ["learn_today", "relearn_3", "young_3", "buried_3", "easy_today", "ex_02"])
    # not counted: relearn_10 (ivl 10: a lapsed card still relearning counts as settled), review_7, review_30,
    # susp_review_2 (suspended), every new card
    assert wip.shown_today("DSA") == 2
    assert sorted(names(w, w.fake.search(f"{DSA_BASE} introduced:1"))) == ["easy_today", "learn_today"]
    assert (wip.unsettled("ML"), wip.shown_today("ML")) == (0, 0)
    assert (wip.unsettled("Tensors"), wip.shown_today("Tensors")) == (1, 0)
    assert queries(w.fake) == [
        f"{DSA_BASE} -is:new -is:suspended prop:ivl<7", f"{DSA_BASE} introduced:1",
        f"{ML_BASE} -is:new -is:suspended prop:ivl<7", f"{ML_BASE} introduced:1",
        f"{TENSORS_BASE} -is:new -is:suspended prop:ivl<7", f"{TENSORS_BASE} introduced:1"]


def test_card_load_fetch_counts_on_the_shared_collection(world):
    got = {label: card_load.fetch_counts(nt, card_load.KIND_DECK.get(label, card_load.DECK))
           for label, nt, _ in card_load.KINDS}
    assert got["DSA"] == card_load.Counts(19, 10, 5, 1, [0, 2, 0, 1, 0, 0, 0], 6)
    assert got["ML"] == card_load.Counts(3, 2, 0, 0, [0, 0, 1, 0, 0, 0, 0], 0)
    assert got["Tensors"] == card_load.Counts(2, 1, 0, 0, [1, 0, 0, 0, 0, 0, 0], 1)
    for label in ("Lean", "Shaders", "Rust", "Math"):
        assert got[label] == card_load.Counts(0, 0, 0, 0, [0] * 7, 0)
    # The DSA query set, in order: note `-is:suspended` comes BEFORE `-is:new` here, after it in wip.query.
    dsa = [q for q in queries(world.fake) if q.startswith(DSA_BASE)]
    assert dsa == [f"{DSA_BASE} -is:suspended ", f"{DSA_BASE} -is:suspended is:new", f"{DSA_BASE} -is:suspended is:due",
                   f"{DSA_BASE} -is:suspended prop:due<0 -is:learn"] + \
                  [f"{DSA_BASE} -is:suspended prop:due={d}" for d in range(1, 8)] + \
                  [f"{DSA_BASE} -is:suspended -is:new prop:ivl<7"]
    assert len(queries(world.fake)) == 7 * 12


def test_the_definitions_side_by_side(world, capsys):
    """The same collection read by every definition. Where two disagree, both numbers are pinned."""
    w = world
    unsettled_wip = wip.unsettled("DSA")
    c = card_load.fetch_counts("exec-cell-v1", DSA_DECK)
    by_tag = {k: schedule.counts_for(k, exec_cards.anki) for k in ("arrays/01", "arrays/02", "cnns/01")}
    read = schedule.read_counts(card_load.anki)
    rows = REAL_NOTEBOOK_FETCH(set())
    by_source = notebook_cards.counts(rows)
    print("definition                     arrays/01 (total, shown, settled)   DSA unsettled")
    print(f"wip.unsettled (deck, ivl<7)    {'':35} {unsettled_wip}")
    print(f"card_load.fetch_counts         {'':35} {c.unsettled}")
    print(f"schedule.counts_for (nb:: tag) {by_tag['arrays/01']!s:35}")
    print(f"schedule.read_counts (nb::)    {read['arrays/01']!s:35}")
    print(f"notebook_cards (Source)        {by_source['arrays/01']!s:35}")
    out = capsys.readouterr().out
    assert "Cards(total=11, shown=8, settled=3)" in out and "Cards(total=11, shown=8, settled=2)" in out

    assert unsettled_wip == c.unsettled == 6
    # PINNED BUG: counts_for (the hold's, by search) calls relearn_10 settled (prop:ivl>=7 matches a relearning
    # card); read_counts (the schedule's, by cardsInfo) needs type 2, so it doesn't. Same notebook, 3 vs 2.
    assert by_tag["arrays/01"] == schedule.Cards(11, 8, 3)
    assert read["arrays/01"] == schedule.Cards(11, 8, 2)
    # Both count the buried card in total and shown; the drill's unsettled does too, card_load's `due` doesn't.
    assert read == {"arrays/01": schedule.Cards(11, 8, 2), "arrays/02": schedule.Cards(2, 1, 0),
                    "arrays/03": schedule.Cards(1, 0, 0), "arrays/04": schedule.Cards(1, 0, 0),
                    "arrays/05": schedule.Cards(2, 0, 0), "graphs/03": schedule.Cards(1, 0, 0),
                    "cnns/01": schedule.Cards(5, 2, 1)}
    # cnns/01 by tag mixes kinds: the two Tensors cards tagged nb::cnns/01 count with the three ML cards.
    assert by_tag["cnns/01"] == schedule.Cards(5, 2, 1)
    assert by_tag["arrays/02"] == schedule.Cards(2, 1, 0)
    # By Source, notebook_cards finds what the tags don't: arrays/06 (the card with no nb:: tag), cnns/02
    # (an ML card tagged nb::cnns/01 whose Source names cnns/02), and cnns/01 shrinks to its one card
    # whose Source names it; Tensors cards with no Source and the ARENA card go to "other".
    # PINNED BUG: Source and nb:: tag disagree on cnns/01: 1 card (by Source) against 5 (by tag).
    assert by_source == {"arrays/01": schedule.Cards(11, 8, 2), "arrays/02": schedule.Cards(2, 1, 0),
                         "arrays/03": schedule.Cards(1, 0, 0), "arrays/04": schedule.Cards(1, 0, 0),
                         "arrays/05": schedule.Cards(2, 0, 0), "arrays/06": schedule.Cards(1, 0, 0),
                         "graphs/03": schedule.Cards(1, 0, 0), "cnns/02": schedule.Cards(1, 0, 0),
                         "cnns/01": schedule.Cards(1, 1, 1)}
    assert rows["other"] == notebook_cards.Row("other", 3, 2, 1, 0, 0)
    assert rows["arrays/01-walk"] == notebook_cards.Row("arrays/01-walk", 11, 3, 6, 2, 5)


def test_read_counts_and_counts_for_on_the_wire(world):
    w = world
    schedule.read_counts(card_load.anki)
    assert [a for a, _ in w.fake.calls] == ["findNotes", "notesInfo", "cardsInfo"]
    assert w.fake.calls[0][1] == {"query": "tag:nb::*"}
    w.fake.calls.clear()
    schedule.counts_for("arrays/05", exec_cards.anki)
    assert queries(w.fake) == counts_of("arrays/05")


def test_notebook_cards_fetch_on_the_wire_and_its_cache(world):
    w = world
    rows, read_on = notebook_cards.read(TODAY, set(), fetch=REAL_NOTEBOOK_FETCH)
    assert read_on == TODAY
    assert queries(w.fake) == [q for label, nt, _ in card_load.KINDS
                               for q in (f'deck:"{card_load.KIND_DECK.get(label, card_load.DECK)}" note:{nt}',
                                         f'deck:"{card_load.KIND_DECK.get(label, card_load.DECK)}" note:{nt} is:due')]
    kept = (w.private / "drill" / "cards-by-notebook.json").read_text()
    assert kept.startswith('{"on": "2026-12-23", "rows": {"arrays/01-walk": [11, 3, 6, 2, 5], ')
    # Anki closed: the kept rows come back with the day they were read.
    again, on = notebook_cards.read(date(2026, 12, 24), set())
    assert on == TODAY and again == rows


def test_progress_card_counts_are_a_fourth_definition(world):
    """The today page's chart: (shown, total) per kind; shown = not suspended and not new (buried included)."""
    counts, on = progress.card_counts(TODAY, fetch=REAL_PROGRESS_FETCH)
    assert on == TODAY
    assert counts == {"Tensors": (1, 2), "DSA": (9, 19), "ML": (1, 3), "Lean": (0, 0), "Shaders": (0, 0),
                      "Rust": (0, 0), "Math": (0, 0)}
    assert queries(world.fake)[:2] == [f"{TENSORS_BASE} -is:suspended", f"{TENSORS_BASE} -is:suspended is:new"]
    assert progress.new_today(day_cards.as_call({"tensors": 1, "dsa": 4, "ml": 0})) == {
        "Tensors": 1, "DSA": 4, "Lean": 0, "ML": 0, "Shaders": 0, "Rust": 0, "Math": 0}
    assert notebook_cards.dsa_new_today(day_cards.as_call({"tensors": 1, "dsa": 4})) == 4


# ======================================================================================
# 3. drill_core: wip_cap, new_line, plan, unseen_line
# ======================================================================================

def cap_with(wanted, shown, unsettled):
    return drill_core.wip_cap(wanted, unsettled=unsettled.__getitem__, shown_today=shown.__getitem__)


@pytest.mark.parametrize("shown, unsettled, out, line", [
    (0, 3, 5, None),                                                                   # neither
    (2, 3, 3, "DSA: 3 new to come today (2 of 5 already shown)"),                     # by the day's number
    (0, 13, 2, "DSA: 2 new to come today (13 still settling, limit 15)"),             # by the WIP limit
    (2, 14, 1, "DSA: 1 new to come today (2 of 5 already shown; 14 still settling, limit 15)"),   # both
    (5, 3, 0, "DSA: no new to come today (5 of 5 already shown)"),
    (7, 3, 0, "DSA: no new to come today (5 of 5 already shown)"),                    # shown past the ask: min
    (0, 15, 0, "DSA: no new to come today (15 still settling, limit 15)"),
    (0, 40, 0, "DSA: no new to come today (40 still settling, limit 15)"),
    (4, 13, 1, "DSA: 1 new to come today (4 of 5 already shown)"),                    # left 1 fits in room 2
    (3, 13, 2, "DSA: 2 new to come today (3 of 5 already shown)"),                    # left 2 == room 2: not a WIP cut
    (2, 14, 1, "DSA: 1 new to come today (2 of 5 already shown; 14 still settling, limit 15)"),
    (5, 40, 0, "DSA: no new to come today (5 of 5 already shown)"),                   # the day's number says it first
    (1, 0, 4, "DSA: 4 new to come today (1 of 5 already shown)"),
])
def test_wip_cap_for_dsa(shown, unsettled, out, line):
    assert cap_with([("dsa", 5)], {"DSA": shown}, {"DSA": unsettled}) == ([("dsa", out)], [line] if line else [])


def test_wip_cap_several_kinds_keeps_order_and_names_each_by_its_day_file_name(monkeypatch):
    monkeypatch.setitem(wip.LIMITS, "ML", 4)
    shown = {"Tensors": 1, "DSA": 0, "ML": 0, "Lean": 0, "Shaders": 2}
    unsettled = {"Tensors": 0, "DSA": 15, "ML": 3, "Lean": 0, "Shaders": 0}
    assert cap_with([("code", 3), ("dsa", 4), ("ml", 2), ("lean", 0), ("shader", 2)], shown, unsettled) == (
        [("code", 2), ("dsa", 0), ("ml", 1), ("lean", 0), ("shader", 0)],
        ["Tensors: 2 new to come today (1 of 3 already shown)",
         "DSA: no new to come today (15 still settling, limit 15)",
         "ML: 1 new to come today (3 still settling, limit 4)",
         "Shaders: no new to come today (2 of 2 already shown)"])


def test_wip_cap_edges(monkeypatch):
    asked = []

    def counted(name):
        asked.append(name)
        return 0
    # A kind with no new cards asked is never counted, and a negative ask passes through as it is.
    assert drill_core.wip_cap([("dsa", 0), ("ml", -1)], unsettled=counted, shown_today=counted) == (
        [("dsa", 0), ("ml", -1)], [])
    assert asked == []

    def down(name):
        raise OSError("closed")
    # Anki down: the kind keeps its number and nothing is said.
    assert drill_core.wip_cap([("dsa", 5)], unsettled=down, shown_today=lambda n: 0) == ([("dsa", 5)], [])
    # A key outside SHOWN_AS is counted under its own name.
    assert cap_with([("zzz", 2)], {"zzz": 1}, {"zzz": 0}) == ([("zzz", 1)], ["zzz: 1 new to come today (1 of 2 already shown)"])
    # PINNED BUG: a kind whose limit is 0 is cut to 0 with no line at all: new_line gets unsettled=0, which
    # reads as "the limit didn't cut it", and with nothing shown there is no reason left to print.
    monkeypatch.setitem(wip.LIMITS, "ML", 0)
    assert cap_with([("ml", 3)], {"ML": 0}, {"ML": 0}) == ([("ml", 0)], [])
    # unsettled is counted after shown_today (the wire order below depends on it)
    order = []
    drill_core.wip_cap([("dsa", 2)], unsettled=lambda n: order.append("u") or 0, shown_today=lambda n: order.append("s") or 0)
    assert order == ["s", "u"]


def test_new_line_wordings():
    assert drill_core.new_line("DSA", 5, 0, False, 5) == ""
    assert drill_core.new_line("DSA", 5, 0, 0, 5) == ""
    assert drill_core.new_line("DSA", 5, 4, 35, 0) == "DSA: no new to come today (4 of 5 already shown; 35 still settling, limit 15)"
    assert drill_core.new_line("ML", 2, 9, None, 0) == "ML: no new to come today (2 of 2 already shown)"
    assert drill_core.new_line("Lean", 3, 0, 14, 1) == "Lean: 1 new to come today (14 still settling, limit 15)"


def test_wip_cap_on_the_wire(world):
    w = world
    assert drill_core.wip_cap([("code", 5), ("dsa", 5), ("ml", 1), ("lean", 0)]) == (
        [("code", 5), ("dsa", 3), ("ml", 1), ("lean", 0)], ["DSA: 3 new to come today (2 of 5 already shown)"])
    assert queries(w.fake) == [
        f"{TENSORS_BASE} introduced:1", f"{TENSORS_BASE} -is:new -is:suspended prop:ivl<7",
        f"{DSA_BASE} introduced:1", f"{DSA_BASE} -is:new -is:suspended prop:ivl<7",
        f"{ML_BASE} introduced:1", f"{ML_BASE} -is:new -is:suspended prop:ivl<7"]


def test_wip_cap_on_the_wire_at_a_lowered_limit(world):
    world.mp.setitem(wip.LIMITS, "DSA", 6)
    assert drill_core.wip_cap([("dsa", 5)]) == (
        [("dsa", 0)], ["DSA: no new to come today (2 of 5 already shown; 6 still settling, limit 6)"])
    world.mp.setitem(wip.LIMITS, "DSA", 8)
    assert drill_core.wip_cap([("dsa", 9)]) == (
        [("dsa", 2)], ["DSA: 2 new to come today (2 of 9 already shown; 6 still settling, limit 8)"])


def test_plan_normalizes_kinds_and_numbers():
    key = lambda k: k   # noqa: E731
    assert drill_core.plan(["tensors", "dsa", "code"], 3, make=key) == [("code", 3), ("dsa", 3)]
    assert drill_core.plan("dsa", 2, make=key) == [("dsa", 2)]
    assert drill_core.plan(["dsa", "ml"], {"tensors": 5, "dsa": "2"}, make=key) == [("dsa", 2), ("ml", 0)]
    assert drill_core.plan(["dsa"], {"dsa": 2.7}, make=key) == [("dsa", 2)]
    assert drill_core.plan(["ml", "dsa"], 0, make=key) == [("ml", 0), ("dsa", 0)]
    assert drill_core.plan(["dsa"], {"dsa": 1, "code": 4}, make=key) == [("dsa", 1)]
    assert drill_core.plan(list(cell_cards.ALL), {"tensors": 1}, make=key) == [
        ("code", 1), ("lean", 0), ("dsa", 0), ("ml", 0), ("shader", 0), ("rust", 0), ("math", 0)]
    with pytest.raises(ValueError) as e:
        drill_core.plan(["dsa"], {"bogus": 1}, make=key)
    assert str(e.value) == "No card kind named 'bogus'. The kinds are: tensors, lean, dsa, ml, shader, rust, math."
    with pytest.raises(ValueError) as e:
        drill_core.plan(["shaders"], 1, make=key)
    assert str(e.value) == "No card kind named 'shaders'. The kinds are: tensors, lean, dsa, ml, shader, rust, math."
    # PINNED BUG: the same mistake gets the other list of names (the engine's keys, "code" not "tensors") from kind().
    with pytest.raises(ValueError) as e:
        drill_core.kind("bogus")
    assert str(e.value) == "No card kind named 'bogus'. The kinds are: code, lean, dsa, ml, shader, rust, math."


def test_unseen_line_on_the_wire(world):
    w = world
    line = drill_core.unseen_line([drill_core.kind(k) for k in drill_core.KEYS])
    assert line == "Not yet seen: Tensors 1 · Lean 0 · DSA 10 · ML 2 · Shaders 0 · Rust 0 · Math 0 (today's new cards included)."
    # Each kind's own search, which is not card_load's: Tensors by tag with no deck, Lean with no deck at all.
    assert queries(w.fake) == [
        "note:exec-python-v1 tag:exec::python is:new -is:suspended",
        "note:exec-lean-v1 is:new -is:suspended",
        CELL_NEW, ML_NEW,
        '"deck:Boot Camp::Graphics" note:exec-cell-v1 tag:exec::wgsl is:new -is:suspended',
        '"deck:Boot Camp::Rust" note:exec-cell-v1 tag:exec::rust is:new -is:suspended',
        '"deck:Boot Camp::Math" note:exec-cell-v1 tag:exec::math is:new -is:suspended']
    # Unseen counts every new card, held ones too: DSA 10 here, while the drill can bring in 4.


def test_unseen_line_leaves_out_a_kind_that_cannot_say():
    class Says(drill_core.Kind):
        def __init__(self, key, n):
            self.key, self.n = key, n

        def unseen(self):
            if isinstance(self.n, Exception):
                raise self.n
            return self.n
    assert drill_core.unseen_line([Says("dsa", 3), Says("ml", None), Says("code", RuntimeError("x")), Says("odd", 0)]) == \
        "Not yet seen: DSA 3 · odd 0 (today's new cards included)."
    assert drill_core.unseen_line([Says("dsa", None)]) == ""
    assert drill_core.unseen_line([]) == ""


# ======================================================================================
# 4. The hold (tools/card_hold.py, schedule.stale)
# ======================================================================================

def test_finished_on_the_tree(world):
    got = {k: card_hold.finished(k) for k in ("arrays/01", "arrays/02", "arrays/03", "arrays/04", "arrays/05", "arrays/06",
                                              "cnns/01", "cnns/02", "cnns/03", "cnns/04", "graphs/03", "nowhere/01")}
    assert got == {"arrays/01": True, "arrays/02": True, "arrays/03": False, "arrays/04": False, "arrays/05": True,
                   "arrays/06": False, "cnns/01": True, "cnns/02": False, "cnns/03": False, "cnns/04": False,
                   "graphs/03": True, "nowhere/01": False}
    assert world.fake.calls == []        # finished never asks Anki


def test_finished_reads_only_the_dsa_way_for_arrays(world):
    """A lesson-style notebook in arrays/ isn't read: arrays is the DSA family (tracker.SUBJECTS)."""
    from char_counts_support import lesson_notebook
    lesson_notebook(world.root / "arrays" / "07-heap.ipynb", [True], "Arrays 7: heaps")
    assert card_hold.finished("arrays/07") is False
    lesson_notebook(world.root / "graphs" / "04-dfs.ipynb", [True, True], "Graphs 4: depth first")
    assert card_hold.finished("graphs/04") is True


def test_released_asks_anki_for_the_notebooks_cards(world):
    w = world
    got = {k: card_hold.released(k) for k in ("arrays/01", "arrays/03", "arrays/05", "graphs/03", "cnns/01")}
    assert got == {"arrays/01": True, "arrays/03": False, "arrays/05": False, "graphs/03": True, "cnns/01": True}
    # Unfinished notebooks never reach the stale check; finished ones ask for their counts.
    assert queries(w.fake) == counts_of("arrays/01") + counts_of("arrays/05") + counts_of("graphs/03") + counts_of("cnns/01")


def test_stale_is_21_days_after_the_latest_pass(world):
    unshown = lambda key: schedule.Cards(2, 0, 0)   # noqa: E731
    d = date.fromisoformat(LONG_AGO)
    from datetime import timedelta
    assert schedule.STALE_DAYS == 21
    assert schedule.stale("arrays/05", d + timedelta(days=20), unshown) is False
    assert schedule.stale("arrays/05", d + timedelta(days=21), unshown) is True
    assert schedule.stale("arrays/05", d + timedelta(days=21), lambda k: schedule.Cards(2, 1, 0)) is False   # started
    assert schedule.stale("arrays/05", d + timedelta(days=21), lambda k: schedule.Cards(0, 0, 0)) is False   # no cards
    assert schedule.stale("arrays/05", d + timedelta(days=21), lambda k: None) is False
    assert schedule.stale("arrays/09", d + timedelta(days=99), unshown) is False                       # no notebook
    assert schedule.stale("nowhere/01", d + timedelta(days=99), unshown) is False                      # no index.yaml
    # Not finished and reset: stale() itself treats every notebook as finished; the reset date is its pass.
    assert schedule.stale("arrays/04", d + timedelta(days=21), unshown) is True
    assert schedule.stale("arrays/04", d + timedelta(days=21), unshown, committed=lambda p: d + timedelta(days=5)) is False
    # No completed date and no reset: never stale.
    assert schedule.stale("arrays/03", date(2099, 1, 1), unshown) is False
    assert world.fake.calls == []


def test_stale_by_default_asks_anki(world):
    assert schedule.stale("arrays/05") is True        # today; Anki: 2 cards, none shown; completed in 2000
    assert queries(world.fake) == counts_of("arrays/05")


def test_split_waiting_on_held_line_pure():
    tags = {1: ["nb::cnns/01"], 2: ["nb::cnns/02"], 3: [], 4: ["nb::cnns/02", "nb::cnns/01"], 5: ["nb::zz/01"]}
    asked = []
    done = {"cnns/01": True, "cnns/02": False, "zz/01": False}

    def finished(key):
        asked.append(key)
        return done[key]
    free, held = card_hold.split([1, 2, 3, 4, 5], tags.__getitem__, finished)
    assert free == [1, 4]                     # 4 names two notebooks: the first in sorted order wins
    assert held == Counter({"cnns/02": 1, card_hold.NO_NOTEBOOK: 1, "zz/01": 1})
    assert asked == ["cnns/01", "cnns/02", "zz/01"]
    assert card_hold.waiting_on([], finished) == "no notebook"
    assert card_hold.held_line("ML", held) == (
        "Held back: 3 new ML card(s) waiting for their notebooks (1 on cnns/02, 1 with no notebook yet, 1 on zz/01).")
    assert card_hold.held_line("DSA", Counter({"drafted::arrays/01": 2, "arrays/03": 1})) == (
        "Held back: 1 new DSA card(s) waiting for their notebooks (1 on arrays/03). "
        "Held back: 2 drafted DSA card(s) until each exercise card of their notebook has passed once (2 on arrays/01).")
    assert card_hold.held_line("DSA", Counter({"drafted::arrays/01": 2})) == (
        "Held back: 2 drafted DSA card(s) until each exercise card of their notebook has passed once (2 on arrays/01).")
    assert card_hold.notebook_of(["nb::b/02", "nb::a/01"]) == "a/01"


def test_exercises_first_pure_for_arrays_and_ml_style():
    ex, dr = "src::notebook-exercise", "src::notebook::arrays-01"
    tags = {1: ["nb::arrays/01", dr], 2: ["nb::arrays/01", ex], 3: ["nb::cnns/01"], 4: ["nb::cnns/01", "src::notebook::cnns-01"],
            5: ["src::notebook::x-01"], 6: ["nb::arrays/02", dr]}
    groups = [("dsa/arrays/01-walk", [1, 2]), ("cnns/01", [3, 4]), ("", [5]), ("dsa/arrays/02-pairs", [6])]
    asked = []
    out, held = card_hold.exercises_first(groups, tags.__getitem__, lambda key: asked.append(key) or key == "cnns/01")
    # An ML card with no src:: tag at all is an exercise card; a drafted card is keyed by its nb:: tag, not its src::.
    assert out == [("dsa/arrays/01-walk", [2]), ("cnns/01", [3, 4]), ("", [5])]
    assert held == Counter({"drafted::arrays/01": 1, "drafted::arrays/02": 1})
    assert asked == ["arrays/01", "cnns/01", "arrays/02"]


def test_new_and_released_by_notebook_end_to_end(world):
    w = world
    groups = cell_cards.new_by_notebook()
    assert [(s, names(w, cs)) for s, cs in groups] == [
        ("dsa/arrays/01-walk", ["new_a", "new_b", "drafted_01"]),
        ("dsa/arrays/02-pairs", ["drafted_02"]),
        ("dsa/arrays/03-window", ["new_03"]),
        ("dsa/arrays/04-spiral", ["new_04"]),
        ("dsa/arrays/05-stack", ["new_05a", "new_05b"]),
        ("dsa/arrays/06-reverse", ["no_nb"]),
        ("dsa/graphs/03-bfs", ["graphs_03"])]
    assert queries(w.fake) == [CELL_NEW]
    w.fake.calls.clear()
    groups, held = cell_cards.released_by_notebook()
    assert [(s, names(w, cs)) for s, cs in groups] == [
        ("dsa/arrays/01-walk", ["new_a", "new_b"]),
        ("dsa/arrays/02-pairs", ["drafted_02"]),
        ("dsa/graphs/03-bfs", ["graphs_03"])]
    assert held == Counter({"arrays/05": 2, "arrays/03": 1, "arrays/04": 1, "no notebook": 1, "drafted::arrays/01": 1})
    assert [a for a, _ in w.fake.calls] == [
        "findCards", "cardsInfo", "cardsInfo", "notesInfo"] + ["findCards"] * 12 + [
        "cardsInfo", "notesInfo", "findCards", "getReviewsOfCards", "findCards", "getReviewsOfCards"]
    assert queries(w.fake) == [CELL_NEW] + counts_of("arrays/01") + counts_of("arrays/02") + counts_of("arrays/05") + \
        counts_of("graphs/03") + [
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell "tag:nb::arrays/01" -is:suspended -tag:src::notebook::*',
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell "tag:nb::arrays/02" -is:suspended -tag:src::notebook::*']


def test_released_by_notebook_for_ml(world):
    w = world
    groups, held = cell_cards.released_by_notebook(ML_DECK)
    # Grouped by Source, held by tag: both cards are cnns/01's by tag, so a cnns/02 group comes in too.
    assert [(s, names(w, cs)) for s, cs in groups] == [("ARENA 0.2, residual networks", ["ml_new_arena"]),
                                                      ("cnns/02-pooling, *CNNs 2: pooling*", ["ml_new_tag_other"])]
    assert held == Counter()
    assert queries(w.fake) == [ML_NEW] + counts_of("cnns/01")


def test_waiting_lines(world):
    assert cell_cards.waiting_line() == (
        "New DSA cards come in this order: arrays 01 (2) · arrays 02 (1) · graphs 03 (1). "
        "Waiting for their notebook to be finished: arrays 03 (1) · arrays 04 (1) · arrays 05 (2) · no notebook yet (1); "
        "Drafted cards waiting for each exercise card of their notebook to pass once: arrays 01 (1)")
    # PINNED BUG: an ML Source with no notebook path is shown whole as the group's name.
    assert cell_cards.waiting_line(ML_DECK) == "New ML cards come in this order: ARENA 0.2, residual networks (1) · cnns 02 (1)"


def test_waiting_line_when_nothing_can_come(world):
    w = world
    for name in ("new_a", "new_b", "drafted_02", "graphs_03"):
        w.fake.on_suspend([w.ids[name]])
    # Suspending arrays/01's two unpassed exercise cards releases its drafted card: suspended ones aside.
    assert cell_cards.waiting_line() == (
        "New DSA cards come in this order: arrays 01 (1). Waiting for their notebook to be finished: arrays 03 (1) · "
        "arrays 04 (1) · arrays 05 (2) · no notebook yet (1)")
    w.fake.on_suspend([w.ids["drafted_01"]])
    assert cell_cards.waiting_line() == (
        "No new DSA cards can come yet. Waiting for their notebook to be finished: arrays 03 (1) · arrays 04 (1) · "
        "arrays 05 (2) · no notebook yet (1)")


def test_drafted_cards_come_once_every_exercise_card_has_passed(world):
    w = world
    for name in ("new_a", "new_b", "learn_today", "relearn_3", "relearn_10", "young_3", "review_7", "review_30",
                 "buried_3", "susp_review_2", "easy_today"):
        if not any(r["cid"] == w.ids[name] and r["ease"] >= 3 for r in w.fake.revlog):
            w.fake.review(w.ids[name], 3)
    groups, held = cell_cards.released_by_notebook()
    assert [(s, names(w, cs)) for s, cs in groups] == [("dsa/arrays/01-walk", ["drafted_01"]),
                                                      ("dsa/arrays/02-pairs", ["drafted_02"]),
                                                      ("dsa/graphs/03-bfs", ["graphs_03"])]
    assert held == Counter({"arrays/05": 2, "arrays/03": 1, "arrays/04": 1, "no notebook": 1})


# ======================================================================================
# 5. The day's new cards end to end: start(new=...) and start_today()
# ======================================================================================

def head(out: str) -> list[str]:
    """The printed lines up to the first card, and the queue's size line."""
    lines = out.splitlines()
    cut = next(i for i, l in enumerate(lines) if l.startswith("Not yet seen")) + 1
    return lines[:cut] + [l for l in lines if l.startswith("(") and "more after this" in l]


def test_start_with_a_mapping(world, capsys):
    w = world
    w.mp.setitem(wip.LIMITS, "DSA", 8)
    cell_cards.start(new={"dsa": 4, "ml": 2, "tensors": 3}, kinds=["dsa", "ml", "code"])
    assert head(capsys.readouterr().out) == [
        "DSA: 2 new to come today (2 of 4 already shown)",
        "",
        "Held back: 5 new DSA card(s) waiting for their notebooks (1 on arrays/03, 1 on arrays/04, 2 on arrays/05, "
        "1 with no notebook yet). Held back: 1 drafted DSA card(s) until each exercise card of their notebook has "
        "passed once (1 on arrays/01).",
        "Not yet seen: DSA 10 · ML 2 · Tensors 1 (today's new cards included).",
        "(6 more after this. Write it in a %%submit cell.)"]
    # 7 cards: DSA review_7 and review_30 due, new_a and new_b; ML both new; Tensors t_new.
    q = queries(w.fake)
    assert q[:6] == [f"{DSA_BASE} introduced:1", f"{DSA_BASE} -is:new -is:suspended prop:ivl<7",
                     f"{ML_BASE} introduced:1", f"{ML_BASE} -is:new -is:suspended prop:ivl<7",
                     f"{TENSORS_BASE} introduced:1", f"{TENSORS_BASE} -is:new -is:suspended prop:ivl<7"]
    assert q[6:] == [
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:due', CELL_NEW,
        *counts_of("arrays/01"), *counts_of("arrays/02"), *counts_of("arrays/05"), *counts_of("graphs/03"),
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell "tag:nb::arrays/01" -is:suspended -tag:src::notebook::*',
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell "tag:nb::arrays/02" -is:suspended -tag:src::notebook::*',
        '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:due', ML_NEW, *counts_of("cnns/01"),
        "note:exec-python-v1 tag:exec::python is:due", "note:exec-python-v1 tag:exec::python is:new -is:suspended",
        *counts_of("cnns/01"),                                    # asked again: no cache across kinds
        CELL_NEW, ML_NEW, "note:exec-python-v1 tag:exec::python is:new -is:suspended",
        f"cid:{w.ids['review_7']} is:due"]


def test_start_with_one_number_for_dsa(world, capsys):
    cell_cards.start(new=3)
    assert head(capsys.readouterr().out) == [
        "DSA: 1 new to come today (2 of 3 already shown)",
        "",
        "Held back: 5 new DSA card(s) waiting for their notebooks (1 on arrays/03, 1 on arrays/04, 2 on arrays/05, "
        "1 with no notebook yet). Held back: 1 drafted DSA card(s) until each exercise card of their notebook has "
        "passed once (1 on arrays/01).",
        "Not yet seen: DSA 10 (today's new cards included).",
        "(2 more after this. Write it in a %%submit cell.)"]


def test_start_a_second_time_brings_no_fresh_batch(world, capsys):
    """The number is the day's: with 2 DSA cards already first shown today, new=2 brings none."""
    cell_cards.start(new=2)
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "DSA: no new to come today (2 of 2 already shown)"
    assert "(1 more after this." in out             # the two due reviews only
    assert "Held back" not in out                    # the hold isn't asked when no new cards are taken


def test_start_with_a_negative_number(world, capsys):
    cell_cards.start(new=-1)
    # PINNED BUG: a negative number slips past wip_cap (n > 0 only) and slices the released cards [:-1]:
    # three new cards (new_a, new_b, drafted_02) come in with the two due reviews, instead of none.
    out = capsys.readouterr().out
    assert out.splitlines()[0].startswith("Held back: 5 new DSA card(s)")
    assert "(4 more after this. Write it in a %%submit cell.)" in out


def test_start_refuses_an_unknown_kind_before_asking_anki(world, capsys):
    cell_cards.start(new={"dsa": 1, "graphics": 2}, kinds=["dsa"])
    assert capsys.readouterr().out == "No card kind named 'graphics'. The kinds are: tensors, lean, dsa, ml, shader, rust, math.\n"
    assert world.fake.calls == []


def test_held_line_names_a_kind_by_its_key_outside_the_cell_kinds(world, capsys):
    """The cell kinds say "DSA"/"ML"; the one-line cards say "code", the drill's own key."""
    w = world
    from char_counts_support import code_note
    code_note(w.fake, "t.eye(2)", ["exec::python", "nb::cnns/02"])
    w.fake.calls.clear()
    cell_cards.start(new={"tensors": 2}, kinds=["tensors"])
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "Held back: 1 new code card(s) waiting for their notebooks (1 on cnns/02)."
    assert out[1] == "Not yet seen: Tensors 2 (today's new cards included)."


def day_file(w, text):
    d = date.today()
    path = w.private / f"{d.year}" / f"{d.month:02d}" / f"{d.day:02d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


ALL_UNSEEN = "Not yet seen: Tensors 1 · Lean 0 · DSA 10 · ML 2 · Shaders 0 · Rust 0 · Math 0 (today's new cards included)."
HELD_DSA = ("Held back: 5 new DSA card(s) waiting for their notebooks (1 on arrays/03, 1 on arrays/04, 2 on arrays/05, "
            "1 with no notebook yet). Held back: 1 drafted DSA card(s) until each exercise card of their notebook has "
            "passed once (1 on arrays/01).")


def test_start_today_reads_the_plus_n_lines(world, capsys):
    w = world
    day_file(w, "## Givens\n\n- [ ] Anki review:\n  - [x] Tensors: 2 + 1, 3 done\n  - [ ] DSA: 5 + 4\n  - [ ] ML: 1 + 0\n"
                "- [ ] MathAcademy:\n")
    assert cell_cards.today_numbers() == {"tensors": 1, "dsa": 4, "ml": 0}
    cell_cards.start_today()
    assert head(capsys.readouterr().out) == [
        "DSA: 2 new to come today (2 of 4 already shown)", "", HELD_DSA, ALL_UNSEEN,
        "(4 more after this. Write it in a %%submit cell.)"]
    q = queries(w.fake)
    assert q[:4] == [f"{TENSORS_BASE} introduced:1", f"{TENSORS_BASE} -is:new -is:suspended prop:ivl<7",
                     f"{DSA_BASE} introduced:1", f"{DSA_BASE} -is:new -is:suspended prop:ivl<7"]
    # ML asked for 0: never counted; Lean and Math due() are silenced in tests (conftest).
    assert f"{ML_BASE} introduced:1" not in q


def test_start_today_reads_the_older_start_call(world, capsys):
    w = world
    day_file(w, '## Givens\n\n- [ ] Anki review: `start(new={"dsa": 3, "ml": 1}, kinds=ALL, mix=True)`\n  - [ ] DSA:\n')
    assert cell_cards.today_numbers() == {"dsa": 3, "ml": 1}
    cell_cards.start_today()
    assert head(capsys.readouterr().out) == [
        "DSA: 1 new to come today (2 of 3 already shown)", "", HELD_DSA, ALL_UNSEEN,
        "(3 more after this. Write it in a %%submit cell.)"]


def test_start_today_without_numbers(world, capsys):
    cell_cards.start_today()
    out = capsys.readouterr().out
    assert out.splitlines()[:3] == ["No card numbers in today's day file (standup writes them), so only due cards come up.", "",
                                    ALL_UNSEEN]
    assert "(1 more after this." in out
    assert not any("introduced:1" in q or "prop:ivl<7" in q for q in queries(world.fake))


def test_day_file_numbers_parsing():
    rows = "## Givens\n\n- [ ] Anki review:\n  - [ ] DSA: 5 + 2\n  - [ ] Foo: 1 + 9\n  - [ ] ML: 3\n  - [ ] Lean: 1 + 1\n"
    # PINNED BUG: a kind line with no `+ N` ends the reading, so every kind after it gets no number.
    assert day_cards.numbers(rows) == {"dsa": 2}
    assert day_cards.numbers("- [x] Anki review\n  - [X] Shaders: 0 + 2\n  - [ ] Rust:3+1\n") == {"shader": 2, "rust": 1}
    assert day_cards.numbers("- [ ] Anki review: `start(new={'dsa': 2})`\n") == {"dsa": 2}
    assert day_cards.numbers("- [ ] Anki review: `start(new={dsa: 2})`\n") is None
    assert day_cards.numbers("- [ ] Anki review:\n  - [ ] DSA: 5 + 0\n") == {"dsa": 0}
    assert day_cards.as_call({"tensors": 1, "dsa": 4}) == 'start(new={"tensors": 1, "dsa": 4}, kinds=ALL, mix=True)'


# ======================================================================================
# 6. The schedule (tools/schedule.py) on the tree
# ======================================================================================

def statuses(found):
    return {nb.key: (nb.status, schedule.status_text(nb), nb.started, nb.stale) for nbs in found.values() for nb in nbs}


def test_plan_view_locked_with_the_collections_counts(world):
    found = schedule.plan(world.root, TODAY, schedule.read_counts(card_load.anki))
    assert list(found) == ["arrays", "cnns", "graphs"]
    assert statuses(found) == {
        "arrays/01": ("settling", "settling (2 of 11 settled)", False, False),
        "arrays/02": ("settling", "settling (0 of 2 settled)", False, False),
        "arrays/03": ("locked", "locked", True, False),
        "arrays/04": ("locked", "locked", True, False),
        "arrays/05": ("redo first", "redo first", False, True),
        "cnns/01": ("settling", "settling (1 of 5 settled)", False, False),
        "cnns/02": ("locked", "locked", True, False),
        "cnns/03": ("locked", "locked", False, False),
        "graphs/03": ("settling", "settling (0 of 1 settled)", False, False)}
    assert schedule.waiting(found) == 11
    assert schedule.view(found) == ["Arrays 3 unlocks when Arrays 1–2 settle (2 of 13 settled).",
                                    "CNNs 2 unlocks when CNNs 1 settles (1 of 5 settled).",
                                    "Graphs: every notebook finished; 0 of 1 cards settled."]
    assert schedule.locked(found) == ["arrays/03-window.ipynb", "arrays/04-spiral.ipynb", "cnns/02-pooling.ipynb",
                                      "cnns/03-strides.ipynb"]
    assert schedule.shared_line(found) == ""


SETTLED_COUNTS = {"arrays/01": schedule.Cards(10, 10, 8), "arrays/02": schedule.Cards(2, 2, 2),
                  "arrays/05": schedule.Cards(2, 0, 0), "cnns/01": schedule.Cards(5, 5, 4)}


def test_plan_opens_the_next_notebook_once_the_ones_before_settle(world):
    found = schedule.plan(world.root, TODAY, SETTLED_COUNTS)
    got = statuses(found)
    assert got["arrays/01"][:2] == ("settled", "settled (8 of 10)")          # 80% exactly settles
    assert got["arrays/03"][:2] == ("next in", "next in")
    assert got["arrays/04"][:2] == ("locked", "locked")
    assert got["arrays/05"][:2] == ("redo first", "redo first")
    assert got["cnns/02"][:2] == ("next in", "next in")
    assert got["cnns/03"][:2] == ("locked", "locked")
    assert got["graphs/03"][:2] == ("no cards", "no cards")
    assert schedule.view(found) == ["Arrays 3 is next.", "CNNs 2 is next.", "Graphs: every notebook finished; 0 of 0 cards settled."]
    almost = dict(SETTLED_COUNTS, **{"cnns/01": schedule.Cards(5, 5, 3)})   # 60%: not settled
    assert schedule.view(schedule.plan(world.root, TODAY, almost))[1] == "CNNs 2 unlocks when CNNs 1 settles (3 of 5 settled)."


def test_plan_an_unfinished_reset_notebook_next_in_line_is_redo_first(world):
    done = {"arrays/01", "arrays/02", "arrays/03", "arrays/05", "cnns/01", "graphs/03"}
    counts = dict(SETTLED_COUNTS, **{"arrays/03": schedule.Cards(1, 1, 1), "arrays/04": schedule.Cards(1, 0, 0)})
    found = schedule.plan(world.root, TODAY, counts, finished=done.__contains__)
    got = statuses(found)
    assert got["arrays/03"][:2] == ("settled", "settled (1 of 1)")
    assert got["arrays/04"] == ("redo first", "redo first", True, False)
    assert got["arrays/05"][:2] == ("redo first", "redo first")      # finished and stale, behind an unsettled one
    assert schedule.view(found)[0] == "Arrays 4: redo first, from blank."
    assert schedule.locked(found) == ["cnns/03-strides.ipynb"]
    assert schedule.waiting(found) == 3                              # arrays/04 (reset) 1 + arrays/05 2


def test_plan_over_the_shared_limit(world):
    over = dict(SETTLED_COUNTS, **{"graphs/03": schedule.Cards(80, 0, 0)})
    found = schedule.plan(world.root, TODAY, over)
    assert schedule.waiting(found) == 82
    # Both next notebooks are started (in-progress in index.yaml), so they stay open.
    assert statuses(found)["arrays/03"][:2] == ("next in", "next in")
    assert schedule.shared_line(found) == (
        "All series: new notebooks wait until waiting cards drop to 70 (82 now). Meanwhile: card catch-up in the drill; "
        "redo from blank: Arrays 5; finish what's started: Arrays 3, CNNs 2.")
    assert schedule.view(found) == [schedule.shared_line(found), "Arrays 3 is next (started, so it stays open).",
                                    "CNNs 2 is next (started, so it stays open).",
                                    "Graphs: every notebook finished; 0 of 80 cards settled."]
    # Not started: locked with the reason.
    found = schedule.plan(world.root, TODAY, over, started=lambda *a: False)
    assert statuses(found)["arrays/03"][:2] == ("locked", "locked (cards waiting 82 of 70)")
    assert schedule.view(found)[1:3] == ["Arrays 3 is next once waiting cards drop to 70.", "CNNs 2 is next once waiting cards drop to 70."]
    assert schedule.locked(found) == ["arrays/03-window.ipynb", "arrays/04-spiral.ipynb", "cnns/02-pooling.ipynb",
                                      "cnns/03-strides.ipynb"]


def test_plan_with_its_own_limit_and_view_with_the_default(world):
    found = schedule.plan(world.root, TODAY, SETTLED_COUNTS, started=lambda *a: False, limit=1)
    assert schedule.waiting(found) == 2
    assert statuses(found)["arrays/03"][:2] == ("locked", "locked (cards waiting 2 of 1)")
    # PINNED BUG: view() and shared_line() read WAITING_LIMIT, not the limit plan() was given: no "All series"
    # line, and the locked line names 70.
    assert schedule.view(found) == ["Arrays 3 is next once waiting cards drop to 70.",
                                    "CNNs 2 is next once waiting cards drop to 70.",
                                    "Graphs: every notebook finished; 0 of 0 cards settled."]


def test_schedule_main_on_the_tree(world, capsys):
    assert schedule.main() == 0
    assert capsys.readouterr().out == (
        "Arrays 3 unlocks when Arrays 1–2 settle (2 of 13 settled).\n"
        "CNNs 2 unlocks when CNNs 1 settles (1 of 5 settled).\n"
        "Graphs: every notebook finished; 0 of 1 cards settled.\n"
        "Locked: arrays/03-window.ipynb arrays/04-spiral.ipynb cnns/02-pooling.ipynb cnns/03-strides.ipynb\n")
    assert [a for a, _ in world.fake.calls] == ["findNotes", "notesInfo", "cardsInfo"]


def test_schedule_constants():
    assert (schedule.SETTLED_DAYS, card_load.SETTLED_DAYS, notebook_cards.SETTLED_DAYS) == (7, 7, 7)
    assert (schedule.SETTLE_SHARE, schedule.STALE_DAYS, schedule.NEW_PER_DAY_TARGET, schedule.WAITING_LIMIT) == (0.8, 21, 10, 70)


# ======================================================================================
# 7. The today page: cards by notebook, by Source and by nb:: tag
# ======================================================================================

TABLE_HEAD = ["## Cards by notebook", ""]
FOOT = ("Learning means shown but not yet at a 7-day interval; settled means at 7 days or more. Status is the notebook's "
        "place in its series (tools/schedule.py): the next notebook unlocks once every card of the ones before it is shown "
        "and 80% are settled; a finished notebook whose cards haven't started in 21 days is redone first.")


def test_today_cards_by_notebook_with_anki_counts(world):
    w = world
    w.mp.setattr(today, "_counts", REAL_TODAY_COUNTS)
    w.mp.setattr(notebook_cards, "_fetch", REAL_NOTEBOOK_FETCH)
    rows, _ = tracker.collect(w.root, None, None, None)
    text = today.by_notebook(w.root, TODAY, day_cards.as_call({"dsa": 4}), rows, None)
    assert text == "\n".join([
        *TABLE_HEAD,
        "New DSA cards come next from Arrays 1: walking an array (3 waiting). 9 DSA cards wait in all, about 3 days at 4 "
        "new a day. Arrays 1: walking an array is done, so its cards are ready. Then Arrays 2: pairs (1).",
        "",
        "| Notebook | Exercises | Cards | Not yet shown | Learning | Settled | Due today | Status |",
        "|---|---|---|---|---|---|---|---|",
        "| Arrays 1: walking an array | 2 of 2 | 11 | 3 | 6 | 2 | 5 | settling (2 of 11 settled) |",
        "| Arrays 2: pairs | 3 of 3 | 2 | 1 | 1 | 0 | 0 | settling (0 of 2 settled) |",
        "| Arrays 3: windows | 1 of 2 | 1 | 1 | 0 | 0 | 0 | locked |",
        "| Arrays 4: spirals | 0 of 2 | 1 | 1 | 0 | 0 | 0 | locked |",
        "| Arrays 5: stacks | 1 of 1 | 2 | 2 | 0 | 0 | 0 | redo first |",
        "| arrays/06-reverse | — | 1 | 1 | 0 | 0 | 0 |  |",
        # PINNED BUG: one row, two definitions: the Cards column counts by Source (1), the Status by nb:: tag (5).
        "| CNNs 1: layers | 2 of 2 | 1 | 0 | 0 | 1 | 0 | settling (1 of 5 settled) |",
        "| CNNs 2: pooling | 1 of 3 | 1 | 1 | 0 | 0 | 0 | locked |",
        "| Graphs 3: breadth first | — | 1 | 1 | 0 | 0 | 0 | settling (0 of 1 settled) |",
        "| Other sources (ARENA preparation, tutorials) | — | 3 | 2 | 1 | 0 | 0 |  |",
        "",
        FOOT,
        "",
        "**What unlocks next, by series:**",
        "",
        "- Arrays 3 unlocks when Arrays 1–2 settle (2 of 13 settled).",
        "- CNNs 2 unlocks when CNNs 1 settles (1 of 5 settled).",
        "- Graphs: every notebook finished; 0 of 1 cards settled.",
        ""])
    # The lead's "9 DSA cards wait" (Source arrays/*, held ones too) is a fifth count: unseen says DSA 10,
    # card_load's waiting column 10, and the drill can bring in 4.


def test_today_cards_by_notebook_when_the_schedule_falls_back_to_sources(world):
    """Anki read for the table (notebook_cards) but not for the schedule: the schedule then runs on the
    Source counts, and the statuses change with it."""
    w = world
    w.mp.setattr(notebook_cards, "_fetch", REAL_NOTEBOOK_FETCH)
    rows, _ = tracker.collect(w.root, None, None, None)
    text = today.by_notebook(w.root, TODAY, "", rows, None)
    lines = text.splitlines()
    assert lines[2] == ("New DSA cards come next from Arrays 1: walking an array (3 waiting). 9 DSA cards wait in all. "
                        "Arrays 1: walking an array is done, so its cards are ready. Then Arrays 2: pairs (1).")
    # PINNED BUG: by Source cnns/01 is settled (1 of 1), so CNNs 2 is "next in" here and "locked" when Anki
    # answers the schedule's own read (the test above): the same page flips with which read failed.
    assert [l for l in lines if l.startswith("| CNNs")] == [
        "| CNNs 1: layers | 2 of 2 | 1 | 0 | 0 | 1 | 0 | settled (1 of 1) |",
        "| CNNs 2: pooling | 1 of 3 | 1 | 1 | 0 | 0 | 0 | next in |"]
    assert lines[-3:] == ["- Arrays 3 unlocks when Arrays 1–2 settle (2 of 13 settled).", "- CNNs 2 is next.",
                          "- Graphs: every notebook finished; 0 of 1 cards settled."]


def test_today_page_marks_locked_notebooks(world):
    w = world
    text = ("## Givens\n\n- [ ] Anki review:\n  - [ ] DSA: 5 + 4\n  - [x] ML: 1 + 0, 1 done\n\n## Deep\n\n"
            "- [ ] `arrays/03-window.ipynb`: the second window\n- [x] `cnns/02-pooling.ipynb`\n- [ ] `cnns/03-strides.ipynb`\n")
    plan = today.day_plan(text)
    assert plan["start"] == 'start(new={"dsa": 4, "ml": 0}, kinds=ALL, mix=True)'
    rows, _ = tracker.collect(w.root, None, None, None)
    started, waiting = today.unfinished(w.root, rows)
    sched = schedule.plan(w.root, TODAY, schedule.read_counts(card_load.anki))
    assert today.page(TODAY, plan, started, waiting, w.root, sched) == "\n".join([
        "# Wednesday, December 23", "", "Take these in order. Each link opens here, in this JupyterLab.", "",
        "## 1. The drill", "", "[Every card that is due, mixed](tools/drill.ipynb)", "",
        "- [ ] DSA: 5 + 4", "- [x] ML: 1 + 0, 1 done", "",
        "## 2. MathAcademy", "", "[MathAcademy](https://mathacademy.com/learn)", "",
        "## 3. Today's notebooks", "",
        # PINNED BUG: an item written "`path`: words" keeps its colon, and the page adds another.
        "- [ ] [Arrays 3: windows](arrays/03-window.ipynb): : the second window (locked)",
        "- [x] [CNNs 2: pooling](cnns/02-pooling.ipynb)",
        "- [ ] [CNNs 3: strides](cnns/03-strides.ipynb) (locked)",
        "", "## Started, not finished", "",
        "Nothing: everything started is finished or on today's list.",
        "", "Not started and locked: 2 (what unlocks them is below).", ""])


# ======================================================================================
# 8. card_load: render and main
# ======================================================================================

def kind_counts(**given):
    out = {label: card_load.Counts() for label, _, _ in card_load.KINDS}
    out.update(given)
    return out


def acts(**pace):
    out = {label: card_load.Activity() for label, _, _ in card_load.KINDS}
    out.update({k: card_load.Activity(drill_days=5, new_per_day=v) for k, v in pace.items()})
    return out


GOOD_WEEK = card_load.Activity(drill_days=5, new_per_day=4.0, answers_per_day=40, min_per_day=30, sec_per_answer=45,
                               reviews=100, learning_share=0.25, settled=25, clean_settled=0.9, clean_young=0.6)
SPREAD = dict(Tensors=card_load.Counts(20, 8, 0, 0, [0] * 7, 3), DSA=card_load.Counts(30, 12, 0, 0, [0] * 7, 15),
              ML=card_load.Counts(10, 6, 0, 0, [0] * 7, 12))


def test_render_suggestion_cut_by_room_and_not_handed_on():
    out = card_load.render(kind_counts(**SPREAD), acts(Tensors=2.0, DSA=1.5, ML=0.5), GOOD_WEEK, 120, waiting=50)
    assert out.splitlines()[5:] == [
        "",
        "Room to add: 90% of settled cards right first try and about 30 of 120 minutes used. Add a quarter more.",
        "Waiting from finished notebooks: 50 cards, within the limit of 70.",
        "Suggested new today: 4 (Tensors 4)",
        "No new cards while at the WIP limit: DSA (15 unsettled of 15).",
        "Room under the WIP limit: Tensors 12 · DSA 0 · ML 3",
        "At 4 a day the 26 new cards in Anki (held ones too) last about 6 days.",
        "Of about 40 answers a day, 25% were learning steps (new cards and misses repeated the same day) and 75% were reviews.",
        "Minutes are estimated from the gaps between answers; the drills log real times from now on.",
        "Next 7 days of scheduled reviews: 0 0 0 0 0 0 0"]
    assert out.splitlines()[:5] == [
        "           seen/total new left       due  next 7d  new/day  answers  min/day  young  settled  slips     wip",
        "Tensors         12/20        8         0        0      2.0        0        0      -        -      -    3/15",
        "DSA             18/30       12         0        0      1.5        0        0      -        -      -   15/15",
        "ML               4/10        6         0        0      0.5        0        0      -        -      -   12/15",
        "All             34/60       26         0        0      4.0       40       30    60%      90%      -      30"]


def test_render_over_the_shared_limit_shares_by_waiting_within_room():
    out = card_load.render(kind_counts(**SPREAD), acts(Tensors=2.0, DSA=1.5, ML=0.5), GOOD_WEEK, 120, waiting=100)
    assert out.splitlines()[6:11] == [
        "Room to add: 90% of settled cards right first try and about 30 of 120 minutes used. Add a quarter more.",
        "Waiting from finished notebooks: 100 cards, over the limit of 70: no new notebook opens, and new cards aim "
        "for 10 a day where a kind has room.",
        "Suggested new today: 10 (Tensors 7, ML 3)",
        "No new cards while at the WIP limit: DSA (15 unsettled of 15).",
        "Room under the WIP limit: Tensors 12 · DSA 0 · ML 3"]


def test_render_brakes_and_budget():
    counts = kind_counts(**SPREAD)
    pace = acts(Tensors=2.0, DSA=1.5, ML=0.5)
    over = card_load.Activity(**{**GOOD_WEEK.__dict__, "min_per_day": 130})
    lines = card_load.render(counts, pace, over, 120, waiting=100).splitlines()
    assert lines[6:9] == [
        "Hold: About 130 min a day lately and 0 min a day of reviews already scheduled, against a 120-minute budget. "
        "Ease off by a quarter.",
        "Waiting from finished notebooks: 100 cards, over the limit of 70: no new notebook opens, and new cards aim "
        "for 10 a day where a kind has room.",
        "Suggested new today: 2 (Tensors 2)"]     # Hold's 3, shared 2/1, then DSA's share cut to its room 0
    no_budget = card_load.render(counts, pace, GOOD_WEEK, None, waiting=None).splitlines()
    assert no_budget[6:8] == ["Room to add: 90% of settled cards right first try and about 30 minutes a day (no budget set). "
                              "Add a quarter more.", "Suggested new today: 4 (Tensors 4)"]
    early = card_load.Activity(**{**GOOD_WEEK.__dict__, "settled": 19})
    assert card_load.render(counts, pace, early, 120, waiting=100).splitlines()[6:9] == [
        "Too early to say: Fewer than 20 reviews of settled cards (last interval 7 days or more) in the window. "
        "The 60% on young cards is a learning curve, not a verdict. Keep your current pace.",
        "Waiting from finished notebooks: 100 cards, over the limit of 70: no new notebook opens, and new cards aim "
        "for 10 a day where a kind has room.",
        "Suggested new today: 10 (Tensors 7, ML 3)"]


def test_render_with_no_new_cards_and_no_wip_counts():
    counts = kind_counts(DSA=card_load.Counts(5, 0, 1, 0, [1, 0, 0, 0, 0, 0, 0], None))
    out = card_load.render(counts, acts(), card_load.Activity(), None, waiting=0).splitlines()
    assert out[1] == "DSA               5/5        0         1        0      0.0        0        0      -        -      -       -"
    assert out[4:] == ["Too early to say: Fewer than 20 reviews of settled cards (last interval 7 days or more) in the window. "
                       "Keep your current pace.",
                       "Waiting from finished notebooks: 0 cards, within the limit of 70.",
                       "No new cards are waiting.",
                       "Next 7 days of scheduled reviews: 1 0 0 0 0 0 0"]


def test_card_load_split_and_backlog_shares():
    assert card_load.split(5, {"A": 3, "B": 1, "C": 0}, {"A": 2, "B": 9, "C": 9}) == {"A": 2, "B": 3, "C": 0}
    assert card_load.split(0, {"A": 3}, {"A": 2}) == {"A": 0}
    assert card_load.split(4, {"A": 1, "B": 1}, {"A": 0, "B": 0}) == {"A": 0, "B": 0}
    assert card_load.backlog_shares("Catch up", 0, {"A": 5}, {"A": 5}) is None
    assert card_load.backlog_shares("Slow down", 0, {"A": 5}, {"A": 5}) is None
    assert card_load.backlog_shares("Hold", 3, {"A": 5}, {"A": 5}) is None
    assert card_load.backlog_shares("Steady", 3, {"A": 20, "B": 5}, {"A": None, "B": 1}) == {"A": 9, "B": 1}
    assert card_load.backlog_shares("Room to add", 14, {"A": 20, "B": 5}, {"A": None, "B": 9}) == {"A": 12, "B": 2}


def test_waiting_line_wording():
    assert card_load.waiting_line(70) == "Waiting from finished notebooks: 70 cards, within the limit of 70."
    assert card_load.waiting_line(71) == ("Waiting from finished notebooks: 71 cards, over the limit of 70: no new notebook "
                                          "opens, and new cards aim for 10 a day where a kind has room.")


def test_waiting_by_notebook_is_hardwired_to_arrays():
    asked = []

    def held(nn):
        asked.append(nn)
        return nn == "03"
    line = card_load.waiting_by_notebook({1: "dsa/arrays/01-walk", 2: "dsa/arrays/01-walk", 3: "dsa/graphs/03-bfs",
                                          4: "dsa/arrays/03-window", 5: "ARENA", 6: ""}, seen={1}, held=held)
    # PINNED BUG: notebooks are keyed by their number alone, so graphs/03 and arrays/03 share a bucket ("03").
    assert line == "DSA cards not yet seen, by notebook: 01 1 of 2 · other 2 of 2 · held until the notebook is finished: 03 2 of 2"
    assert asked == ["01", "03"]
    assert card_load.waiting_by_notebook({1: "dsa/arrays/01-walk"}, seen={1}) == ""


FLOW = ["Cards not yet seen: added (+) and first shown (−), by week starting",
        "               Nov 30      Dec 7     Dec 14     Dec 21   waiting"]


def test_card_load_main(world, capsys):
    w = world
    freeze_card_load(w.mp)
    assert card_load.main([]) == 0
    assert capsys.readouterr().out == "\n".join([
        "Card load, last 7 days before today (budget 120 min a day)",
        "           seen/total new left       due  next 7d  new/day  answers  min/day  young  settled  slips     wip",
        "Tensors           1/2        1         0        0      1.0        1        0      -        -      -    1/15",
        "DSA              9/19       10    5 (1!)        0      1.0        1        0      -        -      -    6/15",
        "ML                1/3        2         0        0      0.0        0        0      -        -      -    0/15",
        "All             11/24       13    5 (1!)        1      1.0        1        0      -        -      -       7",
        "",
        "Catch up: 1 cards are overdue. Clear them before adding any.",
        "Waiting from finished notebooks: 11 cards, within the limit of 70.",
        "Suggested new today: 0",
        "Room under the WIP limit: Tensors 14 · DSA 9 · ML 15",
        "Of about 1 answers a day, 100% were learning steps (new cards and misses repeated the same day) and 0% were reviews.",
        "Minutes are estimated from the gaps between answers; the drills log real times from now on.",
        "Next 7 days of scheduled reviews: 1 2 1 1 0 0 0",
        "",
        *FLOW,
        "Tensors         +0 −0      +0 −0      +0 −1      +0 −0         1",
        "DSA             +0 −1      +0 −1      +0 −3      +0 −3        10",
        "ML              +0 −0      +0 −0      +0 −0      +0 −0         2",
        # PINNED BUG: the hold here is asked of arrays/<NN> whatever the Source's series, so the graphs/03 card
        # (released: the drill can show it) is counted with arrays/03's and shown as held; 06 (no nb:: tag) too.
        "DSA cards not yet seen, by notebook: 01 3 of 11 · 02 1 of 2 · held until the notebook is finished: 03 2 of 2 · "
        "04 1 of 1 · 05 2 of 2 · 06 1 of 1",
        "DSA new cards the drill can show now: 4",
        "",
        "Notebooks, by series (the next one unlocks when the ones before it settle):",
        "  Arrays 3 unlocks when Arrays 1–2 settle (2 of 13 settled).",
        "  CNNs 2 unlocks when CNNs 1 settles (1 of 5 settled).",
        "  Graphs: every notebook finished; 0 of 1 cards settled.",
        ""])
    # Each count's search on the wire, the hold's included: the hold asks arrays/06 though no card names it by tag.
    q = queries(w.fake)
    assert q.count(f"{DSA_BASE} -is:suspended -is:new prop:ivl<7") == 1
    assert counts_of("arrays/06")[0] not in q
    assert [x for x in q if x.startswith("tag:nb::")] == (
        counts_of("arrays/01") + counts_of("arrays/02") + counts_of("arrays/05")          # card_load's own hold check
        + counts_of("arrays/01") + counts_of("arrays/02") + counts_of("arrays/05") + counts_of("graphs/03"))  # released_by_notebook


def test_card_load_main_at_the_wip_limit(world, capsys):
    w = world
    freeze_card_load(w.mp)
    w.mp.setitem(wip.LIMITS, "DSA", 6)
    w.fake.on_unsuspend([w.ids["susp_review_2"]])       # 7 unsettled now
    w.fake.cards[w.ids["review_30"]]["due"] = w.fake.today() + 3      # nothing overdue: a verdict that adds
    card_load.main([])
    out = capsys.readouterr().out.splitlines()
    assert out[3] == "DSA             10/20       10         4        1      1.0        1        0      -        -      -     7/6"
    assert out[7:12] == [
        "Too early to say: Fewer than 20 reviews of settled cards (last interval 7 days or more) in the window. Keep your current pace.",
        "Waiting from finished notebooks: 11 cards, within the limit of 70.",
        "Suggested new today: 1 (Tensors 1)",
        "No new cards while at the WIP limit: DSA (7 unsettled of 6).",
        "Room under the WIP limit: Tensors 14 · DSA 0 · ML 15"]
    assert out[12] == "At 1 a day the 13 new cards in Anki (held ones too) last about 13 days."


def test_card_load_main_with_anki_closed(world, capsys, monkeypatch):
    import anki_connect

    def closed(action, params=None, timeout=None):
        raise OSError("connection refused")
    monkeypatch.setattr(anki_connect, "request", closed)
    assert card_load.main([]) == 0
    assert capsys.readouterr().out == "Card load: Anki isn't reachable (connection refused). Open Anki and run again.\n"


# ======================================================================================
# 9. The tracker
# ======================================================================================

def test_tracker_main(world, capsys):
    w = world
    w.mp.setattr(tracker, "SUBJECTS", {"DSA": ("arrays",), "ML": ("cnns",), "Lean": ("lean",)})
    assert tracker.main() == 0
    out = capsys.readouterr().out.replace(str(w.root), "<root>")
    assert out == "\n".join([
        "Family   Notebook          Exercises  Cards",
        "DSA      arrays/01-walk    2/2        owed: 0/1 sections",
        "DSA      arrays/02-pairs   3/3        owed: 0/1 sections",
        "DSA      arrays/03-window  1/2        locked; 0/1 sections",
        "DSA      arrays/04-spiral  0/2        locked; 0/1 sections",
        "DSA      arrays/05-stack   1/1        owed: 0/1 sections",
        "ML       cnns/01-layers    2/2        owed: none drafted",
        "ML       cnns/02-pooling   1/3        locked",
        "ML       cnns/03-strides   0/2        locked",
        "Cards due: Tensors 0 · DSA 5 · ML 0 · Lean 0 · Shaders 0 · Rust 0 · Math 0",
        "",
        "Couldn't read Lean: <root>/lean is missing.",
        ""])
    assert [p["query"] for a, p in w.fake.calls if a == "findNotes"][:3] == [
        "note:exec-cell-v1 tag:atom::*",
        "tag:nb::* OR tag:src::notebook::linear-algebra-1",
        "note:exec-lean-v1 tag:src::nng::*"]


def test_tracker_counts_cards_in_anki_by_nb_tag(world, capsys):
    w = world
    (w.root / "cnns" / "cards01.json").write_text('[{"front": "a"}, {"front": "b"}, {"front": "c"}, {"front": "d"}, '
                                                  '{"front": "e"}, {"front": "f"}]')
    w.mp.setattr(tracker, "SUBJECTS", {"DSA": ("arrays",), "ML": ("cnns",)})
    tracker.main()
    out = capsys.readouterr().out.splitlines()
    # 5 notes carry nb::cnns/01 (3 ML, 2 Tensors): one short of the six drafted.
    assert out[6] == "ML       cnns/01-layers    2/2        owed: 1 of 6 drafted cards not in Anki"
