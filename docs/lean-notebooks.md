# Lean lesson notebooks: the Natural Number Game, a world to a notebook

Status: a design for Nathan to approve, with one world built so it is concrete (`lean/03-multiplication-world.ipynb`, branch `lean-game-notebooks`). Written Dec 8, 2026. Nothing here is on `main`, and no `index.yaml` was added or changed.

The idea: each world of the [Natural Number Game](https://adam.math.hhu.de/#/g/leanprover-community/nng4) becomes a lesson notebook. He types a proof in a cell, Lean checks it on this machine with the checker the Lean cards already use, and the cell shows the goal after each line. One place to work, and a place where a question can be asked.

## Decisions for Nathan

These are open. Each has what was done on the branch in the meantime, so the prototype could be built.

1. **Do the game's theorem statements count as "other people's problem statements"?** `CLAUDE.md` says copies of those are not kept here. `lean/NNG.lean` and `lean/cards01.json` already carry the game's statements, names and order, with attribution, so the prototype follows that practice: statements, names, level order and unlock order are taken; every sentence of prose is written fresh. If the rule is meant to cover the statements too, the whole approach (and the existing cards) needs rethinking. See "License and text".
2. **Should a copy of the Apache 2.0 license sit in `lean/`?** `lean/NNG.lean` follows the game's Lean closely enough that it may be a derivative work, and Apache 2.0 section 4 asks that recipients of a derivative work get a copy of the license and a note of what changed. The file's header names the source and the license, and no license file was added. Suggested: add `lean/NNG4-LICENSE`, as `arena-preparation/einops-basics/` does. I am not sure it is required; it costs nothing.
3. **A world's lemmas as axioms.** From Multiplication World on, `lean/NNG.lean` states each level's lemma as an `axiom`, and `tests/test_lean_worlds.py` proves each one from the lemmas before it. That keeps the answers out of the file beside the notebook. The earlier worlds keep their proofs in `NNG.lean`, as they were. The other way is to keep writing proofs into `NNG.lean`, where he could read them.
4. **`%%prove N` cells.** The proof is typed under a cell magic, not inside a Python string, and `tools/tracker.py` now reads `%%prove N` as well as `check.exN(`. The plain form `check.ex1("rw [...]")` works too. If he would sooner keep the tracker untouched, the notebooks can use the plain form and the magic can go.
5. **`MyNat` or `ℕ`.** The game writes `ℕ`; `NNG.lean`, the cards and this notebook write `MyNat`. Adding the notation is one line, but it changes how every goal prints, including the fronts of the 25 cards the next time they are added. Left as `MyNat`.
6. **Mathlib.** Not installed, and nothing was downloaded. Seven of the nine worlds can be done in plain Lean. Advanced Multiplication World and Algorithm World use `tauto` and `contrapose`, which plain Lean 4.36.0 does not have (tried: "unknown tactic"). Every other game on the server requires Mathlib in its lakefile. Mathlib is a large download and brings a different, slower way to run a check (how much slower was not measured). It is his call whether and when.
7. **Tutorial and Addition.** He has finished both in the browser and has cards for them. Building notebooks 01 and 02 anyway would give those 25 cards the notebook that `docs/decks.md` says every card has (its table lists Lean as "Decide"). Suggested: yes, after Power World, since they need nothing new.
8. **Where the other games go.** Suggested: a subject folder for each game, added to `tracker.SUBJECTS["Lean"]`. Not built.
9. **Stricter `rfl`.** The game's own `rfl` and `rw` files compile in plain Lean (see "Fidelity"). Copying the game's `Rfl.lean` into the repo would make `rfl` exactly the game's, at the price of keeping a file of someone else's code here under its license. Not done; on the cases tried, the two behave the same.

## 1. License and text

Licenses were read from each repository's `LICENSE` file and from what GitHub reports, on Dec 8, 2026. The list of games is what the server's own API returns (`https://adam.math.hhu.de/api/games`): thirteen games, all marked featured. Sizes are from the same response.

| Game | Repository | Worlds / levels | License file says | Lean | Needs Mathlib |
| --- | --- | --- | --- | --- | --- |
| Natural Number Game | `leanprover-community/NNG4` | 9 / 79 | "Apache License, Version 2.0, January 2004" | 4.36.0 | yes |
| Robo (title not in the API response) | `hhu-adam/Robo` | 18 / 157 | "Apache License, Version 2.0, January 2004" | 4.36.0 | yes |
| Real Analysis, The Game | `AlexKontorovich/RealAnalysisGame` | 44 / 139 | "Apache License, Version 2.0, January 2004" | 4.26.0 | yes |
| Set Theory Game | `djvelleman/STG4` | 8 / 51 | "GNU GENERAL PUBLIC LICENSE, Version 3, 29 June 2007". README: "licensed under the GNU General Public License v3.0 or later". A `NOTICE` file says the scaffolding from the GameSkeleton template stays under MIT. | 4.36.0 | yes |
| A Lean Intro to Logic | `Trequetrum/lean4game-logic` | 10 / 88 | MIT text, "Copyright 2023 Jon Eugster" | 4.7.0 | yes |
| Reintroduction to Proofs | `emilyriehl/ReintroductionToProofs` | 17 / 158 | MIT text, "Copyright 2023 Jon Eugster (for the Game Skeleton repository) and 2025 Emily Riehl (for this game's content)" | 4.36.0 | yes |
| Knights And Knaves Game | `JadAbouHawili/KnightsAndKnaves-Lean4Game` | 6 / 59 | MIT text, "Copyright 2023 Jon Eugster" | 4.29.1 | yes |
| Linear Algebra Game | `ZRTMRH/LinearAlgebraGame` | 5 / 43 | MIT text, "Copyright 2023 Jon Eugster" | 4.21.0 | yes |
| Number Theory Game | `k88-b/NumberTheoryGame` | 8 / 64 | "MIT License", "Copyright (c) 2023 Jon Eugster (GameSkeleton template)" (the lines after it were not read) | 4.36.0 | yes |
| Reintroduction to Proofs (Verbose Lean edition) | `emilyriehl/VerboseReintroductionToProofs` | 17 / 158 | "Copyright 2023 Jon Eugster (Lean game template, GameSkeleton)", "Copyright 2025–2026 Emily Riehl", then license text and a "Third-party code" section. GitHub does not recognize it as a standard license ("NOASSERTION"). The whole file was not read. | 4.36.0 | yes, and Verbose Lean |
| Introduction to Program Verification | `GitHubAvailable/ProgramVerificationGame` | 5 / 48 | MIT text, "Copyright 2023 Jon Eugster (GameSkeleton template)", "Copyright 2026 GitHubAvailable" | 4.35.0 | yes |
| Hilbert Geometry Game | `mmasdeu/geometry` | 4 / 36 | MIT text, "Copyright 2023 Jon Eugster" | 4.7.0 | yes |
| Vector Calculus in Lean | `andrewpringle/LEAN-Server-Vector-Calculus-Game` | 16 / 96 | MIT text, "Copyright 2023 Jon Eugster" | 4.36.0 | yes |

The engine itself, `leanprover-community/lean4game`, is GPL-3.0. Nothing of it is used.

"Needs Mathlib" means the lakefile requires it. Whether every level of a game truly uses it was not checked.

Things to know about this table:

- **Five of the MIT files name only Jon Eugster**, the author of the template the games start from. The game's own authors did not add their names. The license still covers the repository, but the copyright line is the template's, so credit for those games should name the authors from the game's own credits page, not from `LICENSE`.
- **Set Theory Game is GPL.** Copying its Lean source (definitions, custom tactics) into this repository would put those files under the GPL. Theorem statements alone are a different matter, and I am not sure where the line falls. Ask before building that game.
- **None of these licenses forbids copying the prose**, with attribution. The line below is stricter than the licenses, because the repository's own rule is.

### The proposed line

| Taken from the game | Written fresh |
| --- | --- |
| Each level's theorem statement, as Lean (`theorem mul_one (m : MyNat) : m * 1 = m`) | Every sentence of prose: meanings, worked instances, cautions, section headings |
| The lemma names (`mul_one`, `zero_mul`) and the world's name | The worked examples, which use statements that are not the levels' |
| The order of the levels, and which lemma and tactic is available at each | The exercise prompts ("multiplying by 1 changes nothing") |
| The definitions' shape: a number type with `zero` and `succ`, addition and multiplication as two axioms each | The reference proofs, written for the tests and checked by Lean |

Not taken: level introductions, hints, conclusions, tactic and theorem documentation, level titles where they are sentences, images. To write the prototype, the level files were read for their `Statement`, `NewTactic` and `NewTheorem` lines only, with a script that prints nothing else.

**Attribution each notebook carries**, in its first cell: the game's name and link, its creators as the game credits them, the repository and its license, and one sentence saying the statements, names and order are the game's and the text is not. The checks file and `NNG.lean` say the same in their headers. The existing cards carry a `source` line already.

**Unsure, for him to decide:** whether statements-plus-order is "a copy of other people's problem statements" under the repository's rule (decision 1); whether a license file is owed (decision 2); and the GPL game.

## 2. Fidelity to the game's Lean

### What `lean/NNG.lean` does today

It is a plain Lean file, no imports, that rebuilds what the game's player sees:

- its own `MyNat` with `zero` and `succ`, and numerals through a sealed `ofNat`, so `rfl` cannot unfold `2`;
- `add` and (new on this branch) `mul` as `opaque` functions known only through the game's two axioms each, so `rfl` cannot compute with them;
- `rw` redefined to rewrite and stop, without the `rfl` that Lean's own `rw` tries afterward;
- `induction n with d hd` as the game's one-line form, leaving goals about `0` and `succ d`;
- `nth_rewrite`, and field notation off so goals print `succ d`, not `d.succ`.

`tools/lean_check.py` does the rest before Lean runs: it cuts the file after the last lemma the level may use, and it refuses any tactic the game has not unlocked by that level, and any form the game does not use.

### Where it differs from the game

| | The game | Here | Matters when |
| --- | --- | --- | --- |
| The type's name | `ℕ` | `MyNat` | always, on screen (decision 5) |
| Induction's goals | tagged `zero` and `succ` | tagged `base` and `step` | on screen only |
| `rfl` | a version limited to what is plainly equal | Lean's own, held back by the sealed numerals and opaque operations | tested the same on six goals (below); not proved the same in general |
| What is unlocked | by level, following the map of worlds | by level, in one line through the file | from Implication World on, where the map branches |
| Automatic names | every hypothesis reachable (`tactic.hygienic false`) | Lean's default | from Implication World on (`intro`, `cases`) |
| Later tactics | `exact`, `apply`, `intro`, `symm`, `cases … with`, `use`, `left`, `right`, `have`, `tauto`, `simp`, `simp_add`, `trivial`, `contrapose`, `decide` | none yet | Implication World on |

Tested on this branch with `rfl`: it closes `a = a`, and refuses `2 = succ 1`, `0 + 0 = 0`, `a * 0 = 0`, `2 * 2 = 4` and `0 = zero`. The game's own `Rfl.lean`, run here, also refused `2 = succ 1` and `a + 0 = a`; for the other four the game's answer is my reading of that file, and the game itself was not run.

### Can the game's own package be used?

Tried, as far as was allowed without downloading Mathlib:

- **Worked:** the installed Lean is 4.36.0, which is the game's toolchain. The game's `Game/Tactic/Rfl.lean` compiles unchanged with plain `lean`. Its `Game/Tactic/Rw.lean` compiles once its one Mathlib import line is removed (nothing in the file uses it). With both loaded, `rw [add_zero]` left `succ a = succ a` open, and `rfl` refused `2 = succ 1` and `a + 0 = a`, as `NNG.lean` does.
- **Did not work without Mathlib:** the game's `MyNat` itself (`Game/MyNat/Definition.lean` imports a Mathlib file for one attribute), its `induction` (Batteries and `Mathlib.Tactic.Cases`), and `use`, `tauto`, `contrapose`, `nth_rewrite`, `apply … at` and `have`, which are Mathlib's.
- **Not tried:** building the whole package. It needs Mathlib at v4.36.0, the game server library and the nine other packages its manifest lists. Mathlib is not on this machine at that version (another project has v4.33.1), and fetching it was outside what this task allowed. So whether the package works as a local dependency, and how long a check that imports it takes, are unknown.

**Recommendation:** keep `NNG.lean` growing by hand through Power, Implication, Advanced Addition and ≤ World. Their tactics exist in plain Lean or have a short stand-in (`cases h with a b` and `use` need a small macro each; none is written yet). Decide about Mathlib before Advanced Multiplication and Algorithm, which need `tauto` and `contrapose`.

Two things the checker needs before Implication World, and does not have:

1. **The map of worlds.** The level files' imports give: Tutorial → Addition → Multiplication → Power; Addition → Implication → Algorithm → Advanced Addition → ≤ → Advanced Multiplication (which also needs Multiplication). The map the game draws is computed by its engine and may differ; check it against the browser. `NNG.lean` is one line of lemmas, so a level in one branch could use a lemma from another. The fix is a `-- @world` marker and a table of which worlds each world stands on.
2. **Tactics that take terms.** `refused` knows the exact shapes of `rfl`, `rw`, `nth_rewrite`, `repeat` and `induction`. `exact`, `apply` and `intro` take arbitrary terms, so the rule "only these shapes" has to become "only these tactic names, and no escape words", which is a real change to how answers are screened.

## 3. The notebook's shape

One world to a notebook. `lean/03-multiplication-world.ipynb` is the model:

- a first cell with what the world proves, the attribution, **Stands on** and **Not here**;
- sections, one idea each: the meaning in a sentence, one instance worked in numbers, the same instance run in Lean in a `%%play` cell with its output, the likely wrong move run too, so Lean's own complaint is on the page;
- after a section, its exercises: one sentence of meaning, the statement in a Lean block, and a `%%prove N` cell that ships holding only a comment.

```
%%prove 2
induction m with d hd
rw [mul_zero]
```

```
Exercise 2: not yet. Every line ran, and 2 goals are left.

  induction m with d hd   ⊢ 0 * 0 = 0   (and 1 more goal)
  rw [mul_zero]           ⊢ 0 = 0   (and 1 more goal)

Goals now:
  case base
  ⊢ 0 = 0

  case step
  d : MyNat
  hd : 0 * d = 0
  ⊢ 0 * succ d = 0
```

What a cell prints:

| He typed | It prints |
| --- | --- |
| nothing | the goal the proof starts from |
| lines that all run, goals left | each line with the goal it left, then every goal still open, hypotheses included |
| a line that fails | the lines before it with their goals, the line Lean stopped at, Lean's message, and the goal before that line |
| a finished proof | `Exercise N: correct.` and each line with its goal |
| a tactic the game has not unlocked | that it isn't in the game yet; Lean is not run |

`%%play <statement>` runs lines against any statement and prints the same, without counting. `%%play --after mul_comm …` lets it use lemmas up to the one named.

### How the goals are read

`lean_check.trace_proof` (new) is `check_proof` with a `trace_state` placed after each of his lines. Lean is run with `--json`, which gives every message its line, so each printed goal is matched to the line above it. Lean stops at the first failing line, and what was printed before it survives, which is what makes "the goal at the point of failure" possible. It is the same checker as the cards': one Lean run on the same cut of `NNG.lean`, the same refusals.

Limits, as built:

- The goal is shown after each *line*. A list `rw [a, b, c]` on one line shows only where it ends. To see the middle, he puts the rewrites on separate lines.
- Lines after a failed line are not run.
- With several goals open, each line shows the first goal and a count; the full list is printed once, at the end.

### How fast

Measured on this machine (Apple M1 Max), 27 checks of the nine reference proofs through `check.exN`, tracing included: **0.51 s fastest, 0.59 s median, 0.64 s slowest**. A blank cell, which asks Lean for the starting goal, took 0.59 s. Lean takes 0.45 s to start on a one-line file, so nearly all of it is startup, and the growing prelude costs little so far.

### How it reports

`lean/checks03.py` declares its exercises in an `EXERCISES` table and has `ex1` … `ex9`, the form `tools/lesson.py` gives for checks that print their own lines (as the shader and NES checks do). `lean/game.py`, beside the notebooks, holds what every world shares: printing, `%%prove` and `%%play`. The names (`mul-one`, `zero-mul`, …) are recorded in `tests/test_lesson_files.py`. `uv run tools/tracker.py` shows the notebook as `lean/03-multiplication-world 0/9`, and `tools/today.py` lists it, because the Lean family now reads notebooks as well as card files.

Nothing is logged. A check writes one temporary file for Lean and removes it.

## 4. Scope and order

The game's worlds, in the order its `Game.lean` lists them. Level counts are counted from the level files and add up to the 79 the server reports.

| # | World | Levels | New tactics | New facts and definitions |
| --- | --- | --- | --- | --- |
| 01 | Tutorial | 8 | `rfl`, `rw` (and `repeat`, `nth_rewrite`, unlocked quietly) | numerals, `add_zero`, `add_succ` |
| 02 | Addition | 5 | `induction` | none |
| 03 | Multiplication | 9 | none | `mul_zero`, `mul_succ` |
| 04 | Power | 10 | none | `pow_zero`, `pow_succ`; the last level is a joke about Fermat with a pretend tactic |
| 05 | Implication | 11 | `exact`, `apply`, `intro`, `symm` | `succ_inj`, `zero_ne_succ`, `≠` |
| 06 | Advanced Addition | 6 | `cases` | none |
| 07 | ≤ | 11 | `use`, `left`, `right` | `≤` |
| 08 | Advanced Multiplication | 10 | `tauto`, `have` | none |
| 09 | Algorithm | 9 | `simp`, `simp_add`, `trivial`, `contrapose`, `decide` | `pred_succ`, `is_zero_zero`, `is_zero_succ` |

His cards cover Tutorial and Addition, and `NNG.lean` stopped at the end of Addition, so **Multiplication is the first world his cards do not show**. That is why it is the prototype: it is new to him, and it needs no new tactic, so the design could be tested without also inventing tactic stand-ins.

**Proposed order:** 03 Multiplication (built), 04 Power, then 01 and 02 as a backfill (decision 7), then 05 Implication, 06 Advanced Addition, 07 ≤, and 08 and 09 once Mathlib is decided.

**What one world costs.** Multiplication took: eleven statements in `NNG.lean`; a nine-row table and nine three-line functions in `checks03.py`; nine reference proofs; nine sections of text with twelve worked cells; one line changed in the checker for the world itself (a rewrite may now take a product as an argument); and tests. `trace_proof`, `game.py` and the tracker change were built once and serve every world. For a world with no new tactic (Power, and the Tutorial and Addition backfill) I expect about one working session of Claude's, plus his read of the text, since the text is the part that needs his eye. That is an estimate from one world, not a measurement. A world with new tactics costs more by the stand-ins and the screening rules for each, and Implication also carries the two checker changes named in section 2; I would not put a number on those before trying one.

**The other games.** All twelve require Mathlib, on six different Lean versions from 4.7.0 to 4.36.0. They cannot be checked the way this one is (a single `lean` run on a file with no imports, 0.6 s). Each would need a Lake project pinned to its toolchain, with Mathlib, and a check that imports it; none of that was tried. If he wants more after this game, the smaller ones are the place to start: Hilbert Geometry (36 levels), Linear Algebra (43), Program Verification (48), Set Theory (51, GPL), Knights and Knaves (59), Number Theory (64), A Lean Intro to Logic (88). Robo (157), Reintroduction to Proofs (158) and Real Analysis (139 levels in 44 worlds) are each about twice the size of the Natural Number Game.

## 5. Where it lives

`lean/`, which exists and is not on the site:

```
lean/
  NNG.lean                          the prelude: the game's numbers, facts and tactics, in order
  game.py                           what every world's checks share
  03-multiplication-world.ipynb     one world
  checks03.py                       its exercises: names, levels, ex1 … ex9
  cards01.json                      as before
  zero-to-qed/                      untouched
```

Reference proofs are in `tests/test_lean_worlds.py`. A new world adds `NN-<world>.ipynb`, `checksNN.py`, its statements in `NNG.lean`, its entry in `WORLD_TACTICS`, and its proofs and names in the tests.

**`index.yaml`: not added.** What I would propose when he wants it on the site: title "Lean: the Natural Number Game", each notebook `by: nathan-and-claude`, listed as `draft` until he starts it. A listed notebook is shown as saved, so his proofs would be public, as his code is in the other subjects. The attribution is in each notebook's first cell, so it shows on the page.

**Other games:** a subject folder each (`lean-logic/`, `lean-sets/`, …), since each has its own prelude and `checksNN.py` is numbered within a folder; each added to `tracker.SUBJECTS["Lean"]`.

**Cards.** Unchanged. A finished world's cards are drafted as `lean/cardsNN.json`, as `docs/decks.md` says. They should carry `nb::lean/NN` beside `src::nng::<world>` from now on, so the tracker can tie cards to the notebook; today the Lean rows count cards by world tag, and that still works.

**Docs to update on approval, not done here:** the Lean row of the table in `docs/decks.md` ("Decide"), and the list of family docs in `CLAUDE.md`.

## What was run, and what was not

Run on the branch:

- `sh tools/test.sh`: passes. The new tests prove all nine levels through the notebook's own checks.
- `node ../site/sites/notebooks/scripts/check-content.mjs <worktree>`: exits 0; `lean` is among its ignored folders, since it has no `index.yaml`.
- The notebook was executed top to bottom in a Jupyter kernel; the saved outputs of its worked cells are from that run. Its nine proof cells hold no proof.
- `uv run tools/add_lean_cards.py lean/cards01.json --dry-run`: all 25 existing cards still pass against the longer prelude.
- `uv run tools/tracker.py` counts the notebook, and `today.unfinished` lists it.

Found on the way and fixed: `lean_check.prelude_upto` could not cut at the last lemma in the file, because the file's opening comment also contains the text `-- @end`. No card used the last lemma, so it had not shown.

Not run, or not known:

- Nobody has typed a proof into the notebook in JupyterLab by hand. The magics ran in a kernel, not in the browser.
- The game's own package was not built (section 2).
- How the notebook reads on the site: it is not listed, so nothing renders it.
- The teaching text follows the summary of the house rules in `CLAUDE.md`; the full rules are in the private folder and were not read from here.
