"""tools/drill.ipynb is committed without outputs: they would show how each card went, in a public repository."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRILL = ROOT / "tools" / "drill.ipynb"


def test_the_drill_notebook_holds_no_outputs():
    code = [c for c in json.loads(DRILL.read_text())["cells"] if c["cell_type"] == "code"]
    assert code
    for cell in code:
        assert cell.get("outputs") == [] and cell.get("execution_count") is None, "".join(cell["source"])[:60]


def test_only_the_drill_notebook_is_filtered():
    """Lesson notebooks are published as saved, so no pattern in .gitattributes may reach them."""
    lines = [line.split() for line in (ROOT / ".gitattributes").read_text().splitlines()
             if line.strip() and not line.startswith("#")]
    assert [line[0] for line in lines if "filter=nbstripout" in line] == ["tools/drill.ipynb"]
    assert not any("*" in line[0] for line in lines)
