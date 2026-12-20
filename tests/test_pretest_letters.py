"""A notebook's pretest answers are spread over the letters, so the pattern gives nothing away
(docs/predictions.md, "Writing the options"; Dec 20, 2026)."""

import math
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CALL = re.compile(r'prediction\(NB, "pre-\d+", "[^"]+", answer="([a-e])"')

# Rays 01 was open in JupyterLab when this test was written; its options get reordered once it's closed.
PENDING = {"rays/checks01.py"}

FILES = sorted(p for p in ROOT.glob("*/checks*.py") if CALL.search(p.read_text()))


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_letter_is_right_more_than_half_the_time(path):
    rel = str(path.relative_to(ROOT))
    if rel in PENDING:
        pytest.xfail("options not reordered yet")
    letters = CALL.findall(path.read_text())
    most = max(letters.count(l) for l in set(letters))
    assert most <= math.ceil(len(letters) / 2), f"{rel}: answers {''.join(letters)}"
