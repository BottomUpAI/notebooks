"""Helpers for the one-time builder script of an ML atom notebook (see docs/ml.md).

A builder script calls md(), code() and exercise() in order, then main(). It is run twice:

    python buildNN.py solved OUT.ipynb             # exercise cells hold the solutions, for executing
    python buildNN.py blank NOTEBOOK.ipynb EXECUTED.ipynb   # stubs, with outputs copied from EXECUTED

Once Nathan has started answering in a notebook, the notebook is the source: edit it in place
and never rebuild it.

The checks file beside the notebook declares each check with `@exercise(n, "name")` from
tools/lesson.py (see docs/ml.md): never a reporting helper of its own.
"""
import json
import sys

CELLS = []  # (kind, source, tag)   tag: None | ("exercise", solution) | "check"


def md(text):
    CELLS.append(("markdown", text.strip("\n"), None))


def code(text):
    CELLS.append(("code", text.strip("\n"), None))


def exercise(n, stub, check, solution):
    """An `# Exercise n` cell holding `stub`, its check cell, and the collapsed solution."""
    CELLS.append(("code", f"# Exercise {n}\n" + stub.strip("\n"), ("exercise", solution.strip("\n"))))
    if check:
        CELLS.append(("code", check, "check"))
        md(f"<details>\n<summary>Solution to exercise {n}</summary>\n\n```python\n{solution.strip(chr(10))}\n```\n\n</details>")


def build(mode, executed=None):
    outputs = {}
    if executed:
        for c in json.load(open(executed))["cells"]:
            if c["cell_type"] == "code":
                outputs["".join(c["source"])] = c.get("outputs", [])
    cells = []
    for kind, src, tag in CELLS:
        solved = src
        if isinstance(tag, tuple):
            solved = tag[1]
            if mode == "solved":
                src = solved
        cell = {"cell_type": kind, "id": f"c{len(cells):03d}", "metadata": {}, "source": src}
        if kind == "code":
            keep = mode == "blank" and tag is None
            cell.update(execution_count=None, outputs=outputs.get(solved, []) if keep else [])
        cells.append(cell)
    meta = {"kernelspec": {"display_name": "Python (Bottom-Up Labs notebooks)", "language": "python",
                           "name": "bottomuplabs-notebooks"},
            "language_info": {"name": "python"}}
    return {"cells": cells, "metadata": meta, "nbformat": 4, "nbformat_minor": 5}


def main():
    mode, out = sys.argv[1], sys.argv[2]
    nb = build(mode, sys.argv[3] if len(sys.argv) > 3 else None)
    json.dump(nb, open(out, "w"), indent=1, ensure_ascii=False)
