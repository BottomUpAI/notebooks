"""Checks for the exercises in 01-a-reference-and-what-it-points-to.

    import checks01 as check

    %%rust 3
    fn last_word(s: &str) -> &str { ... }

A cell under `%%rust N` is the answer to exercise N; running it runs the check and prints one
line. `check.ex3(text)` does the same from plain Python. A check prints and never raises.
"""
import rustcell
from rustcell import Fail, Pass, Spec

# A name for each exercise, by number. A name never changes once chosen.
EXERCISES = {
    1: "use-inside-the-scope", 2: "return-the-owned-value", 3: "last-word", 4: "after-prefix",
    5: "shorter", 6: "move-the-use", 7: "tie-to-the-right-input",
}

OUTLIVES_ARGUMENT = ("That would mean the result doesn't borrow from the line at all: it lives on its own "
                     "(an owned `String` or a `'static` str). The result should be a view into the argument.")

SPECS = {
    1: Spec(whole=True, stdout="lantern\n", forbid=["clone", "to_string", "to_owned"]),
    2: Spec(cases=[Pass('let a = label(3);\nlet b = label(4);\nassert_eq!(a, "item 3");\nassert_eq!(b, "item 4");')],
            forbid=["'static", "leak"]),
    3: Spec(cases=[
        Pass('assert_eq!(last_word("hello big world"), "world");\nassert_eq!(last_word("solo"), "solo");\nassert_eq!(last_word("ends "), "");'),
        Fail('let w;\n{\n    let line = String::from("a b");\n    w = last_word(&line);\n}\nprintln!("{w}");', OUTLIVES_ARGUMENT),
    ]),
    4: Spec(cases=[
        Pass('assert_eq!(after("re", "rerun"), "run");\nassert_eq!(after("un", "rerun"), "rerun");'),
        Pass('let text = String::from("prefix:body");\nlet r;\n{\n    let p = String::from("prefix:");\n    r = after(&p, &text);\n}\nassert_eq!(r, "body");'),
        Fail('let p = String::from("x");\nlet r;\n{\n    let text = String::from("xy");\n    r = after(&p, &text);\n}\nprintln!("{r}");',
             "The result points into `text`, so it can't be used after `text` is gone."),
    ]),
    5: Spec(cases=[Pass('assert_eq!(shorter("ab", "abc"), "ab");\nassert_eq!(shorter("abcd", "abc"), "abc");\n'
                        'assert_eq!(shorter("xy", "ab"), "xy");')]),
    6: Spec(whole=True, stdout="The Rust Programming Language\n", forbid=["clone", "to_string", "to_owned"],
            keep=["fn longest<'a>(x: &'a str, y: &'a str) -> &'a str"]),
    7: Spec(cases=[Pass('let kept = String::from("kept");\nlet r;\n{\n    let gone = String::from("gone");\n'
                        '    r = second(&gone, &kept);\n}\nassert_eq!(r, "kept");')],
            keep=["{ y }"]),
}

_CHECKS = rustcell.checks(SPECS, EXERCISES)


def ex1(cell): _CHECKS["ex1"](cell)
def ex2(cell): _CHECKS["ex2"](cell)
def ex3(cell): _CHECKS["ex3"](cell)
def ex4(cell): _CHECKS["ex4"](cell)
def ex5(cell): _CHECKS["ex5"](cell)
def ex6(cell): _CHECKS["ex6"](cell)
def ex7(cell): _CHECKS["ex7"](cell)


rustcell.magics({f"ex{n}": globals()[f"ex{n}"] for n in EXERCISES})
