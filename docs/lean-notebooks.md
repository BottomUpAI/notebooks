# Lean lesson notebooks: the Natural Number Game, a world to a notebook

Status, Dec 8, 2026: five worlds are built on the branch `lean-game-notebooks` (Tutorial, Addition, Multiplication, Power, Implication). Four are not (Advanced Addition, ≤, Advanced Multiplication, Algorithm). Nothing here is on `main`, and no `index.yaml` was added or changed.

The idea: each world of the [Natural Number Game](https://adam.math.hhu.de/#/g/leanprover-community/nng4) becomes a lesson notebook. He types a proof in a cell, Lean checks it on this machine with the checker the Lean cards use, and the cell shows the goal after each line. One place to work, and a place where a question can be asked. The aim is the game's coverage and then well past it, not a replica of the game.

## What Nathan decided (Dec 8)

| Question | Decision |
| --- | --- |
| Are a game's statements, lemma names and level order "copies of other people's problem statements"? | No. The rule in `CLAUDE.md` is about the prose that surrounds a problem: introductions, hints, explanations. Statements, names and order may be taken, with credit. Prose is always written fresh. |
| Mathlib | Yes. It is installed, outside the repository (see "Mathlib"). |
| Tutorial and Addition, which he has done in the browser | Built as notebooks 01 and 02, with the most care, so every existing card has a notebook. |
| `ℕ` or `MyNat` | Goals show `ℕ`. Notebook 01 says once that it is the game's own type, named `MyNat` in the Lean file, and why. |
| Strict replication of any game | Not wanted. Nothing is copied from the GPL Set Theory Game, so its license question does not arise. Go deeper where a game is thin. |
| Axioms in `NNG.lean` with the proofs in the tests | Kept. |
| A copy of the Apache license in `lean/` | Not added. |
| The tracker reading `%%prove N` cells | Kept. |

## Open questions

1. **Tagging the cards in Anki.** The dry run is below ("Cards"). Writing the tags makes six cards that have never been shown wait until notebooks 01 and 02 are finished. He has done both worlds in the browser, so he may want those six sooner; then finish the notebooks first, or leave the tags off until he has.
2. **`succ_inj` and `zero_ne_succ`.** The game gives these two to the player. Here they are proved in `NNG.lean` in ordinary Lean, outside the game's tactics. The game has him re-prove `succ_inj` later, in Algorithm World, with `pred`. Fine for now; it matters when that world is built.
3. **Where Algorithm World goes.** The game lists it last, but its level files are imported by Advanced Addition, so in the game's own dependency order it comes before worlds 06 to 08. Number it 06 (dependency order) or 09 (the listing's order)? The table in section 4 uses the listing's order.
4. **The four worlds not built**, and the series proposed in section 6: which first.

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

The engine itself, `leanprover-community/lean4game`, is GPL-3.0. Nothing of it is used. "Needs Mathlib" means the lakefile requires it; whether every level truly uses it was not checked.

Five of the MIT files name only Jon Eugster, the author of the template the games start from. Credit for those games should name the authors from the game's own credits page, not from `LICENSE`.

### The line

| Taken from the game | Written fresh |
| --- | --- |
| Each level's theorem statement, as Lean (`theorem mul_one (m : ℕ) : m * 1 = m`) | Every sentence of prose: meanings, worked instances, cautions, section headings |
| The lemma names (`mul_one`, `zero_mul`) and the world's name | The worked examples, which use statements that are not the levels' |
| The order of the levels, and which lemma and tactic is available at each | The exercise prompts |
| The definitions' shape: a number type with `zero` and `succ`; `+`, `*` and `^` as two axioms each | The reference proofs, written for the tests and checked by Lean |
| | Extra exercises between the game's levels (four in notebook 01, two in notebook 02) |

Not taken: level introductions, hints, conclusions, tactic and theorem documentation, images. The level files were read for their `Statement`, `NewTactic` and `NewTheorem` lines only, with a script that prints nothing else.

**Attribution each notebook carries**, in its first cell: the game's name and link, its creators as the game credits them, the repository and its license, which exercises are the game's levels, and one sentence saying the statements, names and order are the game's and the text is not. The checks files and `NNG.lean` say the same in their headers.

## 2. Fidelity to the game's Lean

`lean/NNG.lean` is a plain Lean file, no imports, that rebuilds what the game's player sees:

- its own `MyNat`, written and printed `ℕ`, with `zero` and `succ`, and numerals through a sealed `ofNat`, so `rfl` cannot unfold `2`;
- `+`, `*` and `^` as `opaque` functions known only through the game's two axioms each;
- `rw` redefined to rewrite and stop; `induction n with d hd` as the game's one-line form; `nth_rewrite`;
- one `-- @world` line per world and one `-- @lemma` line per lemma, in the game's order.

`tools/lean_check.py` does the rest before Lean runs.

**What a level sees.** A level sees its own world's lemmas so far and every lemma of the worlds its world stands on (`DEPENDS`), and nothing else. Implication World stands on Addition only, so `mul_comm` is an unknown name there, as in the game. The table so far, from the imports of the game's level files: Tutorial → Addition → Multiplication → Power, and Addition → Implication. The map the game draws is computed by its engine and was not compared with this.

**What a level may type.** Each world unlocks tactics (`WORLD_TACTICS`), and each tactic has a shape. `rfl`, `rw`, `nth_rewrite`, `repeat` and `induction` are held to the game's exact forms. From Implication World on, `exact`, `apply`, `intro` and `symm` take terms, so they are held to this: a term is names, numerals, brackets and the arithmetic signs. No dots, so no `Nat.rec` and no `h.symm`; and `by`, `fun`, `show`, `from` and `sorry` are refused anywhere in an answer. A name from Lean's own library with no dot in it (`absurd`, `congrArg`) is not refused. Such a proof is still a proof, but it is not the game's.

**Where it still differs from the game.**

| | The game | Here |
| --- | --- | --- |
| Induction's goals | tagged `zero` and `succ` | tagged `base` and `step` |
| `rfl` | a version limited to what is plainly equal | Lean's own, held back by the sealed numerals and opaque operations. Tested the same on six goals; not proved the same in general. |
| Unlocking | level by level | tactics by world, lemmas by level. Three levels are a little looser: the first two of Tutorial World may use `one_eq_succ_zero`, and the tactics of a world are all there from its first level. |
| Automatic names | every hypothesis reachable | Lean's default. It has not mattered yet. |
| `succ_inj`, `zero_ne_succ` | proved from `pred` and `is_zero` | proved from how the type is built (open question 2) |
| Power World, level 10 | a joke level with a pretend tactic | left out |

**The game's own package** was not built, and is no longer needed: the plain prelude plus single Mathlib tactic files does what the worlds so far need. Earlier findings stand: the game's `Rfl.lean` compiles in plain Lean, and `Rw.lean` does once one unused Mathlib import is removed.

## Mathlib

- **Where:** `~/Projects/BottomUpLabs/lean-mathlib/`, a small Lake project beside the repository. It is in no git repository. `$LEAN_MATHLIB_HOME` moves it.
- **How big:** 7.3 GB, of which Mathlib is 6.9 GB. Lake's shared download cache, `~/.cache/mathlib`, grew from 440 MB to 897 MB.
- **How:** `sh tools/lean_mathlib.sh`, which writes a `lakefile.toml` pinned to the commit NNG4's manifest pins (`fc4f59e577…`, the tag `v4.36.0`) and Lean 4.36.0, then runs `lake update` and `lake exe cache get`. Nothing was compiled. It fetched `leanprover-community/mathlib4` and what Mathlib itself requires: `plausible`, `LeanSearchClient`, `import-graph`, `ProofWidgets4`, `aesop`, `quote4` and `batteries` from `leanprover-community`, and `leanprover/lean4-cli`. Nothing else was needed.
- **How it is used:** a world that needs a Mathlib tactic names the file in `WORLD_IMPORTS` (Implication: `Mathlib.Tactic.ApplyAt`, for `apply … at h`). The checker puts the import at the top of the file it runs and puts Mathlib's built files on `LEAN_PATH`. `NNG.lean` itself stays plain Lean, and worlds 01 to 04 and the cards run without Mathlib.
- **If it is missing:** a check in a world that needs it prints the line to run. The tests that need it are skipped.

## 3. The notebook's shape

One world to a notebook:

- a first cell with what the world proves, the attribution, **Stands on** and **Not here**;
- sections, one idea each: the meaning in a sentence, one instance worked, the same instance run in Lean in a `%%play` cell with its output, and the likely wrong move run too, so Lean's own complaint is on the page;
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
  d : ℕ
  hd : 0 * d = 0
  ⊢ 0 * succ d = 0
```

| He typed | It prints |
| --- | --- |
| only a comment | the goal the proof starts from |
| lines that all run, goals left | each line with the goal it left, then every goal still open, hypotheses included |
| a line that changes a hypothesis (`rw … at h`, `intro h`, `apply … at h`) | beside that line, the hypothesis as it now reads |
| a line that fails | the lines before it with their goals, the line Lean stopped at, Lean's message, and the goal before that line |
| a finished proof | `Exercise N: correct.` and each line with its goal |
| a tactic the game has not unlocked | that it isn't in the game yet; Lean is not run |

`%%play <statement>` runs lines against any statement and prints the same, without counting. `%%play --after mul_comm …` lets it use lemmas up to the one named.

**How the goals are read.** `lean_check.trace_proof` is `check_proof` with a `trace_state` placed after each of his lines. Lean is run with `--json`, which gives every message its line, so each printed goal is matched to the line above it. It is the same checker as the cards'.

Limits, as built: the goal is shown after each *line*, so a list `rw [a, b, c]` on one line shows only where it ends; lines after a failed line are not shown; with several goals open, each line shows the first goal and a count. A cell must hold at least a comment, because Jupyter refuses a cell magic with nothing under it.

**How fast.** On this machine (Apple M1 Max): 0.51 to 0.64 s a check in the worlds that need no Mathlib (27 checks, median 0.59 s), and 0.93 to 1.01 s in Implication World, which imports one Mathlib file (11 checks). Lean itself takes 0.45 s to start.

**How it reports.** Each `lean/checksNN.py` declares its exercises in an `EXERCISES` table and has `ex1` … `exN`, the form `tools/lesson.py` gives for checks that print their own lines. `lean/game.py` holds what every world shares. The names are recorded in `tests/test_lesson_files.py`. `uv run tools/tracker.py` shows each notebook (`lean/01-tutorial-world 0/12`), and `tools/today.py` lists them. Nothing is logged.

## 4. Scope and order

| # | World | Game levels | Exercises here | New tactics | Status |
| --- | --- | --- | --- | --- | --- |
| 01 | Tutorial | 8 | 12 | `rfl`, `rw`, `repeat`, `nth_rewrite` | built |
| 02 | Addition | 5 | 7 | `induction` | built |
| 03 | Multiplication | 9 | 9 | none | built |
| 04 | Power | 10 | 9 (the joke level is left out) | none | built |
| 05 | Implication | 11 | 11 | `exact`, `apply`, `intro`, `symm`, and `rw … at` | built; needs Mathlib |
| 06 | Advanced Addition | 6 | | `cases` | not built |
| 07 | ≤ | 11 | | `use`, `left`, `right` | not built |
| 08 | Advanced Multiplication | 10 | | `tauto`, `have` | not built |
| 09 | Algorithm | 9 | | `simp`, `simp_add`, `trivial`, `contrapose`, `decide` | not built |

Notebooks 01 and 02 have more exercises than the game has levels, on purpose: the first proofs are where he had trouble, so the steps are smaller. In 01, a second hypothesis, a deeper numeral, `repeat`, and using a lemma just proved each get an exercise of their own. In 02, the two goals of the first induction are each proved alone before the whole proof is asked for.

**What the remaining four need.** `cases h with a b` in the game's form and `use` (a short stand-in each, or Mathlib's); `left`, `right`, `have`, `trivial`, `decide` (plain Lean); `tauto` and `contrapose` (Mathlib: one import each); `simp` held to the game's use of it, and the game's own `simp_add`; the definition of `≤`; `pred` and `is_zero` for Algorithm World; and shapes in the checker for each. Goals with "there is" and "or" in them also need the display looked at. I would not put a size on these before trying one.

**What one world costs.** Multiplication and Power each took: about a dozen statements in `NNG.lean`, a table of levels, nine reference proofs, eight or nine sections of text with about a dozen worked cells, and tests. Implication took that and the checker changes for a branch of the map, for term-taking tactics and for Mathlib. The text is the part that needs his eye.

**The other games.** All twelve require Mathlib, on six Lean versions from 4.7.0 to 4.36.0. Since nothing is to be replicated strictly, they matter as lists of what a subject should cover, not as things to port. Section 6 takes it from there.

## 5. Where it lives

```
lean/
  NNG.lean                          the prelude: the game's numbers, facts and tactics, world by world
  game.py                           what every world's checks share
  01-tutorial-world.ipynb           checks01.py   cards01.json (12 cards)
  02-addition-world.ipynb           checks02.py   cards02.json (13 cards)
  03-multiplication-world.ipynb     checks03.py
  04-power-world.ipynb              checks04.py
  05-implication-world.ipynb        checks05.py
  zero-to-qed/                      untouched
tools/lean_check.py                 the checker (cards and notebooks)
tools/lean_mathlib.sh               sets up Mathlib beside the repository
tools/tag_lean_notebooks.py         gives the cards in Anki their notebook's tag (a dry run unless --write)
tests/test_lean_worlds.py           the reference proofs
```

A new world adds `NN-<world>.ipynb`, `checksNN.py`, its statements under a `-- @world` line in `NNG.lean`, its entries in `WORLD_TACTICS` and `DEPENDS` (and `WORLD_IMPORTS` if it needs Mathlib), and its proofs and names in the tests. A level's `after` is the lemma just above it in `NNG.lean`; for a world's first level that is the last lemma of the world before it in the file.

**`index.yaml`: not added.** What I would propose: title "Lean: the Natural Number Game", each notebook `by: nathan-and-claude`, listed as `draft` until he starts it. A listed notebook is shown as saved, so his proofs would be public, as his code is in the other subjects.

**Docs to update on approval, not done here:** the Lean row of the table in `docs/decks.md` ("Decide"), its "Adding" paragraph (one cards file per notebook now), and the list of family docs in `CLAUDE.md`.

### Cards

`lean/cards01.json` held both worlds' cards. It is now two files, one per notebook: `cards01.json` (the 12 Tutorial World cards) and `cards02.json` (the 13 Addition World cards). Every card carries `nb::lean/01` or `nb::lean/02` beside its `src::nng::<world>` tag, as the other families' cards carry their notebook. All 25 reference answers still pass a dry run of the adder. Nothing about a card's content changed.

Anki was not written to. `uv run tools/tag_lean_notebooks.py` is a dry run, and on Dec 8 it printed:

```
25 Lean notes in Anki; 0 already name a notebook.
  nb::lean/01: 12 notes (1 never shown: they will wait for the notebook)
  nb::lean/02: 13 notes (5 never shown: they will wait for the notebook)
Dry run: nothing changed. Add --write to tag them.
```

So `--write` would add one tag to each of 25 notes and change nothing else. Its one effect on the drill: by the rule in `tools/card_hold.py`, a card that has never been shown waits until its notebook is finished, so six cards would wait for notebooks 01 and 02 (open question 1). The 19 already in review are not held.

Two smaller things. The fronts stored in Anki say `MyNat` where the checker now prints `ℕ`; a front is only rewritten if a card is added again. And the tracker still counts Lean cards by world tag, a row per cards file, which goes on working; moving the Lean family to the `nb::` count the other families use is a small change for after the tags are written.

## 6. Further series, beyond the games

He asked for ideas, with `~/Projects/bitwitco` as the list of subjects (forty have cards there) and a liking for lambda calculus and combinators. These are recommendations in order, not a survey. Nothing from bitwit's cards or explanations is used; its subject and topic names were read as a table of contents.

What makes a subject fit a checked Lean notebook: its atoms are single rewrites or single rule applications, so one line of proof is one step and the goal after it is worth looking at. What makes it fit a Python notebook instead: the answer is a value, a function or a machine, and running it is the check.

### As Lean notebooks

**1. Logic by natural deduction: propositional, then predicate.** The direct continuation of Implication World, and the base every later proof stands on.
Atoms: one connective at a time, and for each, the tactic that proves it and the tactic that uses it: `→` (`intro`, `apply`), `∧` (`constructor`, `cases`), `∨` (`left` and `right`, `cases`), `¬` and `False`, `↔`, then `∀` (`intro`, `specialize`) and `∃` (`use`, `cases`), and last the classical moves (`by_contra`), marked as such.
Size: about 7 notebooks (4 propositional, 3 predicate). Covers bitwit's propositional, predicate and constructive logic, and the ground of the Logic game and of the first half of Reintroduction to Proofs.
Needs: shapes in the checker for the new tactics; a prelude of its own with plain `Prop` variables; nothing else. No Mathlib.

**2. Combinator calculus, as equations.** The one he named that fits best, and it fits today's checker almost as it stands.
The idea is to treat combinators the way the game treats `+`: an opaque "apply", and each combinator given by one equation, `K x y = x` and `S x y z = x z (y z)`. Then a reduction is a `rw`, one step a line, and the goal after each line is the term so far. Proving `S K K x = x` is two rewrites and `rfl`.
Atoms: application and its brackets (left-grouped, like `a + b + c`); `K`; `S`; deriving `I`, then `B`, `C`, `W` and the rest of the usual set; "find a combinator that does this", stated as "there is a `c` with `c x y = …`" and answered with `use`; bracket abstraction by hand, rule by rule; Church booleans and numerals as combinators; a fixed-point combinator, where `rw` runs forever unless aimed, which is its own lesson.
Size: 5 to 6 notebooks.
Needs: `use` (already on the list for ≤ World); a prelude file of its own. What it cannot do in this form is tell reduction from equality: "this term has no normal form" is not sayable with `=`. That part belongs to the Lean file he already has (`CombinatorCalculusPlayground`, where terms are data and a step is a relation), and would be a seventh notebook of a different kind, needing item 6's "define it" exercises.

**3. Algebra from axioms: groups, then rings and Boolean algebras.** Rewriting puzzles of exactly the game's kind, on a subject where the game stops.
Atoms: a group given by three equations; each standard consequence as one exercise (the other-sided identity and inverse, cancellation, uniqueness of the identity and of inverses, the inverse of a product, of an inverse); then the same for a ring (`0 * a = 0`, signs); then a Boolean algebra, where the laws of bitwit's boolean logic become things proved.
Size: 4 to 5 notebooks. Covers the start of bitwit's abstract algebra and algebraic foundations.
Needs: nothing new but a prelude file. It can be started before the game's last four worlds.

**4. Past the game on its own numbers: even and odd, divisibility, strong induction, primes.** These are the worlds NNG4 lists as unfinished. Building them is going "well past" the game on its home ground.
Atoms: `∃` in a definition (`even n` means there is a `k` with `n = k + k`); divisibility and its order-like laws; strong induction as a second induction principle; a prime as a statement about divisors.
Size: 4 notebooks. Covers the start of bitwit's number theory.
Needs: worlds 06 to 08 first (`cases`, `use`, `have`).

**5. Sets, with Mathlib.** The coverage of the Set Theory Game, written fresh.
Atoms: membership; subset as "for every `x`"; intersection as "and", union as "or", complement as "not"; equality of sets by two inclusions; families of sets.
Size: 5 notebooks. Each proof is predicate logic under another name, so it comes after series 1.
Needs: Mathlib's sets. A check that imports them took 1.1 s here once warm, 4.4 s the first time.

**6. Proofs as programs (Curry–Howard), in term mode.** The same statements as series 1, proved by writing the term (`fun h => …`) and not by tactics. This is where Lean is the subject and not the tool, and it is the bridge to lambda calculus.
Size: 3 to 4 notebooks, covering the core of bitwit's type theory and the start of dependent types.
Needs: a second kind of exercise, where he writes a definition or a term and the check is that it has the stated type. That is new work in the checker (the present one screens tactic lines), so it ranks below what needs none.

### Better as Python notebooks in this system

The check is "run it and compare", which `tools/lesson.py` already does.

- **Lambda calculus.** His other named wish, and my recommendation is Python for most of it. Its atoms are operations on terms: free and bound variables, substitution and capture, one beta step, normal order against applicative order, Church booleans, numerals and pairs, de Bruijn indices, closures and an abstract machine. Each is a small function he writes, or a term he writes that a reducer runs. In Lean the same work is mostly fighting binders. About 8 notebooks, covering bitwit's lambda calculus and lambda implementation. Needs: one reducer module with a parser and printer for terms, written once. Where it meets Lean: bracket abstraction joins it to series 2, and typing joins it to series 6.
- **Automata and computability.** Machines as tables; the check runs them on strings. About 6 notebooks.
- **Rewriting systems.** Normal forms, critical pairs, completion on small systems, computed. About 4.
- **Lisp, as an interpreter built in steps.** About 5.
- **Logic programming.** Unification and resolution as functions. About 3.
- **Combinatorics, probability, information theory.** Counts and numbers; a check compares a value. He has MathAcademy for much of this; only what it lacks.
- **Game theory, mechanism design, combinatorial games.** Equilibria and nim-values computed on small games. About 4.
- **Graph theory and database theory.** These overlap the DSA notebooks; fold in, not a series.

### Would not fit

- **Organizational dynamics, adversarial organizational dynamics.** Judgment, with no answer a program can check. The rule here is that every exercise is checked by running it.
- **Complexity theory, communication complexity, descriptive complexity, circuit-style lower bounds.** The content is proofs about all algorithms. Formalizing them in Lean is research-level, and in Python there is nothing to run.
- **Topology, category theory, modal logic.** Possible in Lean with Mathlib, but the first notebook would be weeks of definitions before a proof he could type. Not now.
- **Limits, differential calculus, trigonometry.** Real analysis in Lean is steep (the Real Analysis game is 139 levels), and MathAcademy already covers the ground.
- **Distributed systems, concurrency.** They want a model checker, which is a different tool from either kind of notebook.

### If only one is started

Series 3 (algebra) or series 2 (combinators): both run on the checker as it is today, need no Mathlib and none of the unbuilt worlds, and each could have a first notebook in a session. Series 1 (logic) is the most valuable but shares its new tactics with worlds 06 and 07, so it is best built with them.

## What was run, and what was not

Run on the branch:

- `sh tools/test.sh` and `node ../site/sites/notebooks/scripts/check-content.mjs <worktree>` before the commits; the last full run is in the report. `lean` is among the content check's ignored folders, since it has no `index.yaml`.
- Every level of the five worlds is proved in the tests through the notebook's own checks: 48 reference proofs.
- Each notebook was executed top to bottom in a Jupyter kernel; the saved outputs of the worked cells are from those runs. No proof cell holds a proof.
- The adder's dry run on both card files, and the tagger's dry run against Anki (which only read).
- Mathlib: `apply … at` from `Mathlib.Tactic.ApplyAt` in every Implication World check; one timing of `Mathlib.Data.Set.Basic`.

Found on the way and fixed: `lean_check.prelude_upto` could not cut at the last lemma in the file; and a line Lean recovers from (a wrong term given to `exact`) was shown as if it had run.

Not run, or not known:

- Nobody has typed a proof into a notebook in JupyterLab by hand. The magics ran in a kernel, not in the browser.
- How the notebooks read on the site: none is listed, so nothing renders them.
- The game itself was never run, so "as in the game" rests on reading its level files.
- `tools/tag_lean_notebooks.py --write` has only been run against a stand-in for Anki, in the tests.
- The teaching text follows the summary of the house rules in `CLAUDE.md`; the full rules are in the private folder and were not read from here.
