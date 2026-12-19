"""Every cell card in a subject folder (arrays/, cnns/, ...): its reference, and its Pythonic form,
pass the card's tests and every variant's, and its given block agrees with its tests, as the adder
and push_card_edits demand (Dec 18 review, content-pipeline finding 3: only the adder ran them, so an
edited test or solution could reach Anki with a reference that fails)."""
import json
from pathlib import Path

import pytest

import push_card_edits as pce

ROOT = Path(__file__).resolve().parent.parent
FILES = [p for p in sorted(ROOT.glob("*/cards*.json"))
         if any(pce.kind(str(p), c) == "cell" for c in json.loads(p.read_text()))]


def test_the_cell_card_files_are_found():
    names = {f"{p.parent.name}/{p.name}" for p in FILES}
    assert "arrays/cards01.json" in names and "cnns/cards01.json" in names


@pytest.mark.parametrize("path", FILES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_cell_card_reference_passes_its_own_checks(path):
    bad = [(c["front"][:60], p) for c in json.loads(path.read_text()) if pce.kind(str(path), c) == "cell"
           for p in pce.reference_problems(str(path), c)]
    assert not bad, bad
