"""The Rust card kind: the Tests field's text form, and every drafted card's reference passing its
own checks. The rustc parts are skipped when rustc isn't installed."""
import json
from pathlib import Path

import pytest

import rust_cards
import rust_checks
import rust_run

ROOT = Path(__file__).resolve().parent.parent
needs_rustc = pytest.mark.skipif(rust_run.rustc() is None, reason="rustc not installed")


def test_parse_reads_each_part():
    spec = rust_checks.parse("// keep: { y }\n// forbid: clone, leak\n// pass\nlet a = 1;\n// fail: why not\nlet b = 2;\n")
    assert spec.keep == ["{ y }"] and spec.forbid == ["clone", "leak"]
    assert [type(c).__name__ for c in spec.cases] == ["Pass", "Fail"]
    assert spec.cases[0].code == "let a = 1;" and spec.cases[1].why == "why not"
    whole = rust_checks.parse("// stdout\nlantern\n")
    assert whole.whole and whole.stdout == "lantern\n"


def test_parse_refuses_nothing_to_check_and_a_program_with_callers():
    with pytest.raises(ValueError):
        rust_checks.parse("// forbid: clone\n")
    with pytest.raises(ValueError):
        rust_checks.parse("// stdout\nx\n// pass\nlet a = 1;\n")


def test_forbidden_words_ignore_comments():
    spec = rust_checks.parse("// forbid: clone\n// stdout\nhi\n")
    assert rust_checks.check(spec, "fn main() { let s = String::from(\"hi\").clone(); }").hint == "Do it without `clone`."


@needs_rustc
def test_a_typo_is_a_slip_and_a_borrow_error_is_not():
    spec = rust_checks.parse("// stdout\nhi\n")
    assert rust_checks.check(spec, 'fn main() { printn!("hi"); }').slip
    borrow = 'fn main() {\n    let r;\n    {\n        let s = String::from("hi");\n        r = &s;\n    }\n    println!("{r}");\n}'
    r = rust_checks.check(spec, borrow)
    assert r.hint and "E0597" in r.hint and not r.slip


@needs_rustc
def test_every_drafted_rust_card_passes_its_own_checks():
    for path in sorted(ROOT.glob("rust/cards*.json")):
        for d in json.loads(path.read_text()):
            assert not rust_cards.reference_problem(d), (path.name, d["front"][:60])
            for v in d.get("variants") or []:
                assert not rust_cards.reference_problem(v), (path.name, v["front"][:60])


def test_the_kind_is_registered():
    import drill_core
    assert drill_core.kind("rust").key == "rust" and drill_core.SHOWN_AS["rust"] == "Rust"


def test_a_rustc_timeout_leaves_the_card_undecided(monkeypatch):
    """Not his miss (engine review, Dec 18): rustc ran out of time."""
    import rust_run
    slow = rust_run.Built(False, False, note="rustc took longer than 30 s.")
    monkeypatch.setattr(rust_run, "compile_only", lambda src: slow)
    monkeypatch.setattr(rust_run, "compile_and_run", lambda src: slow)
    card = rust_cards.RustCard(1, "f", "", "fn f() {}", "// pass\nf();\n// fail: no\nf(1);", "", [])
    v = rust_cards.check(card, "fn f() {}")
    assert v.state == "undecided" and "rustc took longer" in v.message


def test_a_rustc_timeout_on_a_fail_case_is_not_a_pass(monkeypatch):
    import rust_run
    ok = rust_run.Built(True, True)
    slow = rust_run.Built(False, False, note="rustc took longer than 30 s.")
    calls = iter([ok, slow])
    monkeypatch.setattr(rust_run, "compile_only", lambda src: next(calls))
    card = rust_cards.RustCard(1, "f", "", "fn f() {}", "// fail: no\nf(1);", "", [])
    assert rust_cards.check(card, "fn f() {}").state == "undecided"
