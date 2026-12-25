"""tools/exercise_cards.py over notebooks that have rungs (Exercise(rung=...)): they owe no atom tag and get no card yet."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = "tools/exercise_cards.py"


def test_the_check_runs_over_notebooks_with_rungs():
    r = subprocess.run([sys.executable, SCRIPT, "--check", "04", "06", "07"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "rung-" not in r.stdout


def test_a_plain_run_leaves_the_rungs_out_and_the_exercise_cards_as_they_are(tmp_path):
    """It rewrites every cardsNN-exercises.json, so it runs on a copy; the files come out as committed."""
    for folder in ("arrays", "docs", "tools"):
        shutil.copytree(ROOT / folder, tmp_path / folder, ignore=shutil.ignore_patterns("__pycache__", "*.ipynb_checkpoints"))
    r = subprocess.run([sys.executable, SCRIPT], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for path in sorted((ROOT / "arrays").glob("cards*-exercises.json")):
        made = (tmp_path / "arrays" / path.name).read_text()
        assert made == path.read_text(), path.name
        assert '"ex": "rung-' not in made
