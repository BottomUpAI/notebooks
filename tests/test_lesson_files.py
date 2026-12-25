"""Every checks file in every notebook family declares its exercises by name (see tools/lesson.py)."""
import contextlib
import importlib
import inspect
import io
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import lesson  # noqa: E402

import tracker  # noqa: E402

ML = [ROOT / subject for subject in tracker.SUBJECTS["ML"]]   # the ML subject folders
NES = ROOT / "nes"


def table(text):
    return [(int(n), name) for n, name in re.findall(r"(\d+) ([a-z0-9-]+)", text)]


# A name never changes once chosen: these tables are the record. Add to them; don't edit them.
NAMES = {
    ROOT / "cnns" / "checks01.py": table("1 relu, 2 affine-one-output, 3 linear-forward, 4 shift-module, 5 uniform-init, 6 linear-module, 7 count-parameters, 8 flatten, 9 mlp, 10 softmax, 11 cross-entropy, 12 accuracy, 13 bias-gradient, 14 sgd-step, 15 zero-grads, 16 train-step, 17 batches, 18 evaluate, 19 fit, 24 pick-label-probs, 25 mean-minus-log, 26 label-probs-from-logits"),
    ROOT / "cnns" / "checks02.py": table("1 window, 2 window-dot, 3 slide, 4 edge-kernel, 5 slide-fast, 6 pad, 7 out-size, 8 conv-one, 9 conv-many, 10 conv-batch, 11 conv2d, 12 conv2d-module, 13 maxpool2d, 14 convnet"),
    ROOT / "cnns" / "checks03.py": table("1 channel-mean, 2 channel-var, 3 normalize, 4 normalize-eps, 5 scale-shift, 6 count-buffer, 7 running-update, 8 pick-stats, 9 batchnorm2d, 10 residual, 11 residual-block, 12 residual-block-shortcut, 13 global-avg-pool, 14 small-resnet"),
    ROOT / "optimization" / "checks01.py": table("1 plain-step, 2 descend, 3 decayed-grad, 4 momentum-update, 5 sgd-update, 6 sgd-step-in-place, 7 sgd-init, 8 sgd-step"),
    ROOT / "optimization" / "checks02.py": table("1 second-moment, 2 scaled, 3 rmsprop-update, 4 rmsprop, 5 first-moment, 6 corrected, 7 adam-update, 8 adam-init, 9 adam-step, 10 adamw, 11 opt-fn"),
    ROOT / "optimization" / "checks03.py": table("1 with-defaults, 2 group-sgd, 3 decay-groups, 4 update-args, 5 run, 6 log-uniform, 7 sample-config"),
    ROOT / "linear-algebra" / "checks01.py": table("1 cost, 2 one-entry, 3 product, 4 apply, 5 dot, 6 nothing-shared, 7 outer, 8 flip, 9 trace, 10 cross"),
    ROOT / "tensors" / "checks01.py": table("1 shape-from-brackets, 2 one-cell, 3 read-sentence, 4 loop-one-letter, 5 loop-two-letters, 6 column, 7 transpose-loop, 8 offset, 9 at, 10 reshape-rows, 11 strided, 12 transposed, 13 shared-cell, 14 column-order"),
    ROOT / "rays" / "checks01.py": table("1 point-on-line, 2 along, 3 on-segment, 4 blend, 5 reach-screen, 6 one-ray, 7 one-slot, 8 slot-across, 9 set-x, 10 linspace-ends, 11 fill-y, 12 linspace-out, 13 drop-z, 14 drop-z-any, 15 make-fan, 16 make-fan-from, 17 shape-hint"),
    ROOT / "rays" / "checks02.py": table("1 gap, 2 unknowns-left, 3 columns-times, 4 stack-columns, 5 solve, 6 make-system, 7 is-hit, 8 det-by-hand, 9 is-parallel, 10 meets"),
    ROOT / "shaders" / "checks01.py": table("1 one-blue-pixel, 2 green-down, 3 u-of-column, 4 v-of-row, 5 u-v-at-pixel, 6 blue-is-v, 7 red-at-pixel, 8 red-green-at-pixel, 9 white-band-count, 10 distances, 11 disc-size, 12 circle-count, 13 mix-quarter, 14 moved-circle-count, 15 three-circles-count, 16 small-grid-circle-count, 18 ring-count, 19 row-of-circles-count"),
    ROOT / "shaders" / "checks02.py": table("1 teal, 2 repaired, 3 green-down, 4 blue-is-v, 5 white-band, 6 distance-gray, 7 circle, 8 navy-circle, 9 moved-circle, 10 three-circles, 11 two-circles-vectors, 12 small-grid-circle-count, 13 pulsing-circle, 14 ring, 15 row-of-circles"),
    ROOT / "shaders" / "checks03.py": table("1 falling-gray, 2 red-green-up, 3 under-falling-line, 4 falling-line, 5 plot-square, 6 narrow-smoothstep, 7 bump, 8 power-half, 9 cosine-wave, 10 two-low-waves, 11 wave-moving-left, 12 vee, 13 falling-teeth, 14 five-stairs, 15 clipped-line, 16 two-half-teeth, 17 floor-mod, 18 translated, 19 two-graphs, 20 shaped-blend, 21 ripples"),
    NES / "checks01.py": table("1 read-byte, 3 left-wall, 4 walk-speed-row, 5 turnaround-row, 6 run-speed-row, 7 first-scroll, 9 air-frames, 10 jump-heights, 11 landing-position, 12 backward-scroll-total"),
    NES / "checks02.py": table("1 neuron, 2 best-cut, 3 cut-per-session, 4 false-air-count, 5 neuron2, 6 line-by-hand"),
    NES / "checks03.py": table("1 spots-and-ceiling, 2 neuron-any-inputs, 3 totals, 4 chosen-line, 5 line-as-rule, 6 line-and-hidden-cost"),
    ROOT / "lean" / "checks01.py": table("1 rfl, 2 rw, 3 two-hypotheses, 4 two-is-succ-succ-zero, 5 three-is-three-succs, 6 rewrite-backward, 7 add-zero, 8 repeat-add-zero, 9 add-zero-precise, 10 succ-eq-add-one, 11 use-succ-eq-add-one, 12 two-add-two"),
    ROOT / "lean" / "checks02.py": table("1 zero-add-base, 2 zero-add-step, 3 zero-add, 4 succ-add, 5 add-comm, 6 add-assoc, 7 add-right-comm"),
    ROOT / "lean" / "checks05.py": table("1 exact, 2 rewrite-hypothesis, 3 apply-at, 4 succ-inj, 5 apply-backward, 6 intro, 7 intro-then-cancel, 8 not-equal, 9 zero-ne-one, 10 one-ne-zero, 11 two-add-two-ne-five"),
    ROOT / "lean" / "checks06.py": table("1 add-left-comm, 2 reorder-by-hand, 3 simp-only, 4 simp-add, 5 succ-inj-from-pred, 6 succ-ne-zero, 7 succ-ne-succ, 8 decide-equal, 9 decide-not-equal"),
    ROOT / "lean" / "checks07.py": table("1 add-right-cancel, 2 add-left-cancel, 3 add-left-eq-self, 4 add-right-eq-self, 5 false-hypothesis, 6 add-right-eq-zero, 7 add-left-eq-zero"),
    ROOT / "lean" / "checks08.py": table("1 le-add-three, 2 le-refl, 3 zero-le, 4 le-succ-self, 5 le-succ-of-le, 6 le-trans, 7 le-zero, 8 le-antisymm, 9 or-right, 10 or-symm, 11 le-total, 12 le-of-succ-le-succ, 13 le-one, 14 le-two"),
    ROOT / "lean" / "checks09.py": table("1 mul-le-mul-right, 2 mul-left-ne-zero, 3 tauto-contradiction, 4 eq-succ-of-ne-zero, 5 one-le-of-ne-zero, 6 le-mul-right, 7 ne-zero-of-eq-one, 8 mul-right-eq-one, 9 mul-ne-zero, 10 mul-eq-zero, 11 mul-left-cancel-base, 12 mul-left-cancel, 13 mul-right-eq-self"),
    ROOT / "lean" / "checks04.py": table("1 zero-pow-zero, 2 zero-pow-succ, 3 pow-one, 4 one-pow, 5 pow-two, 6 pow-add, 7 mul-pow, 8 pow-pow, 9 add-sq"),
    ROOT / "lean" / "checks03.py": table("1 mul-one, 2 zero-mul, 3 succ-mul, 4 mul-comm, 5 one-mul, 6 two-mul, 7 mul-add, 8 add-mul, 9 mul-assoc"),
    ROOT / "atproto" / "checks01.ts": table("1 normalize, 2 txt-name, 3 did-from-txt, 4 resolve-dns, 5 well-known-url, 6 resolve-http, 7 resolve, 8 sdk-resolver"),
    ROOT / "atproto" / "checks02.ts": table("1 plc-url, 2 fetch-doc, 3 handle-from-doc, 4 handle-matches, 5 signing-key, 6 key-alg, 7 pds-endpoint, 8 identity, 9 sdk-did-resolver"),
    ROOT / "math" / "checks01.py": table("1 typing-implicit-product, 2 typing-fraction, 3 typing-function-power, 4 typing-inverse-trig, 5 typing-e-power, 6 typing-logs, 7 typing-root-abs-pi, 8 exact-value, 9 lowest-terms, 10 rationalized-denominator, 11 evaluated-function, 12 product-rule, 13 quotient-rule, 14 power-of-a-power, 15 power-of-a-product, 16 zero-exponent, 17 negative-exponent, 18 fractional-exponent, 19 ln-of-exp, 20 exp-of-ln, 21 log-product-rule, 22 log-quotient-rule, 23 log-power-rule, 24 change-of-base, 25 log-of-one, 26 log-of-the-base, 27 vary-base-ten-product, 28 vary-two-ln, 29 vary-base-two-inverse"),
    ROOT / "ideonomy-and-diversity" / "checks01.py": table("1 two-item-shares, 2 two-item-score, 3 equal-similarity-score, 4 vendi"),
    ROOT / "rust" / "checks01.py": table("1 use-inside-the-scope, 2 return-the-owned-value, 3 last-word, 4 after-prefix, 5 shorter, 6 move-the-use, 7 tie-to-the-right-input"),
}
ML_FILES = sorted(p for folder in ML for p in folder.glob("checks[0-9][0-9].py"))


def test_the_tables_cover_every_checks_file_here():
    assert ML_FILES == sorted(p for p in NAMES if p.parent in ML)
    assert sum(len(v) for p, v in NAMES.items() if p.parent in ML) == 127


@pytest.mark.parametrize("path", NAMES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_check_is_declared(path):
    if not path.exists():
        pytest.skip(f"{path} isn't on this machine")
    assert lesson.exercises(path) == NAMES[path]


def test_no_checks_file_defines_its_own_reporter():
    for path in ML_FILES:
        assert "def _check" not in path.read_text(), path


@pytest.mark.parametrize("path", ML_FILES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_ml_checks_import_from_their_own_folder(path):
    """As a notebook does: from the section folder, with tools/ not on the path."""
    pytest.importorskip("torch")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    code = (f"import sys; assert not any(p.rstrip('/').endswith('tools') for p in sys.path), sys.path; "
            f"import {path.stem} as check; assert check.ex1.exercise[0] == 1")
    done = subprocess.run([sys.executable, "-c", code], cwd=path.parent, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-600:]


@pytest.mark.parametrize("path", ML_FILES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_ml_blank_and_raising_lines(path, monkeypatch):
    pytest.importorskip("torch")
    for name in [m for m in sys.modules if re.fullmatch(r"checks\d\d|figs\d\d|digits|loop", m)]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.chdir(path.parent)
    monkeypatch.syspath_prepend(str(path.parent))
    check = importlib.import_module(path.stem)

    def boom(*a, **k):
        raise RuntimeError("boom")
    for n, _ in NAMES[path]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert getattr(check, f"ex{n}")() is None
            assert getattr(check, f"ex{n}")(...) is None
        blank = f"Exercise {n}: put your answer in place of the ...\n"
        assert out.getvalue() == blank * 2
        k = len(inspect.signature(inspect.unwrap(getattr(check, f"ex{n}"))).parameters)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert getattr(check, f"ex{n}")(*[boom] * k) is None
        assert out.getvalue().startswith(f"Exercise {n}: not yet. ") and out.getvalue().count("\n") == 1
    for name in [m for m in sys.modules if re.fullmatch(r"checks\d\d|figs\d\d|digits|loop", m)]:
        monkeypatch.delitem(sys.modules, name)


@pytest.mark.parametrize("section", ["cnns", "optimization"])
def test_sections_keep_their_wording_for_a_parameter_changed_in_place(section, monkeypatch, capsys):
    pytest.importorskip("torch")
    for name in [m for m in sys.modules if re.fullmatch(r"checks\d\d|figs\d\d|digits|loop", m)]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.chdir(ROOT / section)
    monkeypatch.syspath_prepend(str(ROOT / section))
    check = importlib.import_module("checks01")

    def leaf(*a, **k):
        raise RuntimeError("a leaf Variable that requires grad is being used in an in-place operation.")
    check.ex1(leaf)
    assert capsys.readouterr().out == ("Exercise 1: not yet. It changed a parameter in place while torch was recording. "
                                       "Do the update under torch.no_grad().\n")
    for name in [m for m in sys.modules if re.fullmatch(r"checks\d\d|figs\d\d|digits|loop", m)]:
        monkeypatch.delitem(sys.modules, name)


def test_a_typescript_checks_file_is_read_like_a_python_one(tmp_path):
    ts = tmp_path / "checks01.ts"
    ts.write_text('export const EXERCISES = {\n  1: "one",\n  2: "two-words",\n};\n'
                  "export function ex1(f) {}\nexport async function ex2(f) {}\nfunction helper() {}\n")
    assert lesson.exercises(ts) == [(1, "one"), (2, "two-words")]
    nb = tmp_path / "01-x.ipynb"
    assert lesson.checks_file(nb) == ts
    (tmp_path / "checks01.py").write_text("EXERCISES = {}\n")
    assert lesson.checks_file(nb) == tmp_path / "checks01.py"      # Python wins when both exist
    ts.write_text('export const EXERCISES = { 1: "one", 2: "one" };\nexport function ex1() {}\nexport function ex2() {}\n')
    with pytest.raises(ValueError, match="used twice"):
        lesson.exercises(ts)
    ts.write_text('export const EXERCISES = { 1: "one" };\nexport function ex1() {}\nexport function ex2() {}\n')
    with pytest.raises(ValueError, match="ex2 has no name"):
        lesson.exercises(ts)
    ts.write_text('export const EXERCISES = { 1: NAME };\nexport function ex1() {}\n')
    with pytest.raises(ValueError, match="plain"):
        lesson.exercises(ts)


def test_the_typescript_checks_print_the_house_lines(tmp_path):
    """Offline exercises only: a blank answer, a right one and a wrong one, each one line."""
    import shutil
    if not shutil.which("deno"):
        pytest.skip("deno isn't installed")
    script = tmp_path / "run.ts"
    script.write_text(
        f'import * as check from "{(ROOT / "atproto" / "checks01.ts").as_uri()}";\n'
        "await check.ex1((s: string) => check.todo());\n"
        'await check.ex2((h: string) => `_atproto.${h}`);\n'
        'await check.ex5((h: string) => `http://${h}/.well-known/atproto-did`);\n'
        "await check.ex3(() => { throw new TypeError(\"bad\"); });\n")
    out = subprocess.run(["deno", "run", "--quiet", "--no-lock", str(script)], capture_output=True, text=True,
                         timeout=120, env={**os.environ, "NO_COLOR": "1"}).stdout.splitlines()
    assert out[0] == "Exercise 1: put your answer in place of the todo()."
    assert out[1] == "Exercise 2: correct."
    assert out[2].startswith("Exercise 5: not yet. wellKnownUrl(\"newcombot.pds.goldentooth.net\") gave ")
    assert out[3] == "Exercise 3: not yet. It threw TypeError: bad"


def test_the_network_checks_answer_from_the_recording(tmp_path):
    """Checks 4, 6 and 7 pass with no network permission at all: DNS and fetch answer from recorded/handles01.json."""
    import shutil
    if not shutil.which("deno"):
        pytest.skip("deno isn't installed")
    script = tmp_path / "run.ts"
    script.write_text(
        f'import * as check from "{(ROOT / "atproto" / "checks01.ts").as_uri()}";\n'
        "async function dns(h: string) {\n"
        "  try {\n"
        "    const dids = (await Deno.resolveDns(`_atproto.${h}`, \"TXT\")).map((c) => c.join(\"\"))\n"
        "      .filter((r) => r.startsWith(\"did=\")).map((r) => r.slice(4));\n"
        "    return dids.length === 1 ? dids[0] : undefined;\n"
        "  } catch (e) { if (e instanceof Deno.errors.NotFound) return undefined; throw e; }\n"
        "}\n"
        "async function http(h: string) {\n"
        "  try {\n"
        "    const res = await fetch(`https://${h}/.well-known/atproto-did`);\n"
        "    const t = (await res.text()).trim();\n"
        "    return res.ok && t.startsWith(\"did:\") ? t : undefined;\n"
        "  } catch { return undefined; }\n"
        "}\n"
        "await check.ex4(dns);\n"
        "await check.ex6(http);\n"
        "await check.ex7(async (s: string) => { const h = s.trim().replace(/^@/, \"\").toLowerCase(); return (await dns(h)) ?? (await http(h)); });\n"
        "await check.ex6(async (h: string) => (await (await fetch(`https://${h}/.well-known/atproto-did`)).text()).trim());\n"
        "console.log(typeof Deno.resolveDns, Deno.resolveDns.name, fetch.name);\n")
    out = subprocess.run(["deno", "run", "--quiet", "--no-lock", str(script)], capture_output=True, text=True,
                         timeout=120, env={**os.environ, "NO_COLOR": "1"}).stdout.splitlines()
    assert out[:3] == ["Exercise 4: correct.", "Exercise 6: correct.", "Exercise 7: correct."]
    assert out[3].startswith('Exercise 6: not yet. resolveHttp("atproto.com") gave "<!DOCTYPE html>')
    assert "characters)" in out[3]                       # a 404 page is shown cut short
    assert out[4] == "function resolveDns fetch"         # the real ones are back after each check


TABLE_FILES = sorted([*(ROOT / "shaders").glob("checks??.py"), *NES.glob("checks??.py")])


@pytest.mark.parametrize("path", TABLE_FILES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_table_families_log_every_line_they_print(path):
    """A shader or NES check that prints its own verdict logs the run beside it (lesson.table_run)."""
    text = path.read_text()
    say = text[text.index("def _say("):].split("\ndef ", 1)[0]
    assert "lesson.table_run(__file__, EXERCISES, n, ok)" in say, path
    assert text.count('print(f"Exercise {n}: correct') == 1, path   # every verdict goes through _say


def test_table_checks_import_from_their_own_folder(tmp_path):
    """As a notebook does: from the subject folder, with tools/ not on the path."""
    folder = ROOT / "shaders"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"BOOT_CAMP_HOME": str(tmp_path)}
    code = "import checks01 as check; import lesson; check.ex3(..., ...)"
    done = subprocess.run([sys.executable, "-c", code], cwd=folder, env=env, capture_output=True, text=True)
    assert done.returncode == 0 and "put your answer" in done.stdout, done.stderr[-600:]
