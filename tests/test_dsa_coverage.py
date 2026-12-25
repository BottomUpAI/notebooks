import json
from collections import Counter

import dsa_coverage
import family_log


def _nb(**kw):
    d = dict(key="arrays/01-traversal", sections=[("1. By value", "by-value"), ("2. By index", "by-index")],
             tries=6, passed=6, drafted=Counter({"by-value": 1, "by-index": 1}))
    d.update(kw)
    return dsa_coverage.Notebook(**d)


def test_real_modules_have_one_atom_tag_per_section():
    nbs = dsa_coverage.notebooks()
    assert len(nbs) >= 6
    tags = [a for nb in nbs for _, a in nb.sections]
    assert len(tags) == len(set(tags))  # a tag names one section


def test_status_follows_cells_and_cards():
    both = Counter({"by-value": 1, "by-index": 1})
    assert _nb(tries=0, passed=0).status(both) == "planned"
    assert _nb(passed=5).status(both) == "drafted"
    assert _nb().status(Counter({"by-value": 1})) == "done"
    assert _nb().status(both) == "drilled"
    assert _nb().status(None) == "done"  # Anki closed: can't claim drilled


def test_flags_a_finished_section_without_a_card():
    _, gaps = dsa_coverage.report([_nb(drafted=Counter({"by-value": 1}))], Counter({"by-value": 1}))
    assert len(gaps) == 1 and "2. By index" in gaps[0]


def test_flags_drafted_cards_never_added():
    _, gaps = dsa_coverage.report([_nb()], Counter({"by-value": 1}))
    assert len(gaps) == 1 and "by-index" in gaps[0] and "add_cell_cards" in gaps[0]


def test_an_unfinished_notebook_is_not_a_gap():
    _, gaps = dsa_coverage.report([_nb(passed=2, drafted=Counter())], Counter())
    assert gaps == []


def test_flags_a_stale_atoms_md_row():
    md = "| Traversal | atom | — | `arrays/01-traversal` | — | done |\n| Other | atom | — | `arrays/09-x` | — | planned |"
    both = Counter({"by-value": 1, "by-index": 1})
    _, gaps = dsa_coverage.report([_nb()], both, md)
    assert len(gaps) == 1 and "says done, it's drilled" in gaps[0]
    assert dsa_coverage.report([_nb()], both, md.replace("| done |", "| drilled |"))[1] == []


def test_without_anki_it_checks_drafts_only():
    lines, gaps = dsa_coverage.report([_nb(drafted=Counter({"by-value": 1}))], None, "| T | a | — | `arrays/01-traversal` | — | drilled |")
    assert "?/2" in lines[0]
    assert len(gaps) == 1 and "2. By index" in gaps[0]


def _module_with_rungs(folder, passes, rungs):
    """ex06_x.py beside 06-x.ipynb: two sections of exercises, then a rungs section."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "ex06_x.py").write_text(
        "class E:\n    def __init__(self, section, rung=''):\n        self.section, self.rung = section, rung\n"
        "EXERCISES = {'a': E('1. A'), 'b': E('2. B'), 'r1': E('3. Rungs, added 2026-12-25', rung='b'),"
        " 'r2': E('3. Rungs, added 2026-12-25', rung='b')}\nATOMS = ('atom-a', 'atom-b')\n")
    cells = [{"cell_type": "code", "source": [f"%%try {ex_id} alone\n", "def f(): ..."],
              "outputs": [{"output_type": "stream", "text": ["✅ passed" if ok else "❌ not yet"]}] if ok is not None else []}
             for ex_id, ok in zip(["a", "b", "r1", "r2"], [*passes, *rungs])]
    (folder / "06-x.ipynb").write_text(json.dumps({"cells": cells}))


def test_rungs_are_counted_apart_from_the_notebook(tmp_path):
    """A rung entry (Exercise(rung=...)) has no atom tag of its own and doesn't count toward finished."""
    _module_with_rungs(tmp_path / "arrays", [True, True], [False, None])
    [nb] = dsa_coverage.notebooks([tmp_path / "arrays"])
    assert (nb.tries, nb.passed, nb.rungs, nb.rungs_passed) == (2, 2, 2, 0)
    assert [h for h, _ in nb.sections] == ["1. A", "2. B"]       # no ATOMS tag owed for the rungs section
    assert nb.finished and nb.status(None) == "done"
    lines, _ = dsa_coverage.report([nb], None)
    assert "2/2 cells pass" in lines[0] and "0/2 rungs" in lines[0]


def test_a_passing_rung_does_not_finish_an_unfinished_notebook(tmp_path):
    _module_with_rungs(tmp_path / "arrays", [True, None], [True, True])
    [nb] = dsa_coverage.notebooks([tmp_path / "arrays"])
    assert (nb.tries, nb.passed, nb.rungs_passed) == (2, 1, 2) and not nb.finished


def test_real_rungs_come_last_and_name_their_card():
    """In the real modules, rungs sit after the notebook's own exercises, each naming the card it climbs to."""
    for path in sorted((dsa_coverage.ROOT / "arrays").glob("ex[0-9][0-9]_*.py")):
        exercises = dsa_coverage._load(path).EXERCISES
        flags = [bool(e.rung) for e in exercises.values()]
        assert flags == sorted(flags), path.name                     # no exercise after a rung
        for ex_id, e in exercises.items():
            if e.rung:
                assert "Rungs, added" in e.section, (path.name, ex_id)


def test_family_log_round_trip_and_summary(tmp_path):
    path = tmp_path / "drill" / "log.jsonl"
    family_log.record(1, "by-value", {"test": "within", "result": "keep"}, "again", 2, path)
    family_log.record(1, "by-value", {"test": "within", "result": "count"}, "good", 0, path)
    family_log.record(1, "by-value", {"test": "even", "result": "count"}, "good", 0, path)
    rows = family_log.read(path)
    assert [r["grade"] for r in rows] == ["again", "good", "good"] and rows[0]["misses"] == 2
    out = family_log.summary(rows)
    assert "within     1/2  (1 again)" in out and "even       0/1" in out
    assert out.index("within") < out.index("even")  # worst first
    assert "No generated-card reviews" in family_log.summary([])
