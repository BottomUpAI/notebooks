# Lean lesson notebooks: the Natural Number Game, a world to a notebook

Status, Dec 18, 2026: all nine worlds of the game are on `main` as notebooks 01 to 09: 91 exercises, of which 78 are the game's levels and 13 are smaller steps put between them. `lean/index.yaml` lists all nine as `draft` until he starts them. (Built Dec 8 on the branch `lean-game-notebooks`; the sections below that say "on the branch" describe that build.)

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
| Tag the 25 cards to notebooks 01 and 02 | Yes, at the merge, not before (see "Cards"). |
| What next | The game first: the four remaining worlds before any new series. Done. |
| Where Algorithm World goes | In dependency order: it is notebook 06, and the three worlds that stand on it are 07 to 09. |
| Bare names from Lean's own library (`absurd`, `congrArg`) accepted by `exact` | Fine. Left as it is. |
| The line for `CLAUDE.md` | Approved: "Problem statements, lemma names and level order may be taken from a source with credit; the no-copying rule covers the prose around them (introductions, hints, explanations)." Added at the merge, not on this branch. |

## Open questions

1. **`succ_inj` and `zero_ne_succ`** are proved in `NNG.lean` in ordinary Lean and given to the player in Implication World, as the game gives them. Algorithm World (06) then has him prove both from `pred` and `is_zero`, as the game does. **Answered Dec 18:** a `Level` can set tactics or lemmas aside with `forbid=` (`lean/game.py`), checked by the same screen that refuses a locked tactic (`lean_check.refused`). 06 sets aside `simp` and `simp_add` in exercise 2, `simp_add` in exercise 3 and `succ_inj` in exercise 5.
2. **An exercise after a world's last lemma was checked with the next world's tactics unlocked.** The checker knew a level's world only from the lemma that follows it in the file, so the two exercises at the end of 01 could use `induction`, 05's last could use Algorithm World's tactics, and 06's last two could use `cases`. **Answered Dec 18:** a `Level` can name its world with `world=` (`lean/game.py`), passed on to `lean_check` (`playing`, `allowed_tactics`, `refused`, `trace_proof`), which accepts only the world of `after` or the next one. 01 ex 11 and 12, 05 ex 11 and 06 ex 8 and 9 set it. The card files store nothing new: a card without a world plays as before.
3. **The hold for Lean cards is not built** (see "Cards"): with the tags written, nothing holds a new Lean card until its notebook is finished. Build it, now that every Lean card has a notebook?
4. **The series in section 6:** which first. **Answered Dec 18** (section 6, "If only one is started"): logic, then algebra, then past the game, then Tao's *Analysis I*.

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

**What a level sees.** A level sees its own world's lemmas so far and every lemma of the worlds its world stands on (`DEPENDS`), and nothing else. Implication World stands on Addition only, so `mul_comm` is an unknown name there, as in the game. The table, from the imports of the game's level files:

```
Tutorial → Addition → Multiplication → Power
                  ↘ Implication → Algorithm → Advanced Addition → ≤ ↘
                    Multiplication ───────────────────────────────→ Advanced Multiplication
```

Advanced Multiplication stands on ≤ and on Multiplication, so it sees every world but Power. The map the game draws is computed by its engine and was not compared with this. A world's first level also sees what the world opens with (the definition of `≤`, the `cases` and `use` tactics), which sits under the world's `-- @world` line, above its first lemma.

**What a level may type.** Each world unlocks tactics (`WORLD_TACTICS`), and each tactic has a shape. `rfl`, `rw`, `nth_rewrite`, `repeat` and `induction` are held to the game's exact forms. From Implication World on, `exact`, `apply`, `intro` and `symm` take terms, so they are held to this: a term is names, numerals, brackets and the arithmetic signs. No dots, so no `Nat.rec` and no `h.symm`; and `by`, `fun`, `show`, `from` and `sorry` are refused anywhere in an answer. A name from Lean's own library with no dot in it (`absurd`, `congrArg`) is not refused. Such a proof is still a proof, but it is not the game's. Nathan's call, Dec 8: leave it.

The later worlds' tactics are held to these forms and no others: `cases n with d`, `cases h with a b`, `cases h`; `use` and a term; `left`, `right`, `trivial`, `decide`, `tauto` and `simp_add` typed alone; `simp only [name, name]`, with no `at` and no bare `simp`; `contrapose! h`; `have h : statement` and `have h := term`, with no `by`; and, in the last world only, `induction b with d hd generalizing c`.

**Where it still differs from the game.**

| | The game | Here |
| --- | --- | --- |
| Induction's goals | tagged `zero` and `succ` | tagged `base` and `step` |
| `rfl` | a version limited to what is plainly equal | Lean's own, held back by the sealed numerals and opaque operations. Tested the same on six goals; not proved the same in general. |
| Unlocking | level by level | tactics by world, lemmas by level. Three levels are a little looser: the first two of Tutorial World may use `one_eq_succ_zero`, and the tactics of a world are all there from its first level. |
| Automatic names | every hypothesis reachable | Lean's default. It has not mattered yet. |
| `succ_inj`, `zero_ne_succ` | proved from `pred` and `is_zero` | proved from how the type is built, and proved again by him in 06, where the check sets `succ_inj` aside |
| `decide` | runs a procedure for equality built from Algorithm World's lemmas | carries the numerals over to Lean's own numbers and decides there, because `+` here has no definition to run. It settles statements with numerals, `succ`, `+`, `=` and `≠`; not `*`, `^` or `≤`. |
| `cases` | the game's own tactic | a stand-in: on a number, the two goals; on "there is", "and" or "or", told apart by the hypothesis's form. The two goals of an "or" are tagged `first` and `second`. |
| `use` | the game's own, which does not try `rfl` afterward | a stand-in that only names the number |
| `have`, `tauto`, `contrapose!`, `apply … at` | Mathlib's | Mathlib's, the same files |
| An exercise after a world's last lemma | the level's own world | the same, when its `Level` says `world=` (every such exercise in 01 to 09 does); a Lean card has no world and plays in the next one |
| Power World, level 10 | a joke level with a pretend tactic | left out |

**The game's own package** was not built, and is no longer needed: the plain prelude plus single Mathlib tactic files does what the worlds so far need. Earlier findings stand: the game's `Rfl.lean` compiles in plain Lean, and `Rw.lean` does once one unused Mathlib import is removed.

## Mathlib

- **Where:** `~/Projects/BottomUpLabs/lean-mathlib/`, a small Lake project beside the repository. It is in no git repository. `$LEAN_MATHLIB_HOME` moves it.
- **How big:** 7.3 GB, of which Mathlib is 6.9 GB. Lake's shared download cache, `~/.cache/mathlib`, grew from 440 MB to 897 MB.
- **How:** `sh tools/lean_mathlib.sh`, which writes a `lakefile.toml` pinned to the commit NNG4's manifest pins (`fc4f59e577…`, the tag `v4.36.0`) and Lean 4.36.0, then runs `lake update` and `lake exe cache get`. Nothing was compiled. It fetched `leanprover-community/mathlib4` and what Mathlib itself requires: `plausible`, `LeanSearchClient`, `import-graph`, `ProofWidgets4`, `aesop`, `quote4` and `batteries` from `leanprover-community`, and `leanprover/lean4-cli`. Nothing else was needed.
- **How it is used:** a world that needs a Mathlib tactic names the file in `WORLD_IMPORTS`: Implication `Mathlib.Tactic.ApplyAt` (`apply … at h`), Algorithm `Mathlib.Tactic.Contrapose`, Advanced Multiplication `Mathlib.Tactic.Tauto` and `Mathlib.Tactic.Have`. A world also gets the imports of the worlds it stands on, so 05 to 09 all need Mathlib. The checker puts the imports at the top of the file it runs and puts Mathlib's built files on `LEAN_PATH`. `NNG.lean` itself stays plain Lean, and worlds 01 to 04 and the cards run without Mathlib.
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

**How fast.** On this machine (Apple M1 Max): 0.51 to 0.64 s a check in the worlds that need no Mathlib (27 checks, median 0.59 s), 0.93 to 1.01 s in Implication World (11 checks), and 1.03 to 1.36 s in worlds 06 to 09 (43 checks). Lean itself takes 0.45 s to start.

**How it reports.** Each `lean/checksNN.py` declares its exercises in an `EXERCISES` table and has `ex1` … `exN`, the form `tools/lesson.py` gives for checks that print their own lines. `lean/game.py` holds what every world shares. The names are recorded in `tests/test_lesson_files.py`. `uv run tools/tracker.py` shows each notebook (`lean/01-tutorial-world 0/12`), and `tools/today.py` lists them. Nothing is logged.

## 4. Scope and order

| # | World | Game levels | Exercises here | New tactics | Stands on |
| --- | --- | --- | --- | --- | --- |
| 01 | Tutorial | 8 | 12 | `rfl`, `rw`, `repeat`, `nth_rewrite` | |
| 02 | Addition | 5 | 7 | `induction` | 01 |
| 03 | Multiplication | 9 | 9 | none | 02 |
| 04 | Power | 10 | 9 (the joke level is left out) | none | 03 |
| 05 | Implication | 11 | 11 | `exact`, `apply`, `intro`, `symm`, and `rw … at` | 02 |
| 06 | Algorithm | 9 | 9 | `simp only`, `simp_add`, `trivial`, `contrapose!`, `decide` | 05 |
| 07 | Advanced Addition | 6 | 7 | `cases` | 06 |
| 08 | ≤ | 11 | 14 | `use`, `left`, `right` | 07 |
| 09 | Advanced Multiplication | 10 | 13 | `tauto`, `have`, `induction … generalizing` | 08 and 03 |

The numbers follow what stands on what, which is Nathan's call (Dec 8): the game lists Algorithm World last, but Advanced Addition's level files import it. Every notebook stands only on lower numbers. 05 to 09 need Mathlib.

Where a notebook has more exercises than the game has levels, the extra ones are smaller steps put before the level that needs them, each on a statement that is not a level's:

- **01** (four): a second hypothesis, a deeper numeral, `repeat`, and using a lemma just proved.
- **02** (two): the two goals of the first induction, each proved alone before the whole proof is asked for.
- **07** (one): a false hypothesis closes any goal, before the level where that is one step among several.
- **08** (three): a first `use` with nothing to rewrite; a first `cases` on a `≤` hypothesis, which is also one branch of `le_total`; a first `right`.
- **09** (three): a first `tauto`; the fact that `mul_right_eq_one` has to state with `have`; the base case of `mul_left_cancel` alone.

The four hardest levels (`le_antisymm`, `le_total`, `mul_right_eq_one`, `mul_left_cancel`) each carry a plan in words, step by step, and no Lean.

**What one world costs.** About a dozen statements in `NNG.lean`, a table of levels, the reference proofs, eight or nine sections of text with about a dozen worked cells, and tests. The text is the part that needs his eye.

**The other games.** All twelve require Mathlib, on six Lean versions from 4.7.0 to 4.36.0. Since nothing is to be replicated strictly, they matter as lists of what a subject should cover, not as things to port. Section 6 takes it from there.

## 5. Where it lives

```
lean/
  NNG.lean                               the prelude: the game's numbers, facts and tactics, world by world
  game.py                                what every world's checks share
  01-tutorial-world.ipynb                checks01.py   cards01.json (12 cards)
  02-addition-world.ipynb                checks02.py   cards02.json (13 cards)
  03-multiplication-world.ipynb          checks03.py
  04-power-world.ipynb                   checks04.py
  05-implication-world.ipynb             checks05.py
  06-algorithm-world.ipynb               checks06.py
  07-advanced-addition-world.ipynb       checks07.py
  08-le-world.ipynb                      checks08.py
  09-advanced-multiplication-world.ipynb checks09.py
  zero-to-qed/                           untouched
tools/lean_check.py                      the checker (cards and notebooks)
tools/lean_mathlib.sh                    sets up Mathlib beside the repository
tools/tag_lean_notebooks.py              gives the cards in Anki their notebook's tag (a dry run unless --write)
tests/test_lean_worlds.py                the reference proofs
```

A new world adds `NN-<world>.ipynb`, `checksNN.py`, its statements under a `-- @world` line in `NNG.lean`, its entries in `WORLD_TACTICS` and `DEPENDS` (and `WORLD_IMPORTS` if it needs Mathlib), and its proofs and names in the tests. A level's `after` is the lemma just above it in `NNG.lean`; for a world's first level that is the last lemma of the world before it in the file.

**`index.yaml`:** added on `main`, each notebook `by: nathan-and-claude` and `draft` until he starts it. A notebook listed as `in-progress` or `complete` is shown as saved, so his proofs will be public, as his code is in the other subjects.

`zero-to-qed/` is a plain Lean project, not a notebook, and is left out of `index.yaml` on purpose.

The Lean row of the table in `docs/decks.md` was updated Dec 18.

### Cards

`lean/cards01.json` held both worlds' cards. It is now two files, one per notebook: `cards01.json` (the 12 Tutorial World cards) and `cards02.json` (the 13 Addition World cards). Every card carries `nb::lean/01` or `nb::lean/02` beside its `src::nng::<world>` tag, as the other families' cards carry their notebook. All 25 reference answers still pass a dry run of the adder. Nothing about a card's content changed.

Anki was not written to. `uv run tools/tag_lean_notebooks.py` is a dry run, and on Dec 8 it found 25 Lean notes, none naming a notebook: 12 would get `nb::lean/01` (1 never shown) and 13 would get `nb::lean/02` (5 never shown). `--write` adds that one tag to each note and changes nothing else. Nathan wants them tagged; the write waits for the merge.

**What the tag does to the drill: nothing, as the code stands.** An earlier version of this page said six never-shown cards would wait for their notebooks. That was wrong. Read on `main` (Dec 8):

- `tools/card_hold.py` holds a never-shown card until the notebook its `nb::` tag names is finished (`waiting_on`, lines 43 to 49). `finished` (lines 28 to 40) is false when no notebook matches the key, when the notebook has no checked exercises, and when reading it fails; it never raises. A new card with no `nb::` tag is held too ("no notebook").
- That rule is applied through `exec_cards.released` (`tools/exec_cards.py`, lines 162 to 174), which only two kinds call: Tensors (`tools/exec_cards.py`, line 122) and Shaders (`tools/shader_cards.py`, line 216).
- The Lean drill does not call it: `due_lean_cards` (`tools/lean_cards.py`, lines 45 to 49) takes `is:new` cards as Anki gives them. `docs/decks.md`, line 93, lists "the hold in the cell drill for DSA, ML and Lean cards" under "Not built yet".
- `tools/card_load.py` does not read `nb::` tags. `tools/tracker.py` on `main` asks Anki for every `nb::` tag (line 265) and counts by key; a key with no notebook is never looked up.

So the tags can be written before or after the merge with no effect on which cards are shown and no error. They matter once the hold is built for Lean: then a never-shown card waits until `lean/01` or `lean/02` is finished, and on a checkout without those notebooks it would wait forever. That is the reason to merge first.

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
Needs: a prelude file of its own (`use` is built now). What it cannot do in this form is tell reduction from equality: "this term has no normal form" is not sayable with `=`. That part belongs to the Lean file he already has (`CombinatorCalculusPlayground`, where terms are data and a step is a relation), and would be a seventh notebook of a different kind, needing item 6's "define it" exercises.

**3. Algebra from axioms: groups, then rings and Boolean algebras.** Rewriting puzzles of exactly the game's kind, on a subject where the game stops.
Atoms: a group given by three equations; each standard consequence as one exercise (the other-sided identity and inverse, cancellation, uniqueness of the identity and of inverses, the inverse of a product, of an inverse); then the same for a ring (`0 * a = 0`, signs); then a Boolean algebra, where the laws of bitwit's boolean logic become things proved.
Size: 4 to 5 notebooks. Covers the start of bitwit's abstract algebra and algebraic foundations.
Needs: nothing new but a prelude file. It can be started before the game's last four worlds.

**4. Past the game on its own numbers: even and odd, divisibility, strong induction, primes.** These are the worlds NNG4 lists as unfinished. Building them is going "well past" the game on its home ground.
Atoms: `∃` in a definition (`even n` means there is a `k` with `n = k + k`); divisibility and its order-like laws; strong induction as a second induction principle; a prime as a statement about divisors.
Size: 4 notebooks. Covers the start of bitwit's number theory.
Needs: nothing new. `cases`, `use` and `have` are built.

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
- **Limits, differential calculus, trigonometry.** Real analysis in Lean is steep (the Real Analysis game is 139 levels), and MathAcademy already covers the calculus. Revisited Dec 18: real analysis is back as the destination, by Tao's route (*Analysis I* with his Lean companion), after the logic and algebra series and alongside MathAcademy's calculus. MathAcademy covers calculus, not the proofs of why it works.
- **Distributed systems, concurrency.** They want a model checker, which is a different tool from either kind of notebook.

### If only one is started

Order decided Dec 18: logic (series 1), then algebra (series 3, moved ahead of combinators), then past the game (series 4), then Tao's *Analysis I* with his Lean companion. Combinators, sets and Curry–Howard come after.

**Tao's *Analysis I*.** Needs: a decision on its form, before it is scheduled. His Lean companion is a Lake project of its own, pinned to its own Lean and Mathlib, which this checker does not share (it runs Lean 4.36.0 and the Mathlib NNG4 pins); its versions were not checked here. Either it is worked as a side project, like `lean/zero-to-qed/`, in its own checkout, with no notebooks and no cards; or chosen sections become checked notebooks, which needs a second Mathlib at the companion's versions, a prelude cut from its files, and a checker that does not hold him to the game's tactic shapes. The first costs nothing to start; the second is weeks of checker work. Recommendation: the first, and notebooks only for the parts where a worked instance before the exercise would help.

Series 1 (logic). It is the most valuable, and with the game finished most of its tactics exist: `intro`, `apply`, `exact`, `cases`, `left`, `right`, `use`, `have`. It still needs `constructor`, `specialize` and `by_contra`, and a prelude with plain statements in place of numbers. Series 2 (combinators) and series 3 (algebra) run on the checker as it is today and need no Mathlib.

## What was run, and what was not

Run on the branch:

- `sh tools/test.sh` and `node ../site/sites/notebooks/scripts/check-content.mjs <worktree>`; the run at the branch's tip is in the report. (Then `lean` had no `index.yaml` and the content check ignored it; it has one now.)
- Every exercise of the nine notebooks is proved in the tests through the notebook's own checks: 91 reference proofs.
- Each notebook was executed top to bottom in a Jupyter kernel; the saved outputs of the worked cells are from those runs. No proof cell holds a proof. Each "Watch out!" that says what Lean will do was tried against Lean, in a worked cell or beside it.
- The adder's dry run on both card files, and the tagger's dry run against Anki (which only read).
- Mathlib: the four tactic files named above, in every check of worlds 05 to 09; one timing of `Mathlib.Data.Set.Basic`.

Found on the way and fixed: `lean_check.prelude_upto` could not cut at the last lemma in the file; a line Lean recovers from (a wrong term given to `exact`) was shown as if it had run; and this page's claim about held cards (see "Cards").

Not run, or not known:

- Nobody has typed a proof into a notebook in JupyterLab by hand. The magics ran in a kernel, not in the browser.
- How the notebooks read on the site: all nine are `draft`, so nothing renders them yet.
- The game itself was never run, so "as in the game" rests on reading its level files: statements, unlocked tactics and imports. Its proofs and hints were not read, so a reference proof here may take another route than the game's.
- `tools/tag_lean_notebooks.py --write` has only been run against a stand-in for Anki, in the tests.
- The teaching text follows the summary of the house rules in `CLAUDE.md`; the full rules are in the private folder and were not read from here.
