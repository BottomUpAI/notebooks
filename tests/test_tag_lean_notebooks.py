"""Tagging the Lean notes in Anki with their notebooks: a dry run unless told to write."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import tag_lean_notebooks as tl  # noqa: E402

NOTES = [
    {"noteId": 1, "tags": ["exec::lean", "src::nng::tutorial"]},
    {"noteId": 2, "tags": ["src::nng::addition", "topic::lean"]},
    {"noteId": 3, "tags": ["src::nng::addition", "nb::lean/02"]},
    {"noteId": 4, "tags": ["src::nng::power"]},
]


def fake(calls):
    def anki(action, **params):
        calls.append((action, params))
        if action == "findNotes":
            return [2] if "is:new" in params["query"] else [n["noteId"] for n in NOTES]
        return NOTES if action == "notesInfo" else None
    return anki


def test_the_drafts_map_each_world_to_one_notebook():
    mapping = tl.world_notebooks(ROOT / "lean")
    assert mapping["src::nng::tutorial"] == "nb::lean/01" and mapping["src::nng::addition"] == "nb::lean/02"


def test_every_draft_card_names_its_notebook_and_the_files_match():
    for path in sorted((ROOT / "lean").glob("cards*.json")):
        for card in json.loads(path.read_text()):
            assert f"nb::lean/{path.stem[-2:]}" in card["tags"], path.name


def test_a_world_in_two_notebooks_is_refused(tmp_path):
    (tmp_path / "cards01.json").write_text(json.dumps([{"tags": ["src::nng::tutorial", "nb::lean/01"]},
                                                       {"tags": ["src::nng::tutorial", "nb::lean/02"]}]))
    with pytest.raises(ValueError):
        tl.world_notebooks(tmp_path)


def test_plan_tags_only_notes_without_a_notebook():
    add, unknown = tl.plan(NOTES, {"src::nng::tutorial": "nb::lean/01", "src::nng::addition": "nb::lean/02"})
    assert add == {"nb::lean/01": [1], "nb::lean/02": [2]} and unknown == [4]


def test_a_dry_run_writes_nothing_and_write_adds_the_tags(capsys):
    calls = []
    assert tl.main([], anki=fake(calls)) == 0
    assert not [c for c in calls if c[0] == "addTags"]
    out = capsys.readouterr().out
    assert "nb::lean/02: 1 notes (1 never shown" in out and "Dry run: nothing changed." in out
    assert tl.main(["--write"], anki=fake(calls)) == 0
    assert [c[1] for c in calls if c[0] == "addTags"] == [{"notes": [1], "tags": "nb::lean/01"}, {"notes": [2], "tags": "nb::lean/02"}]


def test_without_anki_it_says_so():
    def down(action, **params):
        raise OSError("refused")
    assert tl.main([], anki=down) == 1
