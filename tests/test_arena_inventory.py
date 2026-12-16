"""The ARENA inventory parser reads ARENA's exercise blocks (tools/arena_inventory.py)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import arena_inventory as inv  # noqa: E402

PAGE = """# [0.1] - Ray Tracing

# Introduction

### Exercise - not an exercise without the block

# 1️⃣ Rays & Segments

```python
# a comment in code, not a heading
```

### Exercise - implement `make_rays_1d`

> ```yaml
> Difficulty: 🔴🔴⚪⚪⚪
> Importance: 🔵🔵🔵⚪⚪
>
> You should spend up to 10-15 minutes on this exercise.
> ```

### Exercise (optional) - implement `make_rays_1d`

> ```yaml
> Difficulty: 🔴🔴🔴🔴⚪
> Importance: 🔵⚪⚪⚪⚪
> This exercise is expected to take a long time; at least an hour.
> ```

# 5️⃣ Bonus

### Exercise - add lighting

> ```yaml
> Difficulty: 🔴🔴🔴🔴🔴
> Importance: 🔵🔵⚪⚪⚪
> You can complete this exercise for fun if you have time.
> ```
"""


def test_parse_page():
    found = inv.parse_page(PAGE, "0.1", "Ray Tracing", "pages/01.md")
    assert [e.id for e in found] == ["0.1/implement-make-rays-1d", "0.1/implement-make-rays-1d-2", "0.1/add-lighting"]
    first, second, third = found
    assert (first.part, first.names, first.difficulty, first.importance, first.minutes, first.optional) == (
        "1 Rays & Segments", ["make_rays_1d"], 2, 3, [10, 15], False)
    assert first.source == "pages/01.md:13"
    assert (second.minutes, second.optional) == ([60, 60], True)
    assert (third.part, third.minutes, third.optional) == ("5 Bonus", [], True)


def test_minutes():
    assert inv.minutes("> You should spend up to 20–25 minutes on this exercise.") == [20, 25]
    assert inv.minutes("> You should spend up to ~10 minutes on this exercise.") == [10, 10]
    assert inv.minutes("> You should spend up to 10-30 minutes on it - depending on familiarity.") == [10, 30]


def test_coverage_names_only_known_exercises_and_notebooks():
    """Every id in coverage.json is in the inventory, and every notebook it names is in a subject that exists."""
    ids = {e["id"] for e in inv.load()["exercises"]}
    cover = json.loads(inv.COVERAGE.read_text())
    assert set(cover) <= ids
    for prep in cover.values():
        for key in prep:
            subject = key.split("/")[0]
            assert (ROOT / subject / "index.yaml").exists() or subject in inv.PLANNED_SUBJECTS, key
