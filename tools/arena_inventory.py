"""Every ARENA exercise in one file, and which preparation notebooks cover each.

Run:
  uv run tools/arena_inventory.py sync         clone or update ARENA_materials in ~/.cache, rewrite the inventory
  uv run tools/arena_inventory.py              one line per ARENA module: exercises, time, how many are covered
  uv run tools/arena_inventory.py 0.2          one module, every exercise with its ratings and its preparation

The inventory, arena-preparation/exercises.json, is parsed from ARENA's instruction pages
(chapter*/instructions/pages/*.md). Every exercise there opens with the same block:

    ### Exercise - implement `make_rays_1d`
    > ```yaml
    > Difficulty: 🔴🔴⚪⚪⚪
    > Importance: 🔵🔵🔵⚪⚪
    > You should spend up to 10-15 minutes on this exercise.

The ratings are ARENA's own 1-5 dots, not the scale in tools/scale.py. An exercise's id is
`<module>/<slug of its title>`, as in `0.1/implement-make-rays-1d`, so a re-sync keeps ids unless
ARENA renames the exercise; `sync` lists ids that appeared or disappeared.

Coverage, arena-preparation/coverage.json, is written by hand: exercise id -> the preparation
notebooks whose exercises add up to what it demands, as `<subject>/<NN>` (`cnns/02`). The report
reads each notebook's status from its subject's index.yaml. An exercise is `ready` when every
notebook listed for it is complete, `plan` when one is not built yet (a demand list names it but no
index.yaml does), `prep` when they are all built and some are not finished, and `-` when nothing is
listed. A third-party notebook is named in full: `arena-preparation/einops-basics`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVENTORY = ROOT / "arena-preparation" / "exercises.json"
COVERAGE = ROOT / "arena-preparation" / "coverage.json"
CACHE = Path.home() / ".cache" / "arena-materials"
UPSTREAM = "https://github.com/ARENA-education/ARENA_materials.git"
# Subjects a demand list plans that have no folder yet. coverage.json may name their notebooks; the test
# rejects any other subject without an index.yaml, to catch typos. Remove a name once its folder exists.
PLANNED_SUBJECTS = {"backprop"}
BLOB = "https://github.com/ARENA-education/ARENA_materials/blob"

PAGE = re.compile(r"^\d+_\[(?P<code>[\d.]+)\]_(?P<title>.+)\.md$")
HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
PART = re.compile(r"^(?:(\d)️?⃣|☆)\s*(.*)$")     # "1️⃣ Rays & Segments", "☆ Bonus"
DOTS = re.compile(r"^>\s*(Difficulty|Importance):\s*(\S+)")
SPEND = re.compile(r"spend|expected to take|take a long time", re.I)


@dataclass
class Exercise:
    id: str
    module: str              # "0.1"
    module_title: str        # "Ray Tracing"
    part: str                # "1 Rays & Segments", "Bonus", or "" before the first part
    heading: str             # the heading as ARENA wrote it
    title: str               # the heading after "Exercise - "
    names: list              # the code names in the title: ["make_rays_1d"]
    difficulty: int          # ARENA's dots, 1-5
    importance: int
    minutes: list            # [low, high] as ARENA estimates; [] when it doesn't say
    optional: bool           # "(optional)" or "(bonus)" in the heading, or in a bonus part
    source: str              # "chapter0_fundamentals/instructions/pages/01_[0.1]_Ray_Tracing.md:162"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def minutes(line: str) -> list:
    text = line.replace("–", "-")
    if "hour" in text and not re.search(r"\d+\s*(?:minutes|mins)", text):
        return [60, 60]
    if m := re.search(r"(\d+)\s*-\s*(\d+)", text):
        return [int(m[1]), int(m[2])]
    if m := re.search(r"~?(\d+)\s*(?:minutes|mins)", text):
        return [int(m[1]), int(m[1])]
    return []


def parse_page(text: str, module: str, module_title: str, source: str) -> list[Exercise]:
    """The exercises on one instruction page, in page order."""
    lines = text.splitlines()
    found, part, heading, heading_at, fence = [], "", "", 0, False
    seen: dict[str, int] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            fence = not fence
        elif not fence and (h := HEADING.match(line)):
            level, words = len(h[1]), h[2]
            if level == 1 and (p := PART.match(words)):
                part = f"{p[1]} {p[2]}".strip() if p[1] else "Bonus"
            heading, heading_at = words, i + 1
        elif DOTS.match(line) and lines[i - 1].lstrip("> ").startswith("```yaml"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i])
                i += 1
            ratings = {m[1]: m[2] for b in block if (m := DOTS.match(b))}
            spend = next((b for b in block if SPEND.search(b)), "")
            title = re.split(r"\s+-\s+", heading, maxsplit=1)[-1]
            base = f"{module}/{slug(title)}"
            seen[base] = seen.get(base, 0) + 1
            found.append(Exercise(
                id=base if seen[base] == 1 else f"{base}-{seen[base]}",
                module=module,
                module_title=module_title,
                part=part,
                heading=heading,
                title=title,
                names=re.findall(r"`([^`]+)`", title),
                difficulty=ratings.get("Difficulty", "").count("🔴"),
                importance=ratings.get("Importance", "").count("🔵"),
                minutes=minutes(spend),
                optional=any(w in heading.lower() for w in ("optional", "bonus")) or "bonus" in part.lower(),
                source=f"{source}:{heading_at}",
            ))
            continue
        i += 1
    return found


def inventory(repo: Path) -> list[Exercise]:
    found = []
    for page in sorted(repo.glob("chapter*/instructions/pages/*.md")):
        if m := PAGE.match(page.name):
            title = m["title"].replace("_", " ")
            found += parse_page(page.read_text(), m["code"], title, str(page.relative_to(repo)))
    return sorted(found, key=lambda e: [int(n) for n in e.module.split(".")])


def git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def sync() -> int:
    if (CACHE / ".git").exists():
        git("pull", "--ff-only", "--quiet", cwd=CACHE)
    else:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "--quiet", "--depth", "1", UPSTREAM, str(CACHE))
    commit = git("rev-parse", "HEAD", cwd=CACHE)
    found = inventory(CACHE)
    old = {e["id"] for e in load()["exercises"]} if INVENTORY.exists() else set()
    new = {e.id for e in found}
    INVENTORY.write_text(json.dumps({
        "source": UPSTREAM.removesuffix(".git"),
        "commit": commit,
        "note": "Parsed by tools/arena_inventory.py from ARENA's instruction pages (MIT license). Do not edit by hand.",
        "exercises": [asdict(e) for e in found],
    }, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(found)} exercises in {len({e.module for e in found})} modules, ARENA_materials {commit[:10]}")
    for word, ids in (("new", new - old), ("gone", old - new)):
        if old and ids:
            print(f"{word}: " + ", ".join(sorted(ids)))
    gone = set(json.loads(COVERAGE.read_text())) - new if COVERAGE.exists() else set()
    if gone:
        print("coverage.json names exercises the inventory no longer has: " + ", ".join(sorted(gone)))
    return 1 if gone else 0


def load() -> dict:
    return json.loads(INVENTORY.read_text())


def notebook_status(key: str) -> str:
    """`cnns/02` or `arena-preparation/einops-basics` -> its status in index.yaml, or `planned` when the
    subject's index does not list it yet (a notebook a demand list plans but nobody has built)."""
    subject, name = key.split("/")
    index = ROOT / subject / "index.yaml"
    text = index.read_text() if index.exists() else ""
    stem = rf"{re.escape(name)}-[^:\n]+" if name.isdigit() else re.escape(name)
    m = re.search(rf"^  {stem}:\n(?:    .*\n|  #.*\n)*?    status: (\S+)", text, re.M)
    return m[1] if m else "planned"


def state(prep: list[str]) -> str:
    if not prep:
        return "-"
    statuses = [notebook_status(k) for k in prep]
    if all(st == "complete" for st in statuses):
        return "ready"
    return "plan" if "planned" in statuses else "prep"


def span(exercises: list[dict]) -> str:
    low = sum(e["minutes"][0] for e in exercises if e["minutes"])
    high = sum(e["minutes"][1] for e in exercises if e["minutes"])
    return f"{low / 60:.1f}-{high / 60:.1f}h"


def report(module: str | None) -> int:
    data = load()
    cover = json.loads(COVERAGE.read_text()) if COVERAGE.exists() else {}
    exercises = data["exercises"]
    if module is None:
        print(f"ARENA_materials {data['commit'][:10]}; core exercises, then (optional ones)\n")
        print(f"{'module':<38} {'core':>4} {'(opt)':>5} {'time':>11} {'covered':>8} {'ready':>6}")
        for code in dict.fromkeys(e["module"] for e in exercises):
            mine = [e for e in exercises if e["module"] == code]
            core = [e for e in mine if not e["optional"]]
            states = [state(cover.get(e["id"], [])) for e in core]
            name = f"{code} {mine[0]['module_title']}"
            print(f"{name[:38]:<38} {len(core):>4} {len(mine) - len(core):>5} {span(core):>11} "
                  f"{sum(s != '-' for s in states):>8} {states.count('ready'):>6}")
        return 0
    mine = [e for e in exercises if e["module"] == module]
    if not mine:
        print(f"no module {module}")
        return 1
    print(f"{module} {mine[0]['module_title']}: {len(mine)} exercises, core {span([e for e in mine if not e['optional']])}")
    print("D/I are ARENA's difficulty and importance dots, 1-5\n")
    part = None
    for e in mine:
        if e["part"] != part:
            part = e["part"]
            print(f"\n  {part or '(before the first part)'}")
        prep = cover.get(e["id"], [])
        when = "-".join(map(str, dict.fromkeys(e["minutes"]))) or "?"
        opt = " (optional)" if e["optional"] else ""
        print(f"  {state(prep):<5} D{e['difficulty']} I{e['importance']} {when:>6}m  {e['title']}{opt}")
        print(f"        {e['id']}" + (f"  <- {', '.join(prep)}" if prep else ""))
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["sync"]:
        return sync()
    if not INVENTORY.exists():
        print("no inventory yet: run `uv run tools/arena_inventory.py sync`")
        return 1
    return report(argv[0] if argv else None)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
