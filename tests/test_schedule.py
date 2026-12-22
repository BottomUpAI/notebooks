"""The scheduling rules (his calls, Dec 18, 2026): unlock by series, stale redo, no new notebook while
a series' finished notebooks have cards not yet shown, and the unlock view that replaced the LATE alarm."""
import json
from datetime import date

import schedule
from schedule import Cards

TODAY = date(2026, 12, 18)


def notebook(path, title, outputs):
    """A notebook whose heading is `title` and whose check cells printed `outputs`."""
    cells = [{"cell_type": "markdown", "source": [f"# {title}\n"]}]
    cells += [{"cell_type": "code", "source": [f"check.ex{n}(f)"], "outputs": [{"output_type": "stream", "text": [text]}]}
              for n, text in outputs]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": cells}))


DONE = [(1, "Exercise 1: correct.")]
OPEN = [(1, "Exercise 1: not yet")]


def subject(tmp_path, name, entries):
    """A subject folder: entries are (NN-name, title, outputs, index fields)."""
    folder = tmp_path / name
    lines = [f"title: {name.title()}", "notebooks:"]
    for stem, title, outputs, fields in entries:
        notebook(folder / f"{stem}.ipynb", title, outputs)
        lines.append(f"  {stem}:")
        lines += [f"    {k}: {v}" for k, v in {"status": "complete" if outputs is DONE else "draft", **fields}.items()]
    (folder / "index.yaml").write_text("\n".join(lines) + "\n")
    return folder


def plan(tmp_path, counts, committed=lambda path: None):
    return schedule.plan(tmp_path, TODAY, counts, committed=committed)


def statuses(found):
    return {nb.key: nb.status for nbs in found.values() for nb in nbs}


# --- rule 1: unlock by series ---

def test_the_next_notebook_waits_until_the_one_before_has_all_its_cards_shown_and_80_percent_settled(tmp_path):
    subject(tmp_path, "shaders", [("01-a", "Shaders 1: a", DONE, {"completed": "2026-12-07"}),
                                  ("02-b", "Shaders 2: b", DONE, {"completed": "2026-12-07"}),
                                  ("03-c", "Shaders 3: c", OPEN, {})])
    found = plan(tmp_path, {"shaders/01": Cards(10, 10, 8), "shaders/02": Cards(10, 10, 7)})
    assert statuses(found) == {"shaders/01": "settled", "shaders/02": "settling", "shaders/03": "locked"}
    found = plan(tmp_path, {"shaders/01": Cards(10, 10, 8), "shaders/02": Cards(10, 10, 8)})
    assert statuses(found)["shaders/03"] == "next in"


def test_80_percent_settled_is_not_enough_while_a_card_is_unshown(tmp_path):
    subject(tmp_path, "nes", [("01-a", "NES 1: a", DONE, {"completed": "2026-12-15"}), ("02-b", "NES 2: b", OPEN, {})])
    assert statuses(plan(tmp_path, {"nes/01": Cards(10, 9, 9)}))["nes/02"] == "locked"


def test_a_finished_notebook_with_no_cards_counts_as_settled(tmp_path):
    subject(tmp_path, "atproto", [("01-a", "Atproto 1: a", DONE, {"completed": "2026-12-01"}), ("02-b", "Atproto 2: b", OPEN, {})])
    assert statuses(plan(tmp_path, {})) == {"atproto/01": "no cards", "atproto/02": "next in"}


def test_an_unfinished_notebook_locks_every_later_one(tmp_path):
    subject(tmp_path, "lean", [("01-a", "Lean 1: a", OPEN, {}), ("02-b", "Lean 2: b", OPEN, {}), ("03-c", "Lean 3: c", OPEN, {})])
    assert statuses(plan(tmp_path, {})) == {"lean/01": "next in", "lean/02": "locked", "lean/03": "locked"}


def test_a_reset_notebook_is_redone_first_and_locks_the_rest(tmp_path):
    subject(tmp_path, "rust", [("01-a", "Rust 1: a", OPEN, {"completed": "2026-12-15", "reset": "2026-12-18"}),
                               ("02-b", "Rust 2: b", OPEN, {})])
    assert statuses(plan(tmp_path, {"rust/01": Cards(0, 0, 0)})) == {"rust/01": "redo first", "rust/02": "locked"}


# --- rule 4: no new notebook while finished notebooks' cards wait ---

def test_no_new_notebook_while_an_earlier_finished_notebook_has_cards_not_yet_shown(tmp_path):
    subject(tmp_path, "trees", [("01-a", "Trees 1: a", DONE, {"completed": "2026-12-10"}),
                                 ("02-b", "Trees 2: b", DONE, {"completed": "2026-12-12"}),
                                 ("03-c", "Trees 3: c", OPEN, {})])
    found = plan(tmp_path, {"trees/01": Cards(10, 0, 0), "trees/02": Cards(10, 10, 10)})
    assert statuses(found) == {"trees/01": "settling", "trees/02": "settled", "trees/03": "locked"}


# --- rule 3: stale redo ---

def test_cards_not_started_21_days_after_the_notebook_was_finished_mean_redo_first(tmp_path):
    subject(tmp_path, "cnns", [("01-a", "CNNs 1: a", DONE, {"completed": "2026-11-27"}), ("02-b", "CNNs 2: b", OPEN, {})])
    found = plan(tmp_path, {"cnns/01": Cards(10, 0, 0)})
    assert statuses(found) == {"cnns/01": "redo first", "cnns/02": "locked"}
    assert found["cnns"][0].stale
    # 20 days on, or with one card started, it is not stale
    subject(tmp_path, "cnns", [("01-a", "CNNs 1: a", DONE, {"completed": "2026-11-28"}), ("02-b", "CNNs 2: b", OPEN, {})])
    assert statuses(plan(tmp_path, {"cnns/01": Cards(10, 0, 0)}))["cnns/01"] == "settling"
    subject(tmp_path, "cnns", [("01-a", "CNNs 1: a", DONE, {"completed": "2026-11-27"}), ("02-b", "CNNs 2: b", OPEN, {})])
    assert statuses(plan(tmp_path, {"cnns/01": Cards(10, 1, 0)}))["cnns/01"] == "settling"


def test_a_second_pass_finished_recently_is_not_stale(tmp_path):
    """trees/09: first finished Nov 24, reset Dec 6, done again Dec 17 (its last commit): fresh."""
    subject(tmp_path, "trees", [("09-a", "Trees 9: a", DONE, {"completed": "2026-11-24", "reset": "2026-12-06"})])
    found = plan(tmp_path, {"trees/09": Cards(14, 0, 0)}, committed=lambda path: date(2026, 12, 17))
    assert found["trees"][0].last_pass == date(2026, 12, 17) and statuses(found)["trees/09"] == "settling"
    found = plan(tmp_path, {"trees/09": Cards(14, 0, 0)}, committed=lambda path: date(2026, 11, 20))
    assert found["trees"][0].last_pass == date(2026, 12, 6)          # never before the reset


def test_the_hold_releases_a_finished_notebook_unless_it_is_stale(tmp_path):
    subject(tmp_path, "cnns", [("01-a", "CNNs 1: a", DONE, {"completed": "2026-11-27"}),
                               ("02-b", "CNNs 2: b", DONE, {"completed": "2026-12-10"})])
    counts = {"cnns/01": Cards(10, 0, 0), "cnns/02": Cards(5, 0, 0)}
    assert schedule.stale("cnns/01", TODAY, counts.get, root=tmp_path, committed=lambda p: None) is True
    assert schedule.stale("cnns/02", TODAY, counts.get, root=tmp_path, committed=lambda p: None) is False
    assert schedule.stale("cnns/09", TODAY, counts.get, root=tmp_path, committed=lambda p: None) is False


# --- rule 5: the unlock view ---

def test_the_unlock_view_says_what_each_series_waits_on(tmp_path):
    subject(tmp_path, "shaders", [("01-a", "Shaders 1: a", DONE, {"completed": "2026-12-07"}),
                                  ("02-b", "Shaders 2: b", DONE, {"completed": "2026-12-07"}),
                                  ("03-c", "Shaders 3: c", OPEN, {})])
    subject(tmp_path, "rays", [("01-a", "Rays 1: a", OPEN, {})])
    subject(tmp_path, "rust", [("01-a", "Rust 1: a", OPEN, {"completed": "2026-12-15", "reset": "2026-12-18"})])
    subject(tmp_path, "tensors", [("01-a", "Tensors 1: a", DONE, {"completed": "2026-12-09"})])
    found = plan(tmp_path, {"shaders/01": Cards(13, 0, 0), "shaders/02": Cards(12, 12, 12), "tensors/01": Cards(12, 0, 0)})
    lines = schedule.view(found)
    assert "Shaders 3 unlocks when Shaders 1 settles (0 of 13 settled)." in lines
    assert "Rays 1 is next." in lines
    assert "Rust 1: redo first, from blank." in lines
    assert "Tensors: every notebook finished; 0 of 12 cards settled." in lines
    found = plan(tmp_path, {"shaders/01": Cards(13, 13, 5), "shaders/02": Cards(12, 12, 7)})
    assert "Shaders 3 unlocks when Shaders 1–2 settle (12 of 25 settled)." in schedule.view(found)


def test_the_locked_notebooks_are_listed_by_path(tmp_path):
    subject(tmp_path, "lean", [("01-a", "Lean 1: a", OPEN, {}), ("02-b", "Lean 2: b", OPEN, {})])
    assert schedule.locked(plan(tmp_path, {})) == ["lean/02-b.ipynb"]


def test_status_words_for_the_cards_table(tmp_path):
    subject(tmp_path, "shaders", [("01-a", "Shaders 1: a", DONE, {"completed": "2026-12-07"}),
                                  ("02-b", "Shaders 2: b", DONE, {"completed": "2026-12-07"}),
                                  ("03-c", "Shaders 3: c", OPEN, {})])
    found = plan(tmp_path, {"shaders/01": Cards(10, 10, 8), "shaders/02": Cards(10, 4, 1)})
    words = {nb.key: schedule.status_text(nb) for nbs in found.values() for nb in nbs}
    assert words == {"shaders/01": "settled (8 of 10)", "shaders/02": "settling (1 of 10 settled)", "shaders/03": "locked"}


def test_card_counts_come_from_the_nb_tags_and_leave_suspended_cards_out():
    notes = [{"noteId": 1, "tags": ["nb::a/01"], "cards": [11, 12, 13]}, {"noteId": 2, "tags": ["x"], "cards": [21]}]
    cards = [{"cardId": 11, "queue": 2, "type": 2, "interval": 9}, {"cardId": 12, "queue": 0, "type": 0, "interval": 0},
             {"cardId": 13, "queue": -1, "type": 2, "interval": 30}]

    def anki(action, **params):
        return {"findNotes": [1, 2], "notesInfo": notes, "cardsInfo": cards}[action]
    assert schedule.read_counts(anki) == {"a/01": Cards(2, 1, 1)}


# --- rule 6: one shared limit across every series (his call, Dec 21, 2026) ---

STARTED = [(1, "Exercise 1: correct."), (2, "Exercise 2: not yet")]


def backlog(tmp_path):
    """Trees 1 finished with 71 cards not yet shown; Lean 1 not started; NES 1 started; Rust 1 reset for a redo."""
    subject(tmp_path, "trees", [("01-a", "Trees 1: a", DONE, {"completed": "2026-12-15"}), ("02-b", "Trees 2: b", OPEN, {})])
    subject(tmp_path, "lean", [("01-a", "Lean 1: a", OPEN, {})])
    subject(tmp_path, "nes", [("01-a", "NES 1: a", STARTED, {})])
    subject(tmp_path, "rust", [("01-a", "Rust 1: a", OPEN, {"completed": "2026-12-01", "reset": "2026-12-18"})])


def test_waiting_counts_unshown_cards_of_finished_and_reset_notebooks_only(tmp_path):
    backlog(tmp_path)
    found = plan(tmp_path, {"trees/01": Cards(80, 9, 0), "rust/01": Cards(7, 0, 0), "lean/01": Cards(50, 0, 0)})
    assert schedule.waiting(found) == 71 + 7          # Lean 1 was never finished: its cards don't count


def test_over_the_shared_limit_no_notebook_opens_for_the_first_time_in_any_series(tmp_path):
    backlog(tmp_path)
    found = plan(tmp_path, {"trees/01": Cards(71, 0, 0)})
    assert schedule.WAITING_LIMIT == 70 and schedule.NEW_PER_DAY_TARGET == 10
    assert statuses(found) == {"trees/01": "settling", "trees/02": "locked", "lean/01": "locked",
                               "nes/01": "next in", "rust/01": "redo first"}     # started and redo stay open
    words = {nb.key: schedule.status_text(nb) for nbs in found.values() for nb in nbs}
    assert words["lean/01"] == "locked (cards waiting 71 of 70)"
    assert words["trees/02"] == "locked"                                       # its own series locks it first
    assert schedule.locked(found) == ["lean/01-a.ipynb", "trees/02-b.ipynb"]
    lines = schedule.view(found)
    assert lines[0] == ("All series: new notebooks wait until waiting cards drop to 70 (71 now). "
                        "Meanwhile: card catch-up in the drill; redo from blank: Rust 1; finish what's started: NES 1.")
    assert "Lean 1 is next once waiting cards drop to 70." in lines
    assert "NES 1 is next (started, so it stays open)." in lines
    assert "Rust 1: redo first, from blank." in lines


def test_at_or_under_the_shared_limit_notebooks_unlock_as_before(tmp_path):
    backlog(tmp_path)
    found = plan(tmp_path, {"trees/01": Cards(70, 0, 0)})
    assert statuses(found)["lean/01"] == "next in"
    assert not schedule.view(found)[0].startswith("All series") and "Lean 1 is next." in schedule.view(found)


def test_an_in_progress_index_entry_counts_as_started(tmp_path):
    backlog(tmp_path)
    subject(tmp_path, "lean", [("01-a", "Lean 1: a", OPEN, {"status": "in-progress"})])
    assert statuses(plan(tmp_path, {"trees/01": Cards(71, 0, 0)}))["lean/01"] == "next in"
