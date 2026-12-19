"""Notebooks are numbered 01, 02, ... in every subject (his ask, Dec 18, 2026: "please god can we
unify the indexing"). Shaders 1 is shaders/01, never shaders/00."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SUBJECTS = sorted(p.parent for p in ROOT.glob("*/index.yaml"))
NUMBERED = re.compile(r"^(\d\d)-[a-z0-9-]+$")


def numbers(folder: Path) -> list[int]:
    """The numbers of a subject's notebooks: <NN-name>.ipynb, or <NN-name>/<NN-name>.ipynb."""
    out = []
    for path in folder.iterdir():
        name = path.stem if path.suffix == ".ipynb" else path.name if (path / f"{path.name}.ipynb").exists() else ""
        if m := NUMBERED.match(name):
            out.append(int(m.group(1)))
    return sorted(out)


def listed(folder: Path) -> list[int]:
    """The numbers of the notebooks its index.yaml lists."""
    return sorted(int(m.group(1)) for m in re.finditer(r"^  (\d\d)-[a-z0-9-]+:\s*$", (folder / "index.yaml").read_text(), re.M))


def test_there_are_subjects():
    assert {"arrays", "nes", "shaders"} <= {p.name for p in SUBJECTS}


@pytest.mark.parametrize("folder", SUBJECTS, ids=lambda p: p.name)
def test_notebooks_are_numbered_from_01_without_gaps(folder):
    found = numbers(folder)
    assert found == list(range(1, len(found) + 1)), f"{folder.name}: {found}"
    assert set(listed(folder)) <= set(found), f"{folder.name}/index.yaml lists a number with no notebook"
