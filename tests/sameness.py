"""The proof of sameness for the card-code refactor (docs/card-code-design.md, "How sameness is shown").

Runs one tree of this repository over every card file it holds and over a seeded, recorded week of
drills, against a fake in-memory AnkiConnect (tests/fake_anki.py), and writes every output to a
folder, so the old tree (origin/main) and the new one (the refactor branch) can be compared byte
for byte. It is a script, not a pytest file.

    python tests/sameness.py run --tree <repo root> --out <dir> [--seed N] [--start YYYY-MM-DD]
                                 [--phases 1,2,3] [--force]
    python tests/sameness.py compare <outA> <outB>
    python tests/sameness.py selfcheck --tree <repo root> --out <dir> [same options as run]

`run` imports the code of --tree (its tools/ and root first on sys.path), so the harness of the new
tree can run an old checkout; only the fake Anki is the harness's own. Each phase runs in a child
process (tests/sameness_support/runner.py) with TZ=UTC, PYTHONHASHSEED=0, a fake clock, uuid4 from
a counter, a fixed host name, seeded random, no network, no real Anki, slack wall-clock time limits
(so machine load never decides a check), and $BOOT_CAMP_HOME pointed at
<out>/private/<phase>, so nothing private is read or written. It prints one timing line per phase and
a final digest line (the sha256 of MANIFEST.sha256).

  1  seed      the fake collection built from every card file, through each adder's own main()
               (a dry run of each first, recorded too); where this machine can't validate (Lean, a GPU
               for shaders) the adder's main runs with that validation stubbed, and a file its adder
               refuses (no nb, a setup needing a module not installed) is added by the harness's builder
               from push_card_edits.fields. 1-seed/add-paths.txt says which file went which way.
  2  cards     every card of every runnable kind, once in the notebook front end (cell_cards.start,
               %%submit cells) and once in the terminal one (exec_cards.input_round), answered with its
               own reference; transcripts, every verdict (2-cards/verdicts.jsonl) and coverage.json.
  3  week      the seven days after the seed's day: a day file with `+ N` lines, cell_cards.start_today
               and the terminal exec_cards.drill under a scripted policy (pass, wrong then pass, give up,
               skip, explain, typo), a Stop inside answerCards on days 2 and 5 and a rerun of start_today,
               the evening reports (card_load, schedule, tracker, unseen, the today page, card_drift), and
               on day 3 edits to three card files pushed with push_card_edits (dry, real, reconcile).

Phases 2 and 3 start from phase 1's snapshot, so asking for either runs phase 1 too. --start (default
2026-11-26) is the seed's day: early enough that the finished Arrays notebooks aren't stale yet
(tools/schedule.py, rule 3), so DSA cards come in during the week too. Compare runs made with the
same --seed and --start.
`compare` exits 0 only when the two folders hold the same files, byte for byte; otherwise it names
the first file that differs and prints the head of a unified diff. `selfcheck` runs twice into
<out>/a and <out>/b and compares them (the harness's own determinism).
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = HERE / "sameness_support" / "runner.py"
SKIP = {"scratch"}            # working files, never compared
MANIFEST = "MANIFEST.sha256"


def files(out: Path) -> list[str]:
    return sorted(p.relative_to(out).as_posix() for p in out.rglob("*")
                  if p.is_file() and p.relative_to(out).parts[0] not in SKIP and p.name != MANIFEST)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(out: Path) -> str:
    text = "".join(f"{sha(out / f)}  {f}\n" for f in files(out))
    (out / MANIFEST).write_text(text)
    return hashlib.sha256(text.encode()).hexdigest()


def _inside(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _child_env(tree: Path, out: Path, phase: int) -> dict:
    scratch = out / "scratch"
    home = scratch / "home"
    for d in (home, scratch / "tmp", out / "private" / str(phase)):
        d.mkdir(parents=True, exist_ok=True)
    keep = ("PATH", "LANG", "LC_ALL", "TERM")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    real_home = Path.home()
    env.update({
        "TZ": "UTC", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8",
        "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
        "HOME": str(home), "TMPDIR": str(scratch / "tmp"), "MPLBACKEND": "Agg", "MPLCONFIGDIR": str(scratch / "mpl"),
        "BOOT_CAMP_HOME": str(out / "private" / str(phase)),     # every private log and day file goes here
        "BOTTOMUPLABS_NOTEBOOKS": str(tree),                     # notebook_roots(): the tree only
        "ANKI_LOCAL_URL": "http://127.0.0.1:9",                  # a closed port, should anything get past the fake
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
    })
    rustc = real_home / ".cargo" / "bin" / "rustc"
    if rustc.exists():           # the Rust cards are checked by the real rustc where there is one
        env.update({"RUSTC": str(rustc), "RUSTUP_HOME": str(real_home / ".rustup"), "CARGO_HOME": str(real_home / ".cargo")})
    return env


def run(tree: Path, out: Path, seed: int, phases: list[int], force: bool, start: str = "2026-11-26") -> str:
    tree, out = tree.resolve(), out.resolve()
    if not (tree / "tools" / "drill_core.py").is_file():
        sys.exit(f"{tree} isn't a tree of this repository (no tools/drill_core.py)")
    if _inside(out, tree) or _inside(out, HERE.parent):
        sys.exit("--out must be outside the repository")
    if out.exists() and any(out.iterdir()):
        if not (force and (out / MANIFEST).exists() or force and (out / "scratch").exists()):
            sys.exit(f"{out} isn't empty (pass --force to replace an earlier run's folder)")
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    if any(p in phases for p in (2, 3)) and 1 not in phases:
        phases = [1, *phases]
    for phase in sorted(set(phases)):
        began = time.perf_counter()
        cmd = ["nice", sys.executable, "-P", str(RUNNER), "--tree", str(tree), "--out", str(out),
               "--phase", str(phase), "--seed", str(seed), "--start", start, "--harness", str(HERE)]
        p = subprocess.run(cmd, cwd=tree, env=_child_env(tree, out, phase), capture_output=True, text=True)
        took = time.perf_counter() - began
        if p.returncode != 0:
            sys.stderr.write(p.stderr[-6000:])
            sys.exit(f"phase {phase} failed (exit {p.returncode}) after {took:.0f} s")
        print(f"phase {phase}: {took:.1f} s ({p.stdout.strip()})")
    (out / "run.txt").write_text(f"seed {seed}\nstart {start}\nphases {','.join(map(str, sorted(set(phases))))}\n")
    digest = manifest(out)
    n = len(files(out))
    size = sum((out / f).stat().st_size for f in files(out))
    print(f"sameness {digest} ({n} files, {size / 1e6:.1f} MB, seed {seed}, start {start}, phases {','.join(map(str, sorted(set(phases))))})")
    return digest


def compare(a: Path, b: Path, head: int = 60) -> int:
    fa, fb = set(files(a)), set(files(b))
    only_a, only_b = sorted(fa - fb), sorted(fb - fa)
    differ = [f for f in sorted(fa & fb) if sha(a / f) != sha(b / f)]
    if not (only_a or only_b or differ):
        print(f"same: {len(fa)} files, byte for byte")
        return 0
    for f in only_a[:20]:
        print(f"only in {a}: {f}")
    for f in only_b[:20]:
        print(f"only in {b}: {f}")
    if differ:
        by_part = {}
        for f in differ:
            by_part[f.split("/")[0]] = by_part.get(f.split("/")[0], 0) + 1
        print(f"{len(differ)} file(s) differ (" + ", ".join(f"{k}: {n}" for k, n in sorted(by_part.items()))
              + f"); the first: {differ[0]}")
        ta = (a / differ[0]).read_bytes().decode("utf-8", "replace").splitlines(keepends=True)
        tb = (b / differ[0]).read_bytes().decode("utf-8", "replace").splitlines(keepends=True)
        diff = list(difflib.unified_diff(ta, tb, f"a/{differ[0]}", f"b/{differ[0]}", n=2))
        sys.stdout.writelines(diff[:head] if diff else ["(binary files differ)\n"])
        if len(diff) > head:
            print(f"... ({len(diff) - head} more diff lines)")
        print("Differing files:\n" + "\n".join(f"  {f}" for f in differ[:40]) + ("\n  ..." if len(differ) > 40 else ""))
    return 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("run", "selfcheck"):
        s = sub.add_parser(name)
        s.add_argument("--tree", required=True, type=Path, help="the repo root of the tree to run")
        s.add_argument("--out", required=True, type=Path, help="where to write (outside the repository)")
        s.add_argument("--seed", type=int, default=0)
        s.add_argument("--start", default="2026-11-26", help="the seed's day, YYYY-MM-DD")
        s.add_argument("--phases", default="1,2,3", type=lambda t: [int(x) for x in t.split(",") if x.strip()])
        s.add_argument("--force", action="store_true", help="replace an earlier run's folder")
    c = sub.add_parser("compare")
    c.add_argument("a", type=Path)
    c.add_argument("b", type=Path)
    a = p.parse_args(argv)
    if a.cmd == "compare":
        return compare(a.a, a.b)
    if a.cmd == "run":
        run(a.tree, a.out, a.seed, a.phases, a.force, a.start)
        return 0
    out = a.out.resolve()
    if out.exists() and any(out.iterdir()) and not a.force:
        sys.exit(f"{out} isn't empty (pass --force)")
    shutil.rmtree(out, ignore_errors=True)
    run(a.tree, out / "a", a.seed, a.phases, False, a.start)
    run(a.tree, out / "b", a.seed, a.phases, False, a.start)
    return compare(out / "a", out / "b")


if __name__ == "__main__":
    sys.exit(main())
