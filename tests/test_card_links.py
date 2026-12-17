import glob
import json
from pathlib import Path

import card_links as cl
import lesson
import paths

ROOT = paths.REPO


def test_a_lesson_card_lands_on_its_exercise_section():
    w = cl.where(["ml", "nb::cnns/01", "ex::bias-gradient"], "")
    assert w.path.name == "01-modules-to-mlp.ipynb"
    assert w.label == "13. A gradient · exercise 13" and w.cell
    cells = json.loads(w.path.read_text())["cells"]
    assert "".join(next(c for c in cells if c.get("id") == w.cell)["source"]).startswith("## 13. A gradient")


def test_a_dsa_card_lands_on_its_prompt_cell_from_its_source():
    w = cl.where(["dsa", "ex::sfx-build"], "dsa/arrays/09-prefix-suffix")
    assert w.path.name == "09-prefix-suffix.ipynb" and w.label.endswith("· sfx-build")
    cells = json.loads(w.path.read_text())["cells"]
    assert next(c for c in cells if c.get("id") == w.cell)["metadata"]["dsa"] == {"role": "prompt", "id": "sfx-build"}


def test_no_exercise_means_the_notebook_top_and_no_notebook_means_nothing():
    w = cl.where(["nb::lean/01"], "")
    assert w.path.name.startswith("01-") and w.cell == ""
    assert cl.where([], "ARENA preparation") is None
    assert cl.where(["nb::cnns/99"], "") is None


def test_the_link_is_relative_to_the_drill_notebook():
    w = cl.where(["nb::cnns/01", "ex::relu"], "")
    md = cl.markdown(w, ROOT / "tools")
    assert md.startswith("*From [cnns/01-modules-to-mlp, 1. ReLU · exercise 1](../cnns/01-modules-to-mlp.ipynb#cell-id=")


def _names(nb_key: str) -> set[str]:
    path = cl.notebook(nb_key)
    assert path, nb_key
    cells = json.loads(path.read_text())["cells"]
    dsa = {c["metadata"]["dsa"]["id"] for c in cells if c.get("metadata", {}).get("dsa", {}).get("role") == "prompt"}
    checks = lesson.checks_file(path)
    return dsa | ({name for _, name in lesson.exercises(checks)} if checks.exists() else set())


def test_every_card_ex_names_an_exercise_of_its_notebook():
    bad = []
    for f in sorted(glob.glob(str(ROOT / "*" / "cards*.json"))):
        for i, c in enumerate(json.load(open(f))):
            if not c.get("ex"):
                continue
            key = c.get("nb") or next((t[4:] for t in c.get("tags", []) if t.startswith("nb::")), "") or c.get("source", "")
            if c["ex"] not in _names(key) or not cl.locate(cl.notebook(key), c["ex"]).cell:
                bad.append(f"{Path(f).relative_to(ROOT)}#{i}: {c['ex']}")
    assert not bad, bad
