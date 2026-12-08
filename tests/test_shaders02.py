"""Shaders 02, shaping functions: every shown solution passes its check on the GPU, each likely wrong answer
gets a message that names it, no check raises, and the notebook is handed over with its exercise cells empty."""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "shaders"
NOTEBOOK = FOLDER / "02-shaping-functions.ipynb"
STARTED = set()   # add "02-shaping-functions" once he starts answering in it: its cells then hold his work

SOLUTION = re.compile(r"<summary>Solution to exercise (\d+)</summary>\s*```python\n(.*?)```", re.S)
SHADER = re.compile(r'^\w+_wgsl = """\n(.*?)"""', re.S | re.M)
CHECK_CELL = re.compile(r"^check\.ex(\d+)\(")
EXERCISE_CELL = re.compile(r"^# Exercise (\d+)")


@pytest.fixture(scope="module")
def check():
    """checks02 as the notebook imports it, from its own folder. Skipped where there is no GPU to render on."""
    pytest.importorskip("wgpu")
    sys.path.insert(0, str(FOLDER))
    try:
        spec = importlib.util.spec_from_file_location("shaders_checks02", FOLDER / "checks02.py")   # cnns/ has a checks02 too
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        try:
            module.render("fn shade(pos: vec2f) -> vec3f { return vec3f(0.0); }", 2, 2)
        except Exception as error:
            pytest.skip(f"no GPU to render on here: {type(error).__name__}")
        yield module
    finally:
        sys.path.remove(str(FOLDER))


def _cells():
    return json.loads(NOTEBOOK.read_text())["cells"]


def _solutions():
    """Exercise number -> the WGSL in its shown solution, for the exercises whose solution defines a shader."""
    out = {}
    for cell in _cells():
        if cell["cell_type"] == "markdown":
            for n, body in SOLUTION.findall("".join(cell["source"])):
                found = SHADER.search(body)
                if found:
                    out[int(n)] = found.group(1)
    return out


def _said(capsys, call, *args):
    capsys.readouterr()
    call(*args)
    return capsys.readouterr().out.strip()


def test_every_checked_exercise_has_a_shown_solution(check):
    assert set(check.EXERCISES) <= set(_solutions())


def test_every_shown_solution_passes_its_check(check, capsys):
    solutions = _solutions()
    for n in check.EXERCISES:
        assert _said(capsys, getattr(check, f"ex{n}"), solutions[n]) == f"Exercise {n}: correct.", n


# Exercise -> (what to replace in the shown solution, what with, words the message must contain).
WRONG = [
    (1, "1.0 - u", "u", "rises to the right"),
    (2, "vec3f(u, h, 0.0)", "vec3f(u, pos.y / size.y, 0.0)", "grows downward"),
    (3, "step(h, f)", "step(f, h)", "above the graph"),
    (3, "0.75 - 0.5 * u", "0.5 * u + 0.25", "This one falls"),
    (4, "1.0 - step(0.02, abs(h - f))", "step(0.02, abs(h - f))", "black line on white"),
    (5, "mix(vec3f(f), orange, plot(h, f))", "vec3f(f)", "gray alone"),
    (5, "mix(vec3f(f), orange, plot(h, f))", "mix(orange, vec3f(f), plot(h, f))", "other way around"),
    (6, "smoothstep(0.4, 0.6, u)", "smoothstep(0.1, 0.9, u)", "from 0.4 to 0.6"),
    (6, "1.0 - step(0.02, abs(h - f))", "smoothstep(f - 0.02, f, h) - smoothstep(f, f + 0.02, h)", "plot of section 5"),
    (7, "smoothstep(f - 0.02, f, h) - smoothstep(f, f + 0.02, h)", "1.0 - step(0.02, abs(h - f))", "two smoothsteps"),
    (8, "pow(u, 0.5)", "pow(u, 5.0)", "exponent here is 0.5"),
    (8, "pow(u, 0.5)", "u * 0.5", "A power is pow"),
    (9, "cos(", "sin(", "starts at its top"),
    (9, "0.5 + 0.5 * cos(6.2832 * u)", "cos(6.2832 * u)", "Halve it and add 0.5"),
    (10, "0.5 + 0.25 *", "0.5 + 0.5 *", "full height"),
    (10, "2.0 * u", "u", "one wave"),
    (11, "u + time", "u - time", "moves to the right"),
    (11, "(u + time)", "u", "not moving"),
    (11, "6.2832 * (u + time)", "6.2832 * u + time", "6.2832 seconds"),
    (12, "abs(2.0 * u - 1.0)", "2.0 * u - 1.0", "Without abs"),
    (13, "1.0 - fract(u * 4.0)", "fract(u * 4.0)", "Those teeth climb"),
    (13, "1.0 - fract(u * 4.0)", "1.0 - u", "one fall"),
    (14, "ceil(", "floor(", "ceil rounds up"),
    (14, "ceil(u * 5.0) / 5.0", "ceil(u * 5.0)", "Divide it by 5.0"),
    (15, "max(0.25, min(u, 0.75))", "u", "u unchanged"),
    (15, "max(0.25, min(u, 0.75))", "min(u, 0.75)", "wrap it in max"),
    (15, "max(0.25, min(u, 0.75))", "max(u, 0.25)", "use min"),
    (16, "u % 0.5", "(u % 0.5) * 2.0", "reach 1"),
    (17, "x - y * floor(x / y)", "x % y", "keeps the sign"),
    (17, "* 4.0;", ";", "Multiply by 4.0"),
    (18, "x - floor(x)", "x % 1.0", "keeps the sign"),
    (18, "- time", "", "not moving"),
    (18, "mix(vec3f(0.1, 0.1, 0.3), vec3f(1.0, 0.6, 0.1), f)", "mix(vec3f(1.0, 0.6, 0.1), vec3f(0.1, 0.1, 0.3), f)", "other way around"),
    (19, "plot(h, u * u)", "plot(h, pow(u, 0.5))", ""),
    (19, "return mix(first, vec3f(1.0), plot(h, pow(u, 0.5)));", "return first;", "white line"),
    (20, "smoothstep(0.3, 0.7, u)", "u", "even all the way across"),
    (20, "mix(navy, orange, t)", "mix(orange, navy, t)", "other way around"),
    (21, " - 4.0 * time", "", "not moving"),
    (21, " - 4.0 * time", " + 4.0 * time", "move inward"),
]


@pytest.mark.parametrize("n, old, new, words", WRONG, ids=[f"ex{n}-{i}" for i, (n, *_) in enumerate(WRONG)])
def test_a_likely_wrong_answer_is_told_what_is_off(check, capsys, n, old, new, words):
    solution = _solutions()[n]
    assert old in solution, f"the shown solution to exercise {n} no longer contains {old!r}"
    said = _said(capsys, getattr(check, f"ex{n}"), solution.replace(old, new))
    assert said.startswith(f"Exercise {n}: not yet.") and words in said, said


def test_a_check_never_raises(check, capsys):
    for n in check.EXERCISES:
        call = getattr(check, f"ex{n}")
        assert _said(capsys, call) == f"Exercise {n}: put your answer in place of the ..."
        assert _said(capsys, call, 3) == f"Exercise {n}: pass the WGSL itself, as a string."
        assert _said(capsys, call, "fn shade(pos: vec2f) -> vec3f { return vec3f(0.0) }").startswith(f"Exercise {n}: the shader did not run.")


def test_values_reads_only_a_graph_picture(check):
    import shaders02

    code = _solutions()[8]
    got = shaders02.values(code, 5)
    assert got.shape == (5,) and abs(got[2] - 0.5**0.5) < 2 / 255
    with pytest.raises(ValueError, match="graph-picture"):
        shaders02.values("fn shade(pos: vec2f) -> vec3f { return vec3f(0.0); }", 5)


def test_the_notebook_checks_every_exercise_the_checks_name():
    spec = importlib.util.spec_from_file_location("shaders_checks02_names", ROOT / "tools" / "lesson.py")
    lesson = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lesson)
    named = [n for n, _ in lesson.exercises(FOLDER / "checks02.py")]
    asked = [int(m.group(1)) for c in _cells() if c["cell_type"] == "code" and (m := CHECK_CELL.match("".join(c["source"])))]
    assert asked == named == sorted(named)


def test_exercise_and_check_cells_are_handed_over_empty():
    if NOTEBOOK.stem in STARTED:
        pytest.skip("started: the cells hold his answers and their results")
    for cell in _cells():
        src = "".join(cell["source"])
        if cell["cell_type"] != "code":
            continue
        if EXERCISE_CELL.match(src):
            assert src.strip() == f"# Exercise {EXERCISE_CELL.match(src).group(1)}", src
            assert cell["outputs"] == [] and cell["execution_count"] is None, src
        elif CHECK_CELL.match(src):
            assert re.fullmatch(r"check\.ex\d+\(\.\.\.\)\s+# your WGSL, as a string", src), src
            assert cell["outputs"] == [] and cell["execution_count"] is None, src


def test_no_cell_kept_an_error_or_a_widget():
    """Worked cells keep their pictures and numbers; `live` cells are left for him to run."""
    for cell in _cells():
        src = "".join(cell["source"])
        for o in cell.get("outputs", []):
            assert o.get("output_type") != "error", src
            assert "application/vnd.jupyter.widget-view+json" not in o.get("data", {}), src
    assert "widgets" not in json.loads(NOTEBOOK.read_text())["metadata"] or NOTEBOOK.stem in STARTED


def test_every_worked_cell_was_run():
    if NOTEBOOK.stem in STARTED:
        pytest.skip("started")
    for cell in _cells():
        src = "".join(cell["source"])
        if cell["cell_type"] == "code" and not EXERCISE_CELL.match(src) and not CHECK_CELL.match(src) and "live(" not in src:
            assert cell["execution_count"] is not None, src
