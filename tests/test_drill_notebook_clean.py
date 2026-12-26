"""tools/drill.ipynb is committed without outputs: they would show how each card went, in a public repository."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRILL = ROOT / "tools" / "drill.ipynb"


def test_the_drill_notebook_holds_no_outputs():
    # The committed copy, not the one on disk: the working copy holds outputs while a drill is open.
    blob = subprocess.run(["git", "show", "HEAD:tools/drill.ipynb"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    code = [c for c in json.loads(blob)["cells"] if c["cell_type"] == "code"]
    assert code
    for cell in code:
        assert cell.get("outputs") == [] and cell.get("execution_count") is None, "".join(cell["source"])[:60]


def test_only_the_drill_notebook_is_filtered():
    """Lesson notebooks are published as saved, so no pattern in .gitattributes may reach them."""
    lines = [line.split() for line in (ROOT / ".gitattributes").read_text().splitlines()
             if line.strip() and not line.startswith("#")]
    assert [line[0] for line in lines if "filter=nbstripout" in line] == ["tools/drill.ipynb"]
    assert not any("*" in line[0] for line in lines)


def test_the_grading_note_matches_the_engine():
    """A pass after any miss is Again, and a typo isn't a miss (drill_core.Review.answer, Dec 25)."""
    blob = subprocess.run(["git", "show", "HEAD:tools/drill.ipynb"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for text in (blob, DRILL.read_text()):
        note = "".join(json.loads(text)["cells"][0]["source"])
        assert "Pass after a miss: **Again**" in note and "isn't counted" in note and "Hard" not in note.split("Pass after a miss")[1].split("\n")[0]
        assert "Pass after a miss: **Hard**" not in note
