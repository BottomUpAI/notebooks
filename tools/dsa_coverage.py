"""Check that every finished DSA notebook section has its card in Anki.

Run: uv run tools/dsa_coverage.py   (with Anki open; without it, drafts only)

For each <subject>/exNN_name.py (the DSA subjects in tracker.SUBJECTS): how many of the notebook's %%try cells pass,
and for each section's atom tag (the module's ATOMS, in section order) how many
cards are drafted in cardsNN*.json and how many are in Anki. A notebook is
`planned` (no notebook), `drafted` (not every cell passes), `done` (every cell
passes) or `drilled` (done, and every section has a card in Anki). It flags
finished sections with no card, drafted cards never added, and rows of
docs/dsa-atoms.md whose Status disagrees. Exits 1 if it flagged anything.

Rungs (Dec 25, 2026): an entry flagged `Exercise(rung=...)` is an easier step toward a card he keeps
missing, added to a notebook after it was finished (docs/predictions.md). Its %%try cell is counted
apart (`rungs`, `rungs_passed`), and its section owes no atom tag, so a notebook finished before its
rungs stays finished: card_hold doesn't hold its cards again, and schedule's rule 3 doesn't see a redo.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
PREFIX = "atom::"


@dataclass
class Notebook:
    key: str               # "arrays/05-two-pointers", as atoms.md writes it
    sections: list         # [(heading, atom tag)]
    tries: int
    passed: int
    drafted: Counter       # atom tag -> cards drafted
    rungs: int = 0         # %%try cells of rung entries, counted apart from `tries`
    rungs_passed: int = 0

    @property
    def finished(self) -> bool:
        """Every %%try cell of the notebook as it is now passes, rungs left out. A notebook reset to
        blank for a second pass is unfinished until it is done again."""
        return self.tries > 0 and self.passed == self.tries

    def status(self, in_anki: Counter | None) -> str:
        if not self.tries:
            return "planned"
        if not self.finished:
            return "drafted"
        if in_anki is not None and all(in_anki[a] for _, a in self.sections):
            return "drilled"
        return "done"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _passing(nb_path: Path, skip=(), only=None) -> tuple[int, int]:
    """(how many %%try cells, how many pass as saved), leaving out the exercise ids in `skip`, or
    counting only those in `only`."""
    if not nb_path.exists():
        return 0, 0
    cells = []
    for c in json.loads(nb_path.read_text())["cells"]:
        src = "".join(c["source"])
        if c["cell_type"] != "code" or not src.startswith("%%try"):
            continue
        ex_id = (src.split() + [""])[1]
        if ex_id in skip or (only is not None and ex_id not in only):
            continue
        cells.append(c)
    return len(cells), sum("✅" in json.dumps(c.get("outputs", []), ensure_ascii=False) for c in cells)


def notebooks(folders=None, nn: str = "[0-9][0-9]") -> list[Notebook]:
    """The notebooks of the given subject folders; by default, the DSA subjects of this repository.
    `nn` picks one notebook by number ("09")."""
    if folders is None:
        import tracker
        folders = [ROOT / subject for subject in tracker.SUBJECTS["DSA"]]
    out = []
    for path in sorted(p for folder in folders for p in Path(folder).glob(f"ex{nn}_*.py")):
        mod = _load(path)
        nn, name = path.stem[2:4], path.stem[5:].replace("_", "-")
        rungs = {ex_id for ex_id, e in mod.EXERCISES.items() if getattr(e, "rung", "")}
        headings = list(dict.fromkeys(e.section for ex_id, e in mod.EXERCISES.items() if ex_id not in rungs))
        atoms = list(getattr(mod, "ATOMS", ()))
        if len(atoms) != len(headings):
            raise SystemExit(f"{path.name}: ATOMS has {len(atoms)} tags for {len(headings)} sections.")
        drafted = Counter()
        for cards in sorted(path.parent.glob(f"cards{nn}*.json")):
            for d in json.loads(cards.read_text()):
                drafted.update(t[len(PREFIX):] for t in d.get("tags", []) if t.startswith(PREFIX))
        nb_path = path.parent / f"{nn}-{name}.ipynb"
        tries, passed = _passing(nb_path, skip=rungs)
        n_rungs, rungs_passed = _passing(nb_path, only=rungs) if rungs else (0, 0)
        out.append(Notebook(f"{path.parent.name}/{nn}-{name}", list(zip(headings, atoms)), tries, passed, drafted,
                            n_rungs, rungs_passed))
    return out


def anki_atoms() -> Counter | None:
    """Cards in Anki per atom tag, or None when Anki isn't reachable."""
    import exec_cards
    from cell_cards import CELL_MODEL
    try:
        ids = exec_cards.anki("findNotes", query=f"note:{CELL_MODEL} tag:{PREFIX}*")
        notes = exec_cards.anki("notesInfo", notes=ids) if ids else []
    except OSError:
        return None
    return Counter(t[len(PREFIX):] for n in notes for t in n["tags"] if t.startswith(PREFIX))


ROW = re.compile(r"^\|.*`(\w+/\d\d-[\w-]+)`.*\|\s*(planned|drafted|done|drilled)\s*\|\s*$")


def report(nbs: list[Notebook], in_anki: Counter | None, atoms_md: str = "") -> tuple[list[str], list[str]]:
    lines, gaps = [], []
    status = {}
    for nb in nbs:
        st = status[nb.key] = nb.status(in_anki)
        carded = "?" if in_anki is None else sum(1 for _, a in nb.sections if in_anki[a])
        rungs = f", {nb.rungs_passed}/{nb.rungs} rungs" if nb.rungs else ""
        lines.append(f"{nb.key:<28} {st:<8} {nb.passed}/{nb.tries} cells pass, {carded}/{len(nb.sections)} sections carded{rungs}")
        for heading, atom in nb.sections:
            have = None if in_anki is None else in_anki[atom]
            if have is not None and have < nb.drafted[atom]:
                gaps.append(f"{nb.key}: {nb.drafted[atom] - have} drafted card(s) for `{atom}` not in Anki "
                            f"(uv run tools/add_cell_cards.py {nb.key.split('/')[0]}/cards{nb.key.split('/')[1][:2]}.json)")
            elif nb.tries and nb.passed == nb.tries and not (nb.drafted[atom] if have is None else have):
                gaps.append(f"{nb.key}: finished, but no card for \"{heading}\" (`{PREFIX}{atom}`)")
    if in_anki is not None:
        for line in atoms_md.splitlines():
            m = ROW.match(line)
            if m and m.group(1) in status and m.group(2) != status[m.group(1)]:
                what = line.split("|")[1].strip()
                gaps.append(f"atoms.md says {m.group(2)}, it's {status[m.group(1)]}: {what[:60]}")
    return lines, gaps


def main() -> int:
    in_anki = anki_atoms()
    atoms_md = (ROOT / "docs" / "dsa-atoms.md").read_text()
    lines, gaps = report(notebooks(), in_anki, atoms_md)
    print("\n".join(lines))
    if in_anki is None:
        print("\nAnki isn't reachable: checked drafts only, and skipped atoms.md.")
    if gaps:
        print("\n" + "\n".join(f"⚠️  {g}" for g in gaps))
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
