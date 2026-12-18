# /// script
# requires-python = ">=3.10"
# dependencies = ["nbformat"]
# ///
"""Build or update a DSA notebook from its exercise module.

    python tools/dsa_sync.py arrays/02-while-loops.ipynb

The module (arrays/ex02_while_loops.py) is the source of truth: TITLE,
INTRO, optional SETUP_CELL, SECTIONS (heading -> explanation), EXERCISES (each
with prompt and section), optional SWEEPS (unchecked play cells, after the
exercises), optional CLOSING. Every generated cell is keyed in
metadata["dsa"] = {"role", "id"}.

On an existing notebook it updates the keyed cells that changed, inserts
missing ones after their predecessor, and follows the module's order if
exercises moved (your own cells move with the cell above them). It never
rewrites a learner cell once it exists (a %%try cell, or a sweep's
Prediction, code and What happened cells), except to clear the old `# your code`
placeholder from one nobody has typed in, and never touches outputs. Keyed
cells no longer in the module are reported as stale, and copy-pasted keyed
cells as duplicates; neither is deleted.

With --prune, stale teaching cells are removed, along with stale learner cells
nobody has typed in. A stale learner cell with anything in it is always kept.

Save and close the notebook in Jupyter before syncing, or Jupyter may offer to
overwrite the synced file with its own unsaved copy.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import nbformat

import dsa_spec
import scale
from teach import _load, reference_md

# Cells that hold Nathan's own work: created once, never rewritten.
LEARNER_ROLES = {"try", "predict", "play", "observed"}
PREDICT = "**Prediction** (write it before you run anything):\n\n"
OBSERVED = "**What happened, and was your prediction right?**\n\n"


def module_for(nb_path: Path) -> str:
    num, rest = Path(nb_path).stem.split("-", 1)
    return f"{Path(nb_path).parent.name}.ex{num}_{rest.replace('-', '_')}"


def _cell(kind: str, source: str, role: str, ex_id: str = ""):
    make = nbformat.v4.new_markdown_cell if kind == "md" else nbformat.v4.new_code_cell
    c = make(source)
    c.metadata["dsa"] = {"role": role, "id": ex_id}
    return c


def uses_line(used: list) -> str:
    """The **Uses** line restating the contract of each earlier exercise a prompt builds on."""
    def where(section: str) -> str:
        num = section.split(".", 1)[0]
        return f"from section {num}" if num.isdigit() else f"from {section}"
    return "**Uses** " + "; ".join(f"{u.contract} ({where(u.section)})" for u in used)


def desired_cells(module: str) -> list:
    m = _load(module)
    sections = getattr(m, "SECTIONS", {})
    out = [
        _cell("md", f"# {m.TITLE}\n\n{m.INTRO}", "intro"),
        _cell("code", f'%run ../tools/bootstrap.py\nuse("{module}")', "bootstrap"),
    ]
    if getattr(m, "SETUP_CELL", ""):
        out.append(_cell("code", m.SETUP_CELL, "setup"))
    current = None
    shown = getattr(m, "SHOW_RATINGS", True)     # False: the rating waits in the Reference
    for ex_id, ex in m.EXERCISES.items():
        if ex.section and ex.section != current:
            current = ex.section
            out.append(_cell("md", f"## {ex.section}\n\n{sections.get(ex.section, '')}".rstrip(), "section", ex.section))
        # A prompt that opens with its own heading keeps it on top, above the rating and the given block.
        head, body = "", ex.prompt
        if body.startswith("#"):
            head, _, body = body.partition("\n")
            body = body.lstrip("\n")
        prompt = f"{dsa_spec.block(ex.spec)}\n\n{body}" if ex.spec else body
        if shown and ex.rating is not None:
            prompt = f"*{scale.line(ex.rating)}*\n\n{prompt}"
        if head:
            prompt = f"{head}\n\n{prompt}"
        if ex.requires:
            prompt += "\n\n" + uses_line([m.EXERCISES[r] for r in ex.requires])
        out.append(_cell("md", prompt, "prompt", ex_id))
        if ex.how:
            out.append(_cell("md", f"**How:** {ex.how}", "how", ex_id))
        out.append(_cell("code", f"%%try {ex_id}\n", "try", ex_id))
        out.append(_cell("md", reference_md(ex, show_rating=not shown), "ref", ex_id))
    for sw_id, sw in getattr(m, "SWEEPS", {}).items():
        if sw.section and sw.section != current:
            current = sw.section
            out.append(_cell("md", f"## {sw.section}\n\n{sections.get(sw.section, '')}".rstrip(), "section", sw.section))
        out += [_cell("md", sw.prompt, "sweep", sw_id), _cell("md", PREDICT, "predict", sw_id),
                _cell("code", "", "play", sw_id), _cell("md", OBSERVED, "observed", sw_id)]
    if getattr(m, "CLOSING", ""):
        out.append(_cell("md", m.CLOSING, "closing"))
    return out


def _key(c):
    d = c.metadata.get("dsa")
    return (d["role"], d.get("id", "")) if d else None


def _label(key) -> str:
    return f"{key[0]} {key[1]}".strip()


def sync(nb_path: Path, prune: bool = False) -> list[str]:
    nb_path = Path(nb_path)
    desired = desired_cells(module_for(nb_path))
    if not nb_path.exists():
        nb = nbformat.v4.new_notebook(cells=desired)
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nbformat.write(nb, nb_path)
        return [f"created {nb_path.name} ({len(desired)} cells)"]

    nb = nbformat.read(nb_path, as_version=4)
    wanted = [_key(c) for c in desired]
    # Each keyed cell the module still wants owns the cells after it that it doesn't
    # want to place itself (your own cells, stale or duplicated keyed cells), so
    # they move with it. Cells before the first owner stay at the top.
    leading: list = []
    blocks: dict = {}
    order_before: list = []
    counts = Counter(_key(c) for c in nb.cells if _key(c))
    current = None
    for c in nb.cells:
        k = _key(c)
        if k in wanted and k not in blocks:
            blocks[k] = [c]
            order_before.append(k)
            current = k
        else:
            (blocks[current] if current else leading).append(c)

    changes: list[str] = []
    out = list(leading)
    for want in desired:
        k = _key(want)
        if k in blocks:
            have = blocks[k][0]
            if k[0] in LEARNER_ROLES:
                if k[0] == "try" and have.source == f"%%try {k[1]}\n# your code":  # the old placeholder, untouched
                    have.source = want.source
                    changes.append(f"cleared placeholder {k[1]}")
            elif have.source != want.source:
                have.source = want.source
                changes.append(f"updated {_label(k)}")
            out.extend(blocks[k])
        else:
            out.append(want)
            changes.append(f"added {_label(k)}")
    if order_before != [k for k in wanted if k in blocks]:
        changes.append("reordered")
    wanted_set = set(wanted)
    if prune:
        def untyped(c) -> bool:
            k = _key(c)
            blank = {"", f"%%try {k[1]}", f"%%try {k[1]}\n# your code".strip(), PREDICT.strip(), OBSERVED.strip()}
            return k[0] not in LEARNER_ROLES or c.source.strip() in blank
        kept = []
        for c in out:
            k = _key(c)
            if k and k not in wanted_set and untyped(c):
                changes.append(f"removed stale {_label(k)}")
                counts[k] -= 1
            else:
                kept.append(c)
        out = kept
    if changes:
        nb.cells = out
        nbformat.write(nb, nb_path)

    stale = [f"stale: {_label(k)}" for k, n in counts.items() if k not in wanted_set and n > 0]
    dups = [f"duplicate: {_label(k)} ({n} cells)" for k, n in counts.items() if n > 1]
    return changes + stale + dups

def reset(nb_path: Path) -> int:
    """Write the notebook again as the module gives it: every answer cell blank, every output
    gone, and any cell of his own removed. For working a notebook through a second time.
    Returns how many answer cells had something typed in them."""
    nb_path = Path(nb_path)
    desired = desired_cells(module_for(nb_path))
    blank = {_key(c): c.source.strip() for c in desired if _key(c) and _key(c)[0] in LEARNER_ROLES}
    nb = nbformat.read(nb_path, as_version=4)
    typed = sum(1 for c in nb.cells if _key(c) in blank and c.source.strip() != blank[_key(c)])
    nb.cells = desired
    nbformat.write(nb, nb_path)
    return typed


def _dirty(nb_path: Path) -> bool:
    """Whether git has work in this notebook that isn't committed yet (so a reset would lose it)."""
    import subprocess
    r = subprocess.run(["git", "status", "--porcelain", "--", nb_path.name], cwd=nb_path.resolve().parent, capture_output=True, text=True)
    return r.returncode != 0 or bool(r.stdout.strip())


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parent)]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--reset" in sys.argv:
        path = Path(args[0])
        if _dirty(path) and "--force" not in sys.argv:
            sys.exit(f"{path.name} has work that isn't committed yet, and a reset would lose it. Commit it first (or pass --force).")
        n = reset(path)
        print(f"Reset {path.name}: {n} answer cells cleared. The answers you had are in git: git log -- {path}")
        sys.exit(0)
    for line in sync(Path(args[0]), prune="--prune" in sys.argv) or ["up to date"]:
        print(line)
