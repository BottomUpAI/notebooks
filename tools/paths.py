"""Where things are: the one place the tools learn it.

    REPO      the repository these tools live in (with the notebooks and card files).
    PRIVATE   Nathan's private folder: the drill's logs, the day files, the API key.
              $BOOT_CAMP_HOME, or ~/Projects/ndouglas/boot-camp.
    LABS      the public notebooks repository. $BOTTOMUPLABS_NOTEBOOKS, or
              ~/Projects/BottomUpLabs/notebooks.

Anything that records how he did, or holds a secret, is read and written under PRIVATE
and never under REPO, so the tools can live in a public repository.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PRIVATE = Path(os.environ.get("BOOT_CAMP_HOME") or Path.home() / "Projects" / "ndouglas" / "boot-camp")
LABS = Path(os.environ.get("BOTTOMUPLABS_NOTEBOOKS") or Path.home() / "Projects" / "BottomUpLabs" / "notebooks")


def drill_log() -> Path:
    return PRIVATE / "drill" / "card-times.jsonl"


def family_log() -> Path:
    return PRIVATE / "drill" / "family-reviews.jsonl"


def skips_log() -> Path:
    """Each card the drill skipped (left due, graded nothing), one line per skip."""
    return PRIVATE / "drill" / "skips.jsonl"


def check_runs_log() -> Path:
    """Each run of a named exercise's check in a lesson notebook (tools/lesson.py), one line per run."""
    return PRIVATE / "drill" / "check-runs.jsonl"


def attempts_log() -> Path:
    """How each unseen whole problem went (alone, hint, reference), one line per first pass."""
    return PRIVATE / "drill" / "whole-problems.jsonl"


def questions_log() -> Path:
    """What he asked from inside a lesson notebook with ask(), and where he was, one line per question."""
    return PRIVATE / "drill" / "notebook-questions.jsonl"


def predictions_log() -> Path:
    """Each multiple-choice prediction and pretest answer (tools/predict.py), one line per commitment."""
    return PRIVATE / "drill" / "predictions.jsonl"


def env_file() -> Path:
    return PRIVATE / ".env"


def day_file_root() -> Path:
    """The folder that holds the day files, YYYY/MM/DD.md."""
    return PRIVATE


def notebook_roots() -> tuple[Path, ...]:
    """Where lesson notebooks may be: this repository, and the notebooks repository if it is another."""
    return tuple(dict.fromkeys((REPO, LABS)))
