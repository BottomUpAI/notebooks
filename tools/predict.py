"""Predictions and pretests: commit to a letter, and see at once whether it held (docs/predictions.md).

A checks module declares each one beside the notebook's exercises:

    from predict import prediction

    pre1 = prediction("tensors/10", "pre-1", "missing-letter", answer="b",
                      why="j is not after the arrow, so it is summed: out[i] = m[i, 0] + ... + m[i, 3].")
    p3 = prediction("tensors/10", 3, "pattern-shape", answer="c", why="...")

and the notebook commits in one line, with how sure it is:

    check.pre1("b", sure=False)

The answer and its why print at once, right or wrong. Each commitment is logged, privately
(paths.predictions_log()), so the misses can shape later questions: which items drew a wrong
letter, never a score. Standard library only, like lesson.py.
"""

from __future__ import annotations

import json
from datetime import datetime


def _log(entry: dict) -> None:
    try:
        import paths

        path = paths.predictions_log()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:  # logging must never break a notebook
        pass


def prediction(notebook: str, number, name: str, answer: str, why: str, choices: str = "abcd"):
    """A check for one multiple-choice prediction. `number` is an int for a prediction inside a
    section, or "pre-N" for the pretest at the top of the notebook."""
    answer = answer.lower()
    if answer not in choices:
        raise ValueError(f"{notebook} {number}: the answer {answer!r} is not one of {choices!r}")
    label = f"Pretest {str(number)[4:]}" if str(number).startswith("pre-") else f"Prediction {number}"

    def check(letter: str = "", sure: bool | None = None) -> None:
        picked = str(letter).strip().lower().strip("()")
        if picked not in choices or not picked:
            print(f"{label}: put one letter, {', '.join(choices)}, and sure=True or sure=False.")
            return
        if sure is None:
            print(f"{label}: add sure=True or sure=False, then run it again.")
            return
        right = picked == answer
        _log({"at": datetime.now().isoformat(timespec="seconds"), "notebook": notebook, "number": number,
              "name": name, "picked": picked, "answer": answer, "sure": bool(sure), "right": right})
        if right:
            print(f"{label}: ({answer}), yes. {why}")
        else:
            print(f"{label}: ({answer}), not ({picked}). {why}")
            if sure:
                print("You were sure, so this one is worth a sentence: what made it look like it would be the other way?")

    check.prediction = (notebook, number, name)
    return check
