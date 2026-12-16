import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import ask
import explainer
import paths
import teach

from test_explainer import FakeClient

ROOT = Path(__file__).resolve().parent.parent


# ---------- A notebook, a kernel and an answerer, all fake ----------

def md(text, **meta):
    return {"cell_type": "markdown", "id": f"m{abs(hash(text)) % 10**8}", "metadata": meta, "source": text.splitlines(keepends=True)}


def code(text, id=None, out="", **meta):
    outputs = [{"output_type": "stream", "name": "stdout", "text": [out]}] if out else []
    return {"cell_type": "code", "id": id or f"c{abs(hash(text)) % 10**8}", "metadata": meta, "outputs": outputs,
            "execution_count": None, "source": text.splitlines(keepends=True)}


SOLUTION = "def relu(x):\n    return x.clamp(min=0)"

CELLS = [
    md("# 1 · Modules\n\nWe build a small network."),
    code("import torch", id="imports"),
    md("## 1. ReLU\n\n**ReLU** replaces every negative number with zero."),
    code("x5 = torch.tensor([-2.0, 3.0])", id="worked", out="tensor([0., 3.])\n"),
    md("**Exercise 1.** Write `relu`."),
    code("# Exercise 1\ndef relu(x):\n    return ...", id="ex1"),
    code("check.ex1(relu)", id="check1", out="Exercise 1: not yet. Negatives should become zero.\n"),
    md(f"<details>\n<summary>Solution to exercise 1</summary>\n\n```python\n{SOLUTION}\n```\n\n</details>"),
    md("## 2. The affine map\n\nAn **affine map** turns a row of inputs into a row of outputs.\n\n```python\n# not a heading\n```"),
    code("W @ x + b", id="affine"),
    md("## What we have\n\nA table."),
]


@pytest.fixture
def notebook(tmp_path):
    def write(cells=CELLS, name="cnns/01-modules.ipynb"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}))
        return path
    return write


class Shell:
    """What ask() reads from IPython: what has been run, and the id of the cell that is running."""

    def __init__(self, inputs, cell_id=None, vsc=None):
        self.user_ns = {"__vsc_ipynb_file__": vsc} if vsc else {}
        self.history_manager = SimpleNamespace(input_hist_raw=["", *inputs])
        self.kernel = SimpleNamespace(get_parent=lambda: {"metadata": {"cellId": cell_id} if cell_id else {}})
        self.replaced = []

    def set_next_input(self, text, replace=False):
        self.replaced.append((text, replace))

    def transform_cell(self, cell):
        return cell


@pytest.fixture
def kernel(monkeypatch, tmp_path):
    """Stand in for the kernel: kernel(notebook, inputs, cell_id) makes ask() see that session."""
    monkeypatch.delenv("JPY_SESSION_NAME", raising=False)
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(ask, "_widget", lambda ip: None)      # tests read what is printed, unless they give a widget

    def start(notebook=None, inputs=(), cell_id=None, vsc=None):
        if notebook is not None:
            monkeypatch.setenv("JPY_SESSION_NAME", str(notebook))
        shell = Shell(list(inputs), cell_id, vsc)
        monkeypatch.setattr(ask, "_ip", lambda: shell)
        return shell
    return start


@pytest.fixture
def answered(monkeypatch):
    """Record every question instead of calling Claude."""
    calls = []

    def fake(family, where, question, earlier=()):
        calls.append(SimpleNamespace(family=family, where=where, question=question, earlier=earlier))
        return "It means this.\n\nSee section 1."

    monkeypatch.setattr(explainer, "answer", fake)
    return calls


def logged(tmp_path):
    log = tmp_path / "notebook-questions.jsonl"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


# ---------- arena/: refused, by path, with no call ----------

@pytest.mark.parametrize("path", ["arena/01-transformers.ipynb", "arena/week1/part2.ipynb", "Arena/x.ipynb"])
def test_refuses_a_notebook_under_arena(tmp_path, path):
    assert ask.refusal(tmp_path / path, tmp_path) == ask.ARENA_LINE


@pytest.mark.parametrize("path", ["arena-preparation/einops-basics/einops-basics.ipynb", "arrays/05-two-pointers.ipynb",
                                  "cnns/arena.ipynb"])
def test_answers_outside_arena(tmp_path, path):
    assert ask.refusal(tmp_path / path, tmp_path) is None


def test_refuses_by_working_directory_when_the_path_is_unknown(tmp_path):
    assert ask.refusal(None, tmp_path / "arena") == ask.ARENA_LINE
    assert ask.refusal(None, tmp_path / "arena" / "week1") == ask.ARENA_LINE
    assert ask.refusal(None, tmp_path / "cnns") is None


def test_refuses_by_working_directory_even_when_the_path_says_elsewhere(tmp_path):
    """A stale path (the notebook was moved after its kernel started) must not open arena/."""
    assert ask.refusal(tmp_path / "cnns" / "01.ipynb", tmp_path / "arena") == ask.ARENA_LINE


def test_refuses_through_a_link_into_arena(tmp_path):
    (tmp_path / "arena").mkdir()
    (tmp_path / "arena" / "x.ipynb").write_text("{}")
    (tmp_path / "elsewhere").symlink_to(tmp_path / "arena")
    assert ask.refusal(tmp_path / "elsewhere" / "x.ipynb", tmp_path) == ask.ARENA_LINE
    assert ask.refusal(None, tmp_path / "elsewhere") == ask.ARENA_LINE


@pytest.fixture
def no_call(monkeypatch):
    def never(*a, **kw):
        raise AssertionError("ask() called Claude where it must refuse")
    monkeypatch.setattr(explainer, "answer", never)
    monkeypatch.setattr(explainer, "complete", never)


def test_ask_under_arena_prints_one_line_and_calls_nothing(notebook, kernel, no_call, capsys, tmp_path):
    nb = notebook(name="arena/01-transformers.ipynb")
    kernel(nb, ['ask("what is attention?")'])
    ask.ask("what is attention?")
    assert capsys.readouterr().out == ask.ARENA_LINE + "\n"
    assert logged(tmp_path) == []


def test_ask_under_arena_refuses_without_a_path(notebook, kernel, no_call, capsys, monkeypatch, tmp_path):
    nb = notebook(name="arena/01-transformers.ipynb")
    kernel(None, ['ask("what is attention?")'])
    monkeypatch.chdir(nb.parent)
    ask.ask("what is attention?")
    assert capsys.readouterr().out == ask.ARENA_LINE + "\n"


def test_ask_under_arena_refuses_in_vs_code_and_with_no_kernel(notebook, kernel, no_call, capsys, monkeypatch):
    nb = notebook(name="arena/01-transformers.ipynb")
    kernel(None, ['ask("q")'], vsc=str(nb))
    ask.ask("q")
    assert capsys.readouterr().out == ask.ARENA_LINE + "\n"
    monkeypatch.setattr(ask, "_ip", lambda: None)
    monkeypatch.chdir(nb.parent)
    ask.ask("q")
    assert capsys.readouterr().out == ask.ARENA_LINE + "\n"


def test_the_cell_magic_refuses_under_arena_too(notebook, kernel, no_call, capsys):
    magics = {}
    ip = SimpleNamespace(push=lambda names: None,
                         register_magic_function=lambda fn, magic_kind, magic_name: magics.update({magic_name: fn}))
    ask.load_ipython_extension(ip)
    kernel(notebook(name="arena/x.ipynb"), ["%%ask\nwhy?"])
    magics["ask"]("", "why?")
    assert capsys.readouterr().out == ask.ARENA_LINE + "\n"


def test_refuses_in_the_drill(tmp_path):
    assert ask.refusal(tmp_path / "tools" / "drill.ipynb", tmp_path / "tools") == ask.DRILL_LINE


# ---------- Which notebook ----------

def test_notebook_path_from_jupyterlab_and_vs_code(monkeypatch, tmp_path):
    monkeypatch.delenv("JPY_SESSION_NAME", raising=False)
    assert ask.notebook_path(Shell([])) is None
    monkeypatch.setenv("JPY_SESSION_NAME", str(tmp_path / "a.ipynb"))
    assert ask.notebook_path(Shell([])) == tmp_path / "a.ipynb"
    assert ask.notebook_path(Shell([], vsc=str(tmp_path / "b.ipynb"))) == tmp_path / "b.ipynb"
    monkeypatch.setenv("JPY_SESSION_NAME", "console-1-abc")       # a console's session is no notebook
    assert ask.notebook_path(Shell([])) is None


def test_guess_takes_the_notebook_that_holds_what_was_run(notebook, tmp_path):
    notebook(name="cnns/01-modules.ipynb")
    other = notebook([md("# Other"), code("import torch", id="imports"), code("y = 2", id="y")], name="cnns/02-other.ipynb")
    assert ask._guess(tmp_path / "cnns", ["import torch", "y = 2", 'ask("q")']) == other
    assert ask._guess(tmp_path / "cnns", ["import torch"]) is None          # both hold it: no guess
    assert ask._guess(tmp_path / "cnns", ["nothing saved"]) is None


# ---------- Which cell, which section ----------

def test_locate_by_cell_id_then_by_source():
    assert ask.locate(CELLS, "affine", ['ask("q")']) == (9, True)
    assert ask.locate(CELLS, None, ["import torch", "W @ x + b"]) == (9, True)
    assert ask.locate(CELLS, "not-saved-yet", ["import torch", "W @ x + b"]) == (9, True)


def test_a_new_cell_sits_below_the_latest_saved_cell_he_ran():
    assert ask.locate(CELLS, "new", ["import torch", "x5 = torch.tensor([-2.0, 3.0])", 'ask("q")']) == (3, False)


def test_an_edited_exercise_cell_is_known_by_its_name():
    ran = ["import torch", "# Exercise 1\ndef relu(x):\n    return x * 0", "scratch = 1", 'ask("q")']
    assert ask.locate(CELLS, None, ran) == (5, False)


def test_locate_finds_nothing_when_nothing_run_is_saved():
    assert ask.locate(CELLS, None, ["a = 1", 'ask("q")']) == (None, False)


def test_section_runs_from_its_heading_to_the_next():
    assert ask.section(CELLS, 5) == (2, 8, "1. ReLU")
    assert ask.section(CELLS, 9) == (8, 10, "2. The affine map")       # the fenced "# not a heading" is no heading
    assert ask.section(CELLS, 1) == (0, 2, "1 · Modules")              # the introduction ends at the first section


def test_exercise_key():
    assert ask.exercise_key("%%try ends-count alone\ndef f(): ...") == "ends-count"
    assert ask.exercise_key("def neuron(h):\n    # Exercise 3\n    return h") == "Exercise 3"
    assert ask.exercise_key("check.ex3(neuron)") is None


# ---------- What is sent ----------

def test_where_sends_the_section_the_exercise_and_no_solution(notebook):
    nb = notebook()
    ran = ["import torch", "# Exercise 1\ndef relu(x):\n    return x * 0", "check.ex1(relu)", 'ask("why zero?")']
    w = ask.where(nb, "new-cell", ran)
    assert (w.notebook, w.section, w.exercise, w.family) == ("cnns/01-modules", "1. ReLU", "exercise-1", "ml")
    assert w.line == "(cnns/01-modules · 1. ReLU · exercise-1)"
    assert '"1 · Modules"' in w.text and "1. ReLU   <- he is here" in w.text
    assert "**ReLU** replaces every negative number" in w.text
    assert "return x * 0" in w.text and "return ..." not in w.text        # his latest run, not the saved stub
    assert "Negatives should become zero" in w.text                        # the check's saved output
    assert "[He asked from a new cell just below this one.]" in w.text
    assert "affine map** turns" not in w.text                              # the next section stays out
    assert SOLUTION not in w.text and "clamp" not in w.text and "<details" not in w.text
    assert ask.WITHHELD in w.text


def test_where_reads_the_exercise_name_from_the_checks_file(notebook):
    nb = notebook()
    (nb.parent / "checks01.py").write_text('EXERCISES = {1: "relu"}\n\ndef ex1(f):\n    pass\n')
    assert ask.where(nb, "check1", ["check.ex1(relu)"]).exercise == "relu"


def test_where_shows_what_else_is_in_the_cell_he_asked_from(notebook):
    w = ask.where(notebook(), "affine", ['W2 = W.T\nask("what does @ do?")'])
    assert "[code]\nW2 = W.T\n\n[He asked from this cell.]" in w.text and "ask(" not in w.text
    w = ask.where(notebook(), "affine", ["%%ask\nwhat does @ do?"])
    assert "[He asked from this cell.]" in w.text and "what does @ do?" not in w.text


def test_an_edited_cell_loses_its_saved_output(notebook):
    cells = [md("# T"), md("## 1. S"), code("# Exercise 1\na = ...", id="e", out="saved-output-of-old-code\n")]
    w = ask.where(notebook(cells), "new", ["# Exercise 1\na = 2", 'ask("q")'])
    assert "a = 2" in w.text and "saved-output-of-old-code" not in w.text
    w = ask.where(notebook(cells), "new", ["# Exercise 1\na = ...", 'ask("q")'])
    assert "saved-output-of-old-code" in w.text


def test_where_without_a_place_sends_the_outline_only(notebook):
    w = ask.where(notebook(), None, ["never_saved = 1", 'ask("q")'])
    assert w.section == "" and "2. The affine map" in w.text and "could not be found" in w.text
    assert "Save it and ask again" in w.line


def test_an_unreadable_notebook_sends_nothing(tmp_path):
    (tmp_path / "bad.ipynb").write_text("not json")
    w = ask.where(tmp_path / "bad.ipynb", None, [])
    assert w.notebook == "" and "Couldn't tell which notebook" in w.line


def test_a_long_section_keeps_its_heading_and_the_cells_near_him(notebook, monkeypatch):
    monkeypatch.setattr(ask, "SECTION_LIMIT", 400)
    cells = [md("# T"), md("## 1. Long")] + [code(f"far_{i} = '{'x' * 90}'", id=f"f{i}") for i in range(8)] + [code("near = 1", id="near")]
    w = ask.where(notebook(cells), "new", ["near = 1", 'ask("q")'])
    assert "## 1. Long" in w.text and "near = 1" in w.text and "far_7" in w.text
    assert "far_0" not in w.text and "cells left out here]" in w.text


def test_pictures_and_errors_in_saved_outputs_become_words():
    cell = code("plot()", id="p")
    cell["outputs"] = [{"output_type": "display_data", "data": {"image/png": "iVBOR...", "text/plain": ["<Figure>"]}},
                       {"output_type": "error", "ename": "NameError", "evalue": "name 'q' is not defined", "traceback": []},
                       {"output_type": "stream", "name": "stdout", "text": "\x1b[1;32m✅ ok\x1b[0m\n"}]
    assert ask._outputs(cell) == "[a picture]\nNameError: name 'q' is not defined\n✅ ok"


def test_family_goes_by_try_cells_then_by_subject():
    assert ask.family("anything/01", [code("%%try by-value\ndef f(): ...")]) == "dsa"
    assert [ask.family(f"{s}/01", []) for s in ("arrays", "cnns", "tensors", "shaders", "nes", "lean", "arena-preparation", "other")] == \
        ["dsa", "ml", "ml", "shader", "nes", "lean", "ml", ""]
    assert ask.family("math/01", []) == "math"


# ---------- DSA: the reference is withheld and his latest code is rechecked ----------

EX = '''from teach import Exercise
EXERCISES = {"double": Exercise(setup="", tests="assert double([1, 2]) == [2, 4]",
                                solution="def double(xs):\\n    return [2 * x for x in xs]")}
'''


@pytest.fixture
def dsa(notebook, tmp_path, monkeypatch):
    (tmp_path / "exmod_ask.py").write_text(EX)
    monkeypatch.syspath_prepend(str(tmp_path))
    teach.use("exmod_ask")
    ex = teach.EXERCISES["double"]
    return notebook([
        md("# Arrays 1"), code('%run ../tools/bootstrap.py\nuse("exmod_ask")', id="boot"),
        md("## 1. Doubling\n\n`out` holds twice each item seen so far."),
        code("%%try double\ndef double(xs):\n    return xs", id="try", out="❌ double\n", dsa={"id": "double", "role": "try"}),
        md(teach.reference_md(ex), dsa={"id": "double", "role": "ref"}),
    ], name="arrays/01-traversal.ipynb")


def test_dsa_where_rechecks_his_latest_code_and_withholds_the_reference(dsa):
    ran = ['%run ../tools/bootstrap.py\nuse("exmod_ask")', "%%try double\ndef double(xs):\n    return xs + xs", 'ask("q")']
    w = ask.where(dsa, None, ran, Shell(ran))
    assert (w.family, w.exercise, w.section) == ("dsa", "double", "1. Doubling")
    assert "It fails its checks:" in w.text and "assert double([1, 2]) == [2, 4]" in w.text
    assert "return xs + xs" in w.text and "2 * x" not in w.text and "Reference" not in w.text
    ran[1] = "%%try double\ndef double(xs):\n    return [x + x for x in xs]"
    assert "It passes its checks." in ask.where(dsa, None, ran, Shell(ran)).text


def test_no_reference_solution_leaves_any_lesson_notebook():
    """Every tracked notebook, asked from each of its exercise cells: no <details> block is sent."""
    tracked = subprocess.run(["git", "ls-files", "*.ipynb"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert tracked
    asked = 0
    for name in tracked:
        nb = ROOT / name
        cells = ask._cells(nb)
        if not cells or name == "tools/drill.ipynb":
            continue
        spots = [c for c in cells if c.get("cell_type") == "code" and ask.exercise_key(ask._source(c))]
        for c in spots or [c for c in cells if c.get("cell_type") == "code"][:1]:
            w = ask.where(nb, None, [ask._source(c), 'ask("q")'])
            asked += 1
            assert "<details" not in w.text.lower() and "<summary" not in w.text.lower(), name
            assert len(w.text) < 3 * ask.SECTION_LIMIT, name
    assert asked > 50


# ---------- The prompt ----------

def test_answer_sends_where_the_question_and_the_house_rules():
    c = FakeClient("Short answer.")
    out = explainer.answer("dsa", "Notebook: arrays/05", "why lo < hi?", client=c)
    assert out == "Short answer."
    assert c.seen["messages"] == [{"role": "user", "content": "Notebook: arrays/05\n\nHis question: why lo < hi?"}]
    system = c.seen["system"]
    assert "Explain and point; don't do his exercise." in system and "Never write the answer to the exercise he is on" in system
    assert "Open with the meaning" in system and "one small concrete instance before the general" in system
    assert "likely wrong move" in system and "No encouragement" in system and "60-150 words" in system
    assert explainer.LEARNER in system


def test_dsa_rule_forbids_traces_tables_and_the_solution():
    rule = explainer.FAMILY_RULES["dsa"]
    assert "contract" in rule and "meaning line" in rule
    assert "Never trace code step by step" in rule and "table of values" in rule and "even when he asks for a trace" in rule
    assert "Never hand over the solution to the exercise he is on" in rule
    c = FakeClient()
    explainer.answer("dsa", "w", "q", client=c)
    assert rule in c.seen["system"]
    explainer.answer("ml", "w", "q", client=c)
    assert rule not in c.seen["system"] and explainer.FAMILY_RULES["ml"] in c.seen["system"]
    explainer.answer("", "w", "q", client=c)
    assert c.seen["system"] == explainer.ASK_SYSTEM


def test_earlier_exchanges_come_first():
    c = FakeClient()
    explainer.answer("ml", "where", "and now?", (("first q", "first a"),), client=c)
    assert [m["role"] for m in c.seen["messages"]] == ["user", "assistant", "user"]
    assert c.seen["messages"][0]["content"] == "His question: first q" and c.seen["messages"][1]["content"] == "first a"


def test_the_card_explainer_prompt_still_describes_him():
    assert explainer.SYSTEM.startswith("You explain one spaced-repetition card to the learner who just drilled it. He is an experienced")
    assert explainer.LEARNER + " About 150-250 words" in explainer.SYSTEM


# ---------- ask() ----------

def test_ask_prints_where_and_the_answer_and_notes_the_question(notebook, kernel, answered, capsys, tmp_path):
    nb = notebook()
    kernel(nb, ["import torch", "check.ex1(relu)", 'ask("why zero?")'], cell_id="not-saved")
    assert ask.ask("  why zero?  ") is None
    out = capsys.readouterr().out
    assert out == "why zero?\n(cnns/01-modules · 1. ReLU · exercise-1)\nIt means this.\n\nSee section 1.\n" + ask.SAVED_LINE + "\n"
    (call,) = answered
    assert (call.family, call.question, call.earlier) == ("ml", "why zero?", ())
    assert "The section he is in:" in call.where and "The exercise he is on: `exercise-1`." in call.where
    (line,) = logged(tmp_path)
    assert {k: line[k] for k in ("notebook", "section", "exercise", "question", "answered")} == {
        "notebook": "cnns/01-modules", "section": "1. ReLU", "exercise": "exercise-1", "question": "why zero?", "answered": True}


def test_ask_remembers_the_last_exchanges_in_a_notebook(notebook, kernel, answered):
    kernel(notebook(), ["import torch", 'ask("q")'])
    for n in range(5):
        ask.ask(f"q{n}")
    assert [q for q, _ in answered[-1].earlier] == ["q1", "q2", "q3"]


def test_ask_guesses_the_notebook_when_the_front_end_names_none(notebook, kernel, answered, capsys, monkeypatch):
    nb = notebook()
    kernel(None, ["import torch", "W @ x + b", 'ask("q")'])
    monkeypatch.chdir(nb.parent)
    ask.ask("q")
    assert capsys.readouterr().out.startswith("q\n(cnns/01-modules · 2. The affine map)")


def test_ask_without_a_notebook_still_answers_and_says_so(kernel, answered, capsys):
    kernel(None, ['ask("q")'])
    ask.ask("q")
    assert "Couldn't tell which notebook" in capsys.readouterr().out
    assert answered[0].family == "" and "could not be worked out" in answered[0].where


def test_an_empty_question_asks_nothing(notebook, kernel, no_call, capsys, tmp_path, monkeypatch):
    def no_stdin(prompt):
        raise RuntimeError("raw_input was called, but this frontend does not support input requests.")
    monkeypatch.setattr("builtins.input", no_stdin)
    kernel(notebook(), ["ask()"])
    ask.ask("   ")
    assert capsys.readouterr().out == ask.EMPTY_LINE + "\n" and logged(tmp_path) == []


def test_without_a_key_it_says_so_and_notes_the_question(notebook, kernel, capsys, tmp_path):
    """No fake here: conftest leaves explainer without a key, which is what keeps tests off the API."""
    kernel(notebook(), ["import torch", 'ask("q")'])
    ask.ask("q")
    assert "Couldn't answer (no ANTHROPIC_API_KEY" in capsys.readouterr().out
    assert [line["answered"] for line in logged(tmp_path)] == [False]


def test_a_machine_without_the_private_folder_notes_nothing(notebook, kernel, answered, monkeypatch, tmp_path):
    monkeypatch.setattr(ask, "_log", lambda: tmp_path / "nobody" / "drill" / "notebook-questions.jsonl")
    kernel(notebook(), ["import torch", 'ask("q")'])
    ask.ask("q")
    assert not (tmp_path / "nobody").exists()


def test_the_log_is_in_the_private_folder():
    assert paths.questions_log() == paths.PRIVATE / "drill" / "notebook-questions.jsonl"
    assert not paths.questions_log().is_relative_to(paths.REPO)


def test_the_extension_gives_ask_and_the_cell_magic(notebook, kernel, answered):
    pushed, magics = {}, {}
    ip = SimpleNamespace(push=pushed.update,
                         register_magic_function=lambda fn, magic_kind, magic_name: magics.update({(magic_kind, magic_name): fn}))
    ask.load_ipython_extension(ip)
    assert pushed == {"ask": ask.ask} and list(magics) == [("cell", "ask")]
    kernel(notebook(), ["import torch", "%%ask\nwhy `@` and not \"*\"?"])
    magics["cell", "ask"]("", 'why `@` and not "*"?\n')
    assert answered[0].question == 'why `@` and not "*"?'


def test_bootstrap_loads_ask():
    assert '"load_ext", "ask"' in (ROOT / "tools" / "bootstrap.py").read_text()


# ---------- Nothing of the question or the answer stays in the saved notebook ----------

@pytest.mark.parametrize("source, left", [
    ('ask("why zero?")', ""),
    ('x = 1\nask("why zero?")\ny = 2', "x = 1\ny = 2"),
    ('ask("""why\nzero?""")\ny = 2', "y = 2"),
    ('ask(\n    "why zero?"\n)', ""),
    ("%%ask\nwhy zero?\nand why here?", ""),
    ("ask()", ""),
    ('%time x = 1\nask("why zero?")', "%time x = 1"),          # doesn't parse as Python: by lines
    ("mask(x)\nprint(task('a'))", "mask(x)\nprint(task('a'))"),
])
def test_without_question(source, left):
    assert ask.without_question(source) == left


def test_ask_has_the_front_end_take_the_question_out_of_the_cell(notebook, kernel, answered):
    shell = kernel(notebook(), ["import torch", 'W2 = 1\nask("why zero?")'])
    ask.ask("why zero?")
    assert shell.replaced == [("W2 = 1", True)]


def test_the_question_is_taken_out_even_where_ask_refuses(notebook, kernel, no_call):
    shell = kernel(notebook(name="arena/x.ipynb"), ['ask("what is attention?")'])
    ask.ask("what is attention?")
    assert shell.replaced == [("", True)]


def test_with_a_widget_nothing_is_printed_into_the_cell(notebook, kernel, answered, capsys, monkeypatch):
    widget = SimpleNamespace(outputs=())
    monkeypatch.setattr(ask, "_widget", lambda ip: widget)
    kernel(notebook(), ["import torch", "check.ex1(relu)", 'ask("why zero?")'])
    ask.ask("why zero?")
    assert capsys.readouterr().out == ""
    (shown,) = widget.outputs
    assert shown["text"] == "why zero?\n(cnns/01-modules · 1. ReLU · exercise-1)\n\nIt means this.\n\nSee section 1.\n"


def test_a_failed_call_is_shown_in_the_widget_too(notebook, kernel, capsys, monkeypatch):
    widget = SimpleNamespace(outputs=())
    monkeypatch.setattr(ask, "_widget", lambda ip: widget)
    kernel(notebook(), ["import torch", 'ask("q")'])
    ask.ask("q")
    assert capsys.readouterr().out == "" and "Couldn't answer (no ANTHROPIC_API_KEY" in widget.outputs[0]["text"]


def test_ask_with_no_question_takes_it_at_a_prompt_and_wipes_the_echo(notebook, kernel, answered, monkeypatch):
    import IPython.display
    wiped = []
    monkeypatch.setattr(IPython.display, "clear_output", lambda *a, **kw: wiped.append(True))
    monkeypatch.setattr("builtins.input", lambda prompt: "  why zero?  ")
    shell = kernel(notebook(), ["import torch", "ask()"])
    ask.ask()
    assert answered[0].question == "why zero?" and wiped == [True]
    assert shell.replaced == [("", True)]


CALL = __import__("re").compile(r"^\s*%%ask\b|(?<![\w.])ask\(", __import__("re").M)


def test_no_tracked_notebook_holds_an_ask_cell():
    """The net under the two measures above: a stray ask cell fails here before it reaches main."""
    tracked = subprocess.run(["git", "ls-files", "*.ipynb"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert tracked
    stray = [f"{name} (cell {i})" for name in tracked for i, c in enumerate(ask._cells(ROOT / name) or [])
             if c.get("cell_type") == "code" and CALL.search(ask._source(c))]
    assert not stray, "ask cells left in notebooks: " + ", ".join(stray)
    assert CALL.search('x = 1\nask("q")') and CALL.search("%%ask\nq") and not CALL.search("mask(x); t.ask(1)")
