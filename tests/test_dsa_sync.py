import itertools
import sys
from pathlib import Path

import pytest

nbformat = pytest.importorskip("nbformat")

import dsa_sync

_n = itertools.count()

MODULE = '''from teach import Exercise
TITLE = "Fixture notebook"
INTRO = "What this is."
SETUP_CELL = "xs = [1, 2, 3]"
SECTIONS = {"First atom": "Explained, with `syntax`.", "Second atom": "Also explained."}
CLOSING = "Argue it out."
EXERCISES = {
    "a": Exercise(setup="", tests="assert a() == 1", solution="def a():\\n    return 1",
                  prompt="Write `a()`.", section="First atom", contract="`a()`: always 1"),
    "b": Exercise(setup="", tests="assert b() == 2", solution="def b():\\n    return 2",
                  prompt="Write b().", section="First atom"),
    "c": Exercise(setup="", tests="assert c() == 3", solution="def c():\\n    return 3",
                  prompt="Write c().", section="Second atom", requires=("a",)),
}
'''


@pytest.fixture
def tmp_nb(tmp_path, monkeypatch):
    topic = f"topic{next(_n)}"
    (tmp_path / topic).mkdir()
    (tmp_path / topic / "ex01_fixture.py").write_text(MODULE)
    monkeypatch.syspath_prepend(str(tmp_path))
    yield tmp_path / topic / "01-fixture.ipynb"
    for name in [m for m in sys.modules if m.startswith(topic)]:
        del sys.modules[name]


def _cells(nb_path):
    return nbformat.read(nb_path, as_version=4).cells


def _role(c):
    return c.metadata.get("dsa", {}).get("role")


def test_module_for_maps_paths():
    assert dsa_sync.module_for(Path("arrays/02-while-loops.ipynb")) == "arrays.ex02_while_loops"


def test_fresh_notebook_has_roles_in_order_and_empty_try_cells(tmp_nb):
    dsa_sync.sync(tmp_nb)
    cells = _cells(tmp_nb)
    assert [_role(c) for c in cells] == [
        "intro", "bootstrap", "setup", "section", "prompt", "try", "ref",
        "prompt", "try", "ref", "section", "prompt", "try", "ref", "closing"]
    assert [c.source for c in cells if _role(c) == "try"] == [
        "%%try a\n", "%%try b\n", "%%try c\n"]
    assert cells[1].source == f'%run ../tools/bootstrap.py\nuse("{dsa_sync.module_for(tmp_nb)}")'
    assert cells[0].source == "# Fixture notebook\n\nWhat this is."
    assert cells[3].source == "## First atom\n\nExplained, with `syntax`."


def test_sync_is_idempotent(tmp_nb):
    dsa_sync.sync(tmp_nb)
    first = tmp_nb.read_bytes()
    assert dsa_sync.sync(tmp_nb) == []
    assert tmp_nb.read_bytes() == first


def test_sync_never_touches_learner_cells(tmp_nb):
    dsa_sync.sync(tmp_nb)
    nb = nbformat.read(tmp_nb, as_version=4)
    i = next(k for k, c in enumerate(nb.cells) if _role(c) == "try")
    nb.cells[i].source = "%%try a\ndef a():\n    return 1"
    nb.cells[i].outputs = [nbformat.v4.new_output("stream", name="stdout", text="✓ a\n")]
    nb.cells.insert(i + 1, nbformat.v4.new_code_cell("scratch = 42"))
    nbformat.write(nb, tmp_nb)

    mod = tmp_nb.parent / "ex01_fixture.py"
    mod.write_text(MODULE.replace('prompt="Write b()."', 'prompt="Write b() now."'))
    changes = dsa_sync.sync(tmp_nb)

    cells = _cells(tmp_nb)
    j = next(k for k, c in enumerate(cells) if _role(c) == "try")
    assert cells[j].source == "%%try a\ndef a():\n    return 1"
    assert cells[j].outputs[0]["text"] == "✓ a\n"
    assert cells[j + 1].source == "scratch = 42" and _role(cells[j + 1]) is None
    assert any(c.source == "Write b() now." for c in cells)
    assert changes == ["updated prompt b"]


def test_new_exercise_is_inserted_after_its_predecessor(tmp_nb):
    dsa_sync.sync(tmp_nb)
    mod = tmp_nb.parent / "ex01_fixture.py"
    extra = '''    "a2": Exercise(setup="", tests="assert a2() == 1", solution="def a2():\\n    return 1",
                   prompt="Write a2().", section="First atom"),
    "b": Exercise('''
    mod.write_text(MODULE.replace('    "b": Exercise(', extra, 1))
    dsa_sync.sync(tmp_nb)
    keys = [(_role(c), c.metadata["dsa"].get("id")) for c in _cells(tmp_nb)]
    i = keys.index(("ref", "a"))
    assert keys[i + 1: i + 4] == [("prompt", "a2"), ("try", "a2"), ("ref", "a2")]
    assert keys[i + 4] == ("prompt", "b")


def test_removed_exercise_is_reported_not_deleted(tmp_nb):
    dsa_sync.sync(tmp_nb)
    mod = tmp_nb.parent / "ex01_fixture.py"
    src = MODULE
    start = src.index('    "c": Exercise(')
    end = src.index("}\n", start)
    mod.write_text(src[:start] + src[end:])
    changes = dsa_sync.sync(tmp_nb)
    assert "stale: try c" in changes
    assert any(c.source == "%%try c\n" for c in _cells(tmp_nb))


def test_reordered_exercises_move_with_their_learner_cells(tmp_nb):
    dsa_sync.sync(tmp_nb)
    nb = nbformat.read(tmp_nb, as_version=4)
    i = next(k for k, c in enumerate(nb.cells) if _role(c) == "try")          # try a
    nb.cells[i].source = "%%try a\ndef a():\n    return 1"
    nb.cells.insert(i + 1, nbformat.v4.new_code_cell("scratch_a = 1"))
    nbformat.write(nb, tmp_nb)
    mod = tmp_nb.parent / "ex01_fixture.py"
    src = MODULE
    a_start, b_start = src.index('    "a": Exercise('), src.index('    "b": Exercise(')
    c_start = src.index('    "c": Exercise(')
    mod.write_text(src[:a_start] + src[b_start:c_start] + src[a_start:b_start] + src[c_start:])  # b before a
    changes = dsa_sync.sync(tmp_nb)
    assert "reordered" in changes
    cells = _cells(tmp_nb)
    keys = [(_role(c), c.metadata["dsa"]["id"]) if _role(c) else ("scratch", "") for c in cells]
    assert keys.index(("try", "b")) < keys.index(("try", "a"))
    j = keys.index(("try", "a"))
    assert cells[j].source == "%%try a\ndef a():\n    return 1"
    assert keys[j + 1] == ("scratch", "") and cells[j + 1].source == "scratch_a = 1"
    assert dsa_sync.sync(tmp_nb) == []                                        # idempotent after a move


def test_duplicated_keyed_cell_is_reported_and_kept(tmp_nb):
    dsa_sync.sync(tmp_nb)
    nb = nbformat.read(tmp_nb, as_version=4)
    i = next(k for k, c in enumerate(nb.cells) if _role(c) == "try")
    dup = nbformat.v4.new_code_cell("%%try a\ndef a():\n    return 1")       # a copy-pasted try cell
    dup.metadata["dsa"] = dict(nb.cells[i].metadata["dsa"])
    nb.cells.insert(i + 1, dup)
    nbformat.write(nb, tmp_nb)
    changes = dsa_sync.sync(tmp_nb)
    assert "duplicate: try a (2 cells)" in changes
    assert sum(1 for c in _cells(tmp_nb) if c.source.startswith("%%try a")) == 2


def test_old_placeholder_is_cleared_but_work_is_not(tmp_nb):
    dsa_sync.sync(tmp_nb)
    nb = nbformat.read(tmp_nb, as_version=4)
    tries = [c for c in nb.cells if _role(c) == "try"]
    tries[0].source = "%%try a\n# your code"          # untouched old placeholder
    tries[1].source = "%%try b\n# your code\nx = 1"  # he typed below it
    nbformat.write(nb, tmp_nb)
    assert dsa_sync.sync(tmp_nb) == ["cleared placeholder a"]
    assert [c.source for c in _cells(tmp_nb) if _role(c) == "try"] == [
        "%%try a\n", "%%try b\n# your code\nx = 1", "%%try c\n"]


def test_prompt_restates_what_it_uses(tmp_nb):
    dsa_sync.sync(tmp_nb)
    prompts = {c.metadata["dsa"]["id"]: c.source for c in _cells(tmp_nb) if _role(c) == "prompt"}
    assert prompts["c"] == "Write c().\n\n**Uses** `a()`: always 1 (from First atom)"
    assert prompts["b"] == "Write b()."


def test_numbered_section_is_cited_by_number():
    from teach import Exercise
    used = Exercise(setup="", tests="", solution="", section="2. Advance", contract="`f(x)`: it")
    assert dsa_sync.uses_line([used]) == "**Uses** `f(x)`: it (from section 2)"


SWEEP_MODULE = MODULE.replace("from teach import Exercise", "from teach import Exercise, Sweep").replace(
    '"Second atom": "Also explained."}',
    '"Second atom": "Also explained.", "Sweeps": "Predict first."}') + '''SWEEPS = {
    "s1": Sweep(prompt="**Vary: size.** Plot it.", section="Sweeps"),
    "s2": Sweep(prompt="**Vary: skew.** Plot it.", section="Sweeps"),
}
'''


@pytest.fixture
def sweep_nb(tmp_nb):
    (tmp_nb.parent / "ex01_fixture.py").write_text(SWEEP_MODULE)
    return tmp_nb


def test_sweeps_follow_the_exercises_with_learner_cells(sweep_nb):
    dsa_sync.sync(sweep_nb)
    cells = _cells(sweep_nb)
    roles = [_role(c) for c in cells]
    assert roles[-10:] == ["section", "sweep", "predict", "play", "observed",
                           "sweep", "predict", "play", "observed", "closing"]
    i = roles.index("sweep")
    assert cells[i - 1].source == "## Sweeps\n\nPredict first."
    assert cells[i].source == "**Vary: size.** Plot it."
    assert cells[i + 1].source == dsa_sync.PREDICT and cells[i + 3].source == dsa_sync.OBSERVED
    assert cells[i + 2].cell_type == "code" and cells[i + 2].source == ""
    assert not any(c.source.startswith("%%try s") for c in cells)
    assert dsa_sync.sync(sweep_nb) == []


def test_sweep_learner_cells_are_never_rewritten(sweep_nb):
    dsa_sync.sync(sweep_nb)
    nb = nbformat.read(sweep_nb, as_version=4)
    mine = {"predict": "About 60%.", "play": "plot(sizes, rates)", "observed": "75%, and here's why."}
    for c in nb.cells:
        if _role(c) in mine and c.metadata["dsa"]["id"] == "s1":
            c.source = mine[_role(c)]
    nbformat.write(nb, sweep_nb)
    (sweep_nb.parent / "ex01_fixture.py").write_text(SWEEP_MODULE.replace("Vary: size.", "Vary: cache size."))
    assert dsa_sync.sync(sweep_nb) == ["updated sweep s1"]
    cells = {(_role(c), c.metadata["dsa"]["id"]): c.source for c in _cells(sweep_nb) if _role(c)}
    assert cells[("sweep", "s1")] == "**Vary: cache size.** Plot it."
    for role, text in mine.items():
        assert cells[(role, "s1")] == text


def test_sweeps_are_not_exercises():
    import teach
    assert not hasattr(teach.Sweep("p"), "tests")


RATED = MODULE.replace('prompt="Write `a()`.",', 'prompt="Write `a()`.", rating=3,')


def _prompts(nb_path):
    return {c.metadata["dsa"]["id"]: c.source for c in _cells(nb_path) if _role(c) == "prompt"}


def _refs(nb_path):
    return {c.metadata["dsa"]["id"]: c.source for c in _cells(nb_path) if _role(c) == "ref"}


def test_a_rated_exercise_shows_its_rating_above_the_prompt(tmp_nb):
    (tmp_nb.parent / "ex01_fixture.py").write_text(RATED)
    dsa_sync.sync(tmp_nb)
    assert _prompts(tmp_nb)["a"] == "*Rating 3 · composition*\n\nWrite `a()`."
    assert _prompts(tmp_nb)["b"] == "Write b()."                 # unrated: as before
    assert "Rating" not in _refs(tmp_nb)["a"]


def test_a_module_can_hide_ratings_until_the_reference(tmp_nb):
    (tmp_nb.parent / "ex01_fixture.py").write_text(RATED + "SHOW_RATINGS = False\n")
    dsa_sync.sync(tmp_nb)
    assert _prompts(tmp_nb)["a"] == "Write `a()`."
    assert _refs(tmp_nb)["a"].rstrip().endswith("Rating 3 · composition\n\n</details>")
    assert "Rating" not in _refs(tmp_nb)["b"]


def test_adding_ratings_later_leaves_his_cells_alone(tmp_nb):
    dsa_sync.sync(tmp_nb)
    nb = nbformat.read(tmp_nb, as_version=4)
    i = next(k for k, c in enumerate(nb.cells) if _role(c) == "try")
    nb.cells[i].source = "%%try a\ndef a():\n    return 1"
    nb.cells[i].outputs = [nbformat.v4.new_output("stream", name="stdout", text="✓ a\n")]
    nbformat.write(nb, tmp_nb)
    (tmp_nb.parent / "ex01_fixture.py").write_text(RATED)
    for name in [m for m in sys.modules if m.startswith(tmp_nb.parent.name)]:
        del sys.modules[name]
    assert dsa_sync.sync(tmp_nb) == ["updated prompt a"]
    cells = _cells(tmp_nb)
    j = next(k for k, c in enumerate(cells) if _role(c) == "try")
    assert cells[j].source == "%%try a\ndef a():\n    return 1" and cells[j].outputs[0]["text"] == "✓ a\n"


def test_reset_puts_every_answer_cell_back_to_blank_and_clears_outputs(tmp_nb):
    dsa_sync.sync(tmp_nb)
    nb = nbformat.read(tmp_nb, as_version=4)
    fresh = [c.source for c in nb.cells]
    for c in nb.cells:
        if c.source.startswith("%%try"):
            c.source += "def a():\n    return 1"
            c.outputs = [nbformat.v4.new_output("stream", text="✅ a")]
            c.execution_count = 3
    nb.cells.append(nbformat.v4.new_code_cell("scratch = 1"))
    nbformat.write(nb, tmp_nb)
    assert dsa_sync.reset(tmp_nb) == 3                       # three answer cells had something typed
    after = _cells(tmp_nb)
    assert [c.source for c in after] == fresh
    assert all(not c.get("outputs") and c.get("execution_count") is None for c in after if c.cell_type == "code")
    assert dsa_sync.sync(tmp_nb) == []                       # and it is exactly what the module asks for


HEADED = MODULE.replace(
    'prompt="Write `a()`.", section="First atom", contract="`a()`: always 1"',
    'prompt="### 1. The a\\n\\nWrite `a()`.", section="First atom", contract="`a()`: always 1", rating=3, '
    'spec={"sig": "a() -> int", "where": []}')


def test_a_prompt_heading_stays_above_the_rating_and_given_block(tmp_nb):
    (tmp_nb.parent / "ex01_fixture.py").write_text(HEADED)
    dsa_sync.sync(tmp_nb)
    a = _prompts(tmp_nb)["a"]
    assert a.startswith("### 1. The a\n\n*Rating 3"), a
    assert a.index("a() -> int") < a.index("Write `a()`.")
    assert a.count("### 1. The a") == 1
