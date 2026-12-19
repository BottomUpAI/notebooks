# Decks and tags

Cards are organized by subject, not by source. The old Anki decks stay as they were and aren't used for new cards.

## Decks

```
Boot Camp
├── Systems        (storage, replication, partitioning, consistency, streams, APIs, scaling)
├── Tensors        (one-line tensor and array expressions: einops, torch, NumPy)
├── ML             (math, deep learning, RL, training and evaluation, ML systems; the ML component cards)
├── AI Safety      (alignment, interpretability, evals, multi-agent, governance)
├── Research       (methods, statistics, experiment design, writing)
├── Formal         (Lean, proof)
├── Graphics       (shaders)
├── Math           (identities, rules, tables and exact values: trig through calculus, counting and probability)
└── Interview
    ├── System design
    ├── Coding
    └── Behavioral
```

The kinds of card are named for their subject in every tool and report: **Tensors**, **DSA**, **ML**, **Lean**, **Shaders** (Dec 8, 2026). Whether a kind is answered in one line (Tensors), in several (DSA, ML, Shaders) or either (Lean) belongs to the kind, not to its name. The one-line cards moved from `Boot Camp::ML` to `Boot Camp::Tensors` that day, so `Boot Camp::ML` holds only the ML component cards. The NumPy one-liners from Shaders 1 are Tensors cards that live in `Boot Camp::Graphics`. The NES notebooks' cards (since Dec 18, 2026) are Tensors cards in `Boot Camp::Tensors`: their setups play the run the card names on the emulator (`greenstone`), the notebook's own instance, so a card takes about a second to set up. Three notebooks were reset to blank on Dec 18, 2026 for a second pass, and their cards suspended until each is finished again: *NES 1* (13 cards, `tag:nb::nes/01`), *NES 2* (8, `tag:nb::nes/02`) and *Rust 1* (7, `tag:nb::rust/01`); unsuspend a notebook's cards when it is finished again.

In Anki: `Boot Camp::Systems`, `Boot Camp::Interview::System design`, and so on.

A card goes where Nathan would *need* it. A DDIA fact about leader election goes in Systems; a tradeoff he'd argue out loud in an interview goes in Interview::System design. Add a third-level deck only when one is crowded and Nathan agrees, and record it here.

## Context on every card

Each card's back ends with a small source footer: author, title, venue, year, link, why it was read, and a sentence on what the source is about. A card should still make sense years later. A card drafted from one of these notebooks carries the notebook's path and title (`arrays/01-traversal, *Arrays 1: traversal*, Bottom-Up Labs notebooks`, from `tools/notebook_cards.py`'s `footer`), with the path first so the tools can find the notebook.

## Tags

Use as many as are useful. Every card gets at least `src::` and one `topic::`.

- **Source:** `src::einops::basics`, `src::arena::0.0`, `src::bourke::00`, `src::arena::0.1`, `src::arena::0.2`, `src::mathacademy`, `src::ddia::ch05`, `src::paper::2026-gao-copies`, `src::hellointerview::<slug>`, `src::book::<book>::chNN`, `src::nng::<world>` (the Natural Number Game); a card drafted from a notebook here, `src::notebook::<subject>-<NN>` (`src::notebook::arrays-01`, `src::notebook::shaders-00`, since Dec 18, 2026), beside its `nb::<subject>/<NN>`; the DSA exercise cards keep `src::notebook-exercise`
- **Topic:** `topic::<kebab-case>`, several where they fit. Reuse ones listed below before inventing new ones.
- **How it got here:** `how::asked-answer`, `how::fought-for`, `how::requested`
- **Use:** `use::interview`, `use::research`

### Topics in use

(Add each new topic tag here the first time it's used.)

- `topic::tai`, `topic::alignment-definitions`, `topic::multi-agent`, `topic::inner-outer-alignment`, `topic::evals`, `topic::spec-gaming`, `topic::data-filtering`, `topic::rlhf`, `topic::scalable-oversight`, `topic::governance`, `topic::misalignment`, `topic::situational-awareness`, `topic::einops`, `topic::torch`, `topic::interpretability`, `topic::arrays`, `topic::indexing`, `topic::tensor-creation`, `topic::linear-algebra`, `topic::debugging`, `topic::devices`, `topic::linear-layer`, `topic::loss`, `topic::convolution`, `topic::pooling`, `topic::batch-norm`, `topic::modules`, `topic::learning`, `topic::ideonomy`, `topic::lean`, `topic::proof`, `topic::shaders`, `topic::nes`

## Exec cards (`exec-python-v1`)

A note type for programming cards that the exec-cards drill notebook can run and check. Created 2026-11-05. Use it for one-liners with a single right *value* (einops patterns, tensor idioms, NumPy-100), and tag every one `exec::python`. **Since 2026-11-07 every card is checked:** Nathan finds Anki worth it only when his answer is actually checked, so regular and cloze cards are out. Cards are code cards (here), cell cards, Lean cards and shader cards (below). The drill compares values, not text, so spacing, quote style, other axis names and other methods all pass; set `Compare` to `allclose` whenever the math can be done another way in floats.

| Field | What goes in it | Shown in Anki? |
|---|---|---|
| `Front` | The question, including the input's name and shape, e.g. `img: c h w. Max-pool 2×2.` Written in the small Markdown of `tools/card_markup.py` (`` `code` ``, `**bold**`, `*italic*`, `$math$`), stored as the HTML its `to_html` makes; the notebook drill renders it, the terminal shows it plain. `Notes` is written the same way. Everything that is code goes in code font, wherever it sits in the sentence: declarations (`` `m: (4, 3)` ``), bare shapes (`` `(4,)` ``), ranges (`` `[0, 3)` ``), literal values (`` `[0, 1, 2]` ``, `` `True` ``, `` `int64` ``), expressions, and the names of functions, variables, indices and axes (`` `gather` ``, row `` `i` ``). Library names (torch, einops, NumPy), plain numbers and math written as math (2×2, vᵀa) stay as prose, and so does a function's name used as an ordinary verb ("gather, then squeeze the 1 away"). Use emphasis sparingly: bold for the one thing asked for, italic for the word that changes the meaning. | Front |
| `Setup` | Self-contained Python that builds the inputs the question names, imports included, e.g. `import numpy as np` / `from einops import rearrange, reduce, repeat, einsum` / `img = np.arange(3*4*5).reshape(3, 4, 5)`. Use small shapes with distinct sizes (so a swapped axis can't pass by accident) and `np.arange` values, so every element is distinct and the plots on a miss show a gradient where you can see where things went (a float arange for `mean`). For einsum, seeded random integers so exact equality works. | No (the notebook runs it) |
| `Answer` | The reference as a single expression, e.g. `reduce(img, "c (h 2) (w 2) -> c h w", "max")`. | Back, as code |
| `Compare` | How to check your value against the reference: empty means exact equality (`array_equal`, or `==` for non-arrays) of the same sort of value: a tensor (on the same device), a NumPy array, a number, a tuple or a list, item by item inside tuples and lists, so handing back a card's input unchanged doesn't pass a card that asks to convert it (Dec 18, 2026); modules compare by type, train/eval mode and parameters. `allclose` for floats from different arithmetic (numbers only, any sort); `shape` when only the shape matters; `dtype` for exact equality of the same sort plus the same dtype (float32 against float64), when the dtype is the point; `unpack` for a `a, b, c = ___` card, where anything that unpacks into the same items passes. A card's answer must match itself run on fresh inputs, so a random setup is seeded (`add_code_cards` checks). | No |
| `Notes` | Optional: the one-line why (e.g. "outer name tiles, inner name stretches"). | Back |
| `Source` | The source footer, as on every card. | Back |
| `Variants` | Optional JSON list of rewordings, each `{front, setup, answer, alts, compare}` with its own inputs and its own answer. Each review shows the card or one of its variants, chosen at random, so it can't be answered from one memorized string. Whichever is shown, the stored card is the one Anki grades, and `Notes` stays the stored card's. `i`, `= expr`, the pictures on a miss and the reference all use the variant shown. A field that isn't valid gets one warning line and the card is drilled without variants; a variant whose setup or answer doesn't run is skipped like any broken card. | No |

**Adding.** Claude drafts `<subject>/cardsNN.json` from a finished notebook: a list of `{front, setup, answer, alts, compare, notes, nb}`, plus optional `tags`, `source` and `variants`. `nb` is the notebook that introduces the card (`tensors/01`). `alts` are other right answers; they are checked when the card is added and not stored, since the drill compares values. Check with `uv run tools/add_code_cards.py <file> --dry-run`, which prints a line per card and touches nothing; when it passes, run it without `--dry-run` (no approval step since Dec 10, 2026; he says so when a card is off, and it is reworded, split or dropped then). It refuses the whole file if any card has no `nb`, if any setup and answer (the card's or a variant's) doesn't run, or if any alt doesn't give its answer's value under that card's `Compare` (the drill's own comparison). Each note is tagged `exec::python` and `nb::<nb>` plus the draft's `tags`; `Front` and `Notes` go through `card_markup.to_html`, and the code fields are HTML-escaped. The deck is `Boot Camp::ML`, where every code card lives (`--deck` to change it). A card whose `Front` is already in the deck is skipped, so a file can be run again. `tests/test_add_code_cards.py` runs the same validation over every code-card `cardsNN.json` beside a subject's notebooks, so a bad draft fails the suite.

To drill them: `tools/drill.ipynb` (with plots on a miss), or `uv run tools/exec_cards.py` in a terminal. How every kind is drilled, and the rules they share, are in [The drill](#the-drill) below. Right first try → Good, right after any miss → Again, typing slips included (his call, Dec 18), `?` → Again. `??` → Again, plus an explanation from Claude (`tools/explainer.py`, Sonnet by default, `EXPLAIN_MODEL` to change) of the card, its answer, and your last attempt. Since Dec 5 it is no longer "for a five-year-old": it unpacks the question in full, introduces any function the answer uses that you may not have met, and explains with what you already know (C and memory, SQL, systems). Then the screen clears and you answer from memory; each miss gets a follow-up explanation aimed at what's still off, until you get it right once. `:skip` moves on; the grade is Again either way. The drill evaluates `Setup`, then your expression and `Answer` in the same namespace, and compares the two. On a miss, it lists the shape and dtype at each step of what you typed (`tools/tensor_view.py`), so a wrong shape that a later `.mean()` hides is still on the screen; if your expression raised, it lists the steps that ran first. In the notebook those steps are also drawn as grids with the numbers in the cells (a vector as a row, an `(n, 1)` as a column, three dimensions as slices along the first axis), followed by the target; an image-shaped result is still shown beside the target as images. Your steps only: the answer's steps appear after `?`. Typing `i` at a card's prompt shows the inputs `Setup` built, as shapes and values (grids in the notebook); it is free, and nothing is checked or graded. `= expr` is scratch: it runs any expression on the card's inputs and shows its steps the same way, without saying whether it matches the answer, and it isn't an attempt. Anki's editor stores fields as HTML, so the notebook should unescape entities (`&gt;` → `>`) and turn `<br>` and `<div>` back into newlines before running anything.

## Every card has a notebook

**Standard, set Dec 5, 2026. Draft: Nathan approves or rewords each rule.** It came out of two days of cards that asked for things he had never been shown (`.chunk()`, the `nn.Linear` init bound). A notebook introduces an idea and takes the first test; cards build it over time. A card is never the first place he meets something.

1. **Notebook first.** Every idea, function and pattern a card requires has been introduced by an exercise in a notebook he has finished.
2. **The link is a tag.** Every card carries `nb::<subject folder>/<NN>`, the same key the tracker uses (for example `nb::cnns/01`). Exercise names never change (`tools/lesson.py`), so the link doesn't rot.
3. **Cards are drafted from finished notebooks,** as `cardsNN*.json` beside the notebook, and added with the adder tools as soon as the dry run passes. Finishing the notebook is the trigger: the session that sees it finished drafts and adds the cards without being asked (his call, Dec 10, 2026: no approval step; he rewords, splits or drops a card when he meets one that is off). Nothing is written straight to Anki. An edit to a card file that is already in Anki reaches its note through `uv run tools/push_card_edits.py <cards.json> ... --dry-run`, then without: it changes only the fields that changed since the last commit, and only where Anki still holds the old text (an edit made in Anki wins); a card dropped from its file is suspended, never deleted, and review history is never touched. Cards pair by reference, then front, then `ex` name, never by position; an old and a new card left over are reported, not guessed at (Dec 18, 2026). Each changed card's reference runs against its tests first, and a failing one isn't pushed. A suspended note whose card is back in its file is reported (`--unsuspend` brings it back). Lean card files work too. An edit already committed (the auto-commit job is quick) goes through `--reconcile`, which finds each card's note by its current front, `ex::` tag or reference and writes a field only where Anki holds a value the file itself had at some commit, so his own Anki edits are kept. "Card this" for something with no notebook is a request for a notebook rung, and the card follows it.
4. **A new card waits for its notebook** (`tools/card_hold.py`). The drill offers a card for the first time only when the notebook its tag names is finished; a new card with no tag waits until it has one. Cards already in review are never held.
5. **The tracker reports both directions:** a finished notebook that owes cards (`owed`, today) and a card with no notebook (`orphan`, to add).
6. **A new subject arrives as a notebook family** reporting through `tools/lesson.py`, with its card kind plugged into `tools/drill_core.py`. No cards before its first notebook.
7. **No exceptions.** Prose cards and design cards were removed on Dec 5, 2026 (their wording is kept in `archive/prose-cards-removed-2026-12-05.md` in the private boot-camp folder), and none are added until there is a design that gives them a notebook.

8. **Clear over short (his call, Dec 16, 2026).** These aren't classic flash cards, with a bare cue on the front and a bare fact on the back: a card is read, worked out and answered by running code, so its prompt values clarity and specificity over brevity. In concise, friendly, unambiguous sentences, a front says what is given, what to produce, any constraint (what not to use, the form of the answer) and, where it helps, the point of the card ("this takes the long way round to something simple; write it the short way"). The notes open with why the answer is what it is, and only then the side lesson (why the original was roundabout, where else the fact turns up). What stays for him to work out is the problem itself, such as which axis the words mean or which move to make (Dec 4); never what is being asked.

9. **What, never how (his call, Dec 16, 2026).** A front says what to compute and the limits that change the problem (in place, a new list, no `sort`, no division, "by calling `rotate_one`" when using the helper *is* the exercise). It never says how to write it: no "range line first", "first, one comment line for each thing you keep", "with a `while` loop" or "with three reversals". Solving it another correct way shows he understands it. The test for a judgment call: if he passed the tests some other way, would he have skipped what the card is for? Coaching lives in the notebook, in an exercise's `how` field (its own **How:** cell above the `%%try` cell), which the card generator never reads. `tests/test_card_fronts.py` fails any front or exercise prompt that coaches, and any card front that names a method outside a closing `Approach:` sentence ("preallocated", "walking in from both ends", "with three reversals", `Let h = ...`). **One exception (his call, Dec 17, 2026): two approaches to one problem.** When a problem has more than one good approach, each with its own tradeoffs or complexity, and the cards drill more than one of them, every such card names its approach in a closing sentence, `Approach: ...` (`zip(temps, temps[1:])` against indexes from 1; one index with its partner at `n - 1 - i` against `lo` and `hi` moving inward). Both cards of the pair name theirs; otherwise the first card accepts either and the pair drills one approach twice. A re-ask with the *same* approach is a duplicate and gets no card (`SKIP` in `tools/exercise_cards.py`; `tools/card_duplicates.py` finds cards that behave the same). The approach isn't checked: the tests see only what the code does.

**Where things stand (audit of the 526 notes in `Boot Camp`, Dec 5):**

| Cards | Notes | Unseen | Conforms? | Why not, and the fix |
|---|---|---|---|---|
| DSA | 235 | 134 | Yes | Drafted from the `arrays` notebooks, section by section. |
| Code, ARENA 0.2 set | 38 | 32 | 31 now linked | Written straight to cards on Nov 18, before the atom notebooks existed. Linked Dec 5: 11 to `cnns/01` (finished), 12 to `02`, 8 to `03`. Seven have no exercise behind them and wait for a rung: `zeros_like`, moving a tensor to a device, the ln 10 starting loss, entropy, cross-entropy and KL between two distributions, a model's device. |
| Code, ARENA 0.0 | 98 | 0 | No | Drafted from ARENA's einops, einsum and indexing exercises, in a working copy that was deleted Dec 5. Fix: a tensor-basics notebook family that covers them. |
| Code, ARENA 0.1 | 44 | 0 | No | Same, from Ray Tracing. Fix: the 0.1 preparation notebooks (the first capstone) cover them. |
| Code, Bourke 00 | 59 | 0 | No | From a hand-copied tutorial notebook (`arena-preparation/pytorch-fundamentals`), which has no checked exercises. Fix: a notebook with checks over the same ground. |
| Code, einops basics | 8 | 0 | No | Same, from `arena-preparation/einops-basics`. |
| Code, MathAcademy | 14 | 0 | No | Written from lesson topics, with no notebook. Fix: one small notebook. |
| Lean | 25 | 16 | Yes, since Dec 8 | From Natural Number Game worlds. Lean lesson notebooks were built (`lean/01` to `09`, see [`lean-notebooks.md`](lean-notebooks.md)), and the cards carry `nb::lean/01` and `nb::lean/02`. |
| Prose | 5 | 4 | Removed Dec 5 | Removed from Anki with their code. |

All 230 seen code cards outside the 0.2 set stay in review as they are. The notebooks that go back and cover them should be quick, since the cards have taught the pieces; finishing each one is what lets its cards be linked.

**Built Dec 18, 2026:** the hold for DSA and ML cell cards (`cell_cards.released_by_notebook`, through `exec_cards.hold`): new cards still come a notebook at a time, oldest first, but only from notebooks that are finished as they are saved now. A DSA notebook counts the tracker's DSA way (`dsa_coverage`: every `%%try` cell shows ✅), so one reset to blank for the second pass holds its cards until it is done again; cards already seen are not held. `unseen()` and the card-load report say which cards wait on which notebook. Suspended new cards are never offered.

**Built Dec 18, 2026:** the hold for Lean cards (`lean_cards.due_lean_cards`, through `exec_cards.released`), and every kind's new-card query and not-yet-seen count leave suspended cards out (`exec_cards.new_ids`). A rustc that runs out of time, or isn't there, leaves a Rust card due instead of grading it.

**Not built yet:** the tracker's `orphan` line; the cell and Lean adders (`tools/add_cell_cards.py`, `tools/add_lean_cards.py`) refusing a card with no `nb::` tag. The code-card adder (`tools/add_code_cards.py`) does refuse one.

## Which notebook next, and when its cards come (`tools/schedule.py`)

His calls, Dec 18, 2026, kept in one module that the drill's hold (`tools/card_hold.py`), `tools/card_load.py`, the today page's cards table (`tools/notebook_cards.py` through `tools/today.py`), `tools/tracker.py` and the boot-camp standup all read.

1. **Unlock by series.** Within a subject, notebook N+1 is unlocked only when every notebook before it has settled: finished, every card shown, and at least 80% of them settled (interval of 7 days or more, card_load's line). A finished notebook with no cards counts as settled. Standup schedules only unlocked notebooks; `uv run tools/schedule.py` ends with a `Locked:` line of the paths it must not put in a day file.
2. **Cards right after their notebook**, within the WIP limit, oldest series first: the hold and the limit above, unchanged.
3. **Stale redo.** A finished notebook whose cards haven't started 21 days after its latest pass was finished is *redo first*: its new cards are held (`card_hold.released`) until a second pass from blank is finished. A second pass is recorded as `reset: <date>` on the notebook's entry in its `index.yaml` when it is blanked; once it is finished again, its latest pass is its last commit (never before the reset).
4. **No new notebook in a series while its finished notebooks have cards not yet shown:** part of rule 1, since all shown is part of settled.
5. **The unlock view** replaced the LATE alarm: card_load ends with one line per series ("Shaders 3 unlocks when Shaders 1–2 settle (1 of 30 settled).", "Rays 1 is next.", "Rust 1: redo first, from blank."), and the today page shows the same lines under its cards table, whose Status column says where each notebook stands: settling (n of m settled), settled, next in, redo first, locked or no cards. The table shows every count, zeros included.

Suspended cards are left out of every count: the drill never shows them.

## The drill

One engine runs every checked card (design: `docs/superpowers/specs/2026-11-30-one-drill-engine-design.md` in the private boot-camp folder). `tools/drill_core.py` holds the rules of a review; each kind of card is a small plug-in beside its cards; and there are two ways to answer, which share those rules.

**The daily drill is one notebook, `tools/drill.ipynb`** (since Dec 5, 2026): every kind that is due, shuffled together, answered in one `%%submit` cell. `start(new={"tensors": 3, "lean": 2, "dsa": 3, "ml": 0, "shader": 2}, kinds=ALL, mix=True)`. Due cards always come up; `new` sets only how many new cards each kind adds, and standup sets it. `new` is the day's total, not "this many more" (Dec 18, 2026): the cards of a kind first shown today (Anki's `introduced:1`, which follows Anki's 4am rollover) are taken off, so starting the drill again brings only due cards and whatever of the number is left ("DSA: no new to come today (5 of 5 already shown)"). **Work-in-progress limit (his call, Dec 18, 2026):** a kind gets new cards only while it has fewer than its limit of unsettled cards (shown, not suspended, interval under 7 days, card_load's young/settled line). The limit is 15 for every kind; change one in `LIMITS` in `tools/wip.py`, which the drill (`drill_core.wip_cap`, in both front ends), `tools/card_load.py` (its `wip` column, the suggestion and the `Room under the WIP limit` line) and the boot-camp standup all read. So a kind's new cards today are min(the number asked − shown today, limit − unsettled), never below 0, and the drill prints one line for each kind whose number was cut, saying how many are still to come and why ("DSA: no new to come today (4 of 5 already shown; 35 still settling, limit 15)"). The hold comes first: only released cards are ever counted as available. A pass on any kind shows the reference and then the next card (since Dec 5, 2026); the passed card's grade is held until the next thing he does, so `lower()` still reaches it, and its time stops at the pass. Starting the drill again (`start()` or `start_today()`) first sends what the session it replaces still owes: the held grade and an Again owed after a give-up (Dec 18, 2026; a rerun used to drop them). On one-line code cards `i` and `= expr` work in the cell. After each grade the drill brings today's day file up to date (`tools/card_ticks.py`): each kind's line under `Anki review` (`  - [ ] Tensors: 15 + 3`; Tensors are the one-line code cards) gets how many different cards were done and is ticked when the plan is met or the drill runs out of that kind.

**Which Anki.** Every tool reaches AnkiConnect through `tools/anki_connect.py` (since Dec 18, 2026). The primary is an always-on headless Anki that syncs with AnkiWeb, named by `ANKI_URL` with its key in `ANKI_API_KEY`; if it doesn't answer, this machine's Anki (`localhost:8765`, no key). (`ANKI_FALLBACK_URL` instead puts a remote Anki after this machine's.) The settings live in the private folder's `.env`, never here. A quick read-only `version` call picks one; a timed-out request is reported, never resent elsewhere, so a grade can't count twice. A drill session is pinned to the Anki it started on (Dec 18, 2026): `start()`, `start_today()` and the terminal drill choose once (`anki_connect.pin()`, whose probe waits 15 s so an AnkiWeb sync on the primary doesn't send it elsewhere), and every request of that session goes there, with no switch back after the minute's recheck and no fallback; if that Anki stops answering, grades say "not recorded" until the drill is started again. Note-type changes are made on the primary only.

| Kind | Cards | Input box | Cells |
|---|---|---|---|
| `tensors` (the older name `code` still works) | one-line Python (`exec-python-v1`), deck `Boot Camp::Tensors` | the terminal | `tools/drill.ipynb` |
| `lean` | Natural Number Game (`exec-lean-v1`) | the terminal | `tools/drill.ipynb` |
| `dsa` | multi-line code (`exec-cell-v1`) | | `tools/drill.ipynb` |
| `ml` | the same note type, deck `Boot Camp::ML` | | `tools/drill.ipynb` |
| `shader` | WGSL shaders: the same note type, tag `exec::wgsl`, deck `Boot Camp::Graphics` | | `tools/drill.ipynb` |

- **Input box:** `drill(new=5, kinds=["tensors", "lean"])` in a notebook, or `uv run tools/exec_cards.py --new 5` in a terminal. A grade is sent as soon as it is decided. `?` gives up, `??` explains, `s` skips, `q` quits; on code cards `i` shows the inputs and `= expr` tries an expression without answering.
- **Cells:** `start(new=5)`, `start(deck=ML_DECK)` or `start(kinds=["lean"])`, then a `%%submit` cell per answer. `give_up()`, `eli5()`, `lower()`, `skip()`, `next_card()`. A pass moves on by itself; `next_card()` is for leaving a card without passing it.
- **New cards:** `new=5` means up to five of each kind in that drill. `new={"tensors": 5, "lean": 2}` (terminal: `--new lean=2,tensors=5`) sets them separately.

The rules, the same everywhere:

- A machine-checked card (`code`, `lean`, `dsa`, `ml`, `shader`): right first try → Good, right after a miss → Again, gave up → Again. Since Dec 18 a typing slip (code that didn't parse, a wrong name, a shader that didn't compile) is Again like any other miss (his call: "kein Mitleid für SyntaxError"); slips are still counted apart in the card-load report. After `?` or `give_up()` a passing answer is owed before the card moves on, unless the check can't finish or he quits. After `??` or `eli5()` nothing is owed; he relearns it from memory.
- Explaining before a grade is Again; after a grade it only explains.
- Skipping leaves the card due and logs nothing. It is refused once the card has a grade. In the input box, `s`, `?` and `:commands` are commands at a card's first prompt; while retyping an answer ("Now type it", or from memory after `??`) they are checked as answers.
- A check that couldn't finish (Lean timed out) leaves the card due.
- A `%%submit` with nothing but blank and comment lines (the prefilled cell run again) is no answer: "Nothing to check yet", no miss, and a held grade stays held (Dec 18, 2026).
- A grade reaches Anki once (Dec 18, 2026). Drill requests time out after 30 s; a timed-out grade is never resent, and he is told it may have arrived. Stop pressed while a grade is on its way leaves the review knowing when the send began, and the next send first asks Anki (`getReviewsOfCards`) whether a review of that card has landed since: if so it is counted and not sent again, and if Anki can't say, it is not resent and he is asked to check the card. `answerCards` answering `False` (the card isn't in that collection) is "not recorded", never a grade. Logging and ticking after a grade can't make it look unsent.
- A learning card comes up only once its step has actually come (Dec 18, 2026): Anki's `is:due` also matches cards due within its 20-minute learn-ahead, which let a rerun graduate a card at its 10-minute step with a second pass, so every kind fetches due cards through `exec_cards.due_now`. Each card is asked about again just before it is shown, and one graded elsewhere since the queue was built, or not yet due, stays for a later drill.

**Adding a kind:** subclass `Kind` in a module beside its cards, add its key to `KEYS` and `REGISTRY` in `tools/drill_core.py` and to `ALL` in `tools/cell_cards.py`, and add its rule to `KIND_RULES` in `tools/explainer.py`. A kind with its own line in the day file and its own row in the load report also goes in `SHOWN_AS` (`tools/drill_core.py`), `LABEL` and `LINE` (`tools/card_ticks.py`), `CARD` (`tools/today.py`) and `KINDS`, `KIND_DECK` and `LOG_KIND` (`tools/card_load.py`). `tools/shader_cards.py` (Dec 7) is the smallest whole example. **Adding a way to answer:** anything that can hand a string to a `Review` is a front end; it holds no rules.

## Cell cards (`exec-cell-v1`)

Multi-line code cards for DSA, drilled in Jupyter cells (`tools/drill.ipynb`), never in the input box. Created 2026-11-07 (design: `docs/superpowers/specs/2026-11-07-dsa-atom-notebooks-design.md` in the private boot-camp folder). Deck `Boot Camp::Interview::Coding`; tag every one `exec::cell`, plus a `topic::` and `src::`. Cards come from a finished atom notebook in `arrays/`: they test the atoms, they don't teach them.

**ML component cards (Nov 24)** use the same note type and tag in deck `Boot Camp::ML`, with `src::arena::<section>`: combinations, functions, methods and classes from the atom notebooks in `cnns/` and `optimization/`. Add them with `uv run tools/add_cell_cards.py <file> --deck "Boot Camp::ML"` and drill them in `tools/drill.ipynb` (the `ml` kind). The `dsa` kind selects by deck and never shows them.

**A notebook's component cards are a ladder (his call, Dec 10, 2026, after the first one he met asked for a whole class).** The file is in the order the cards are shown, and each card adds one or two small ingredients to the ones before it. One-line ingredients first, as one-line cards in `cardsNN-lines.json` (the Tensors kind) where none exists yet; then small functions that wrap them; then a class in three steps: `__init__` alone ("no `forward` yet"), `forward` alone (written as a plain function `forward(self, x)`, which the tests attach to a class whose `__init__` the setup supplies), then the whole class; then functions that call the earlier pieces, which the setup supplies and the front names as given; the assembly last. A card that needs a new idea and a new piece of syntax at once is two cards. `cnns/cards01.json` is the model: 25 steps for 19 exercises. Every ML card's setup imports the same names, so an answer never has to: `math`, `np`, `torch` and its alias `t`, `nn` and `F`.

| Field | What goes in it | Shown in Anki? |
|---|---|---|
| `Front` | The task or problem statement, usually with the function signature to write. | Front |
| `Setup` | Python that builds the inputs the tests use. | No |
| `Solution` | The loop form (the atom), then a Pythonic form under `# Pythonic` where a clean one exists. In the JSON these are `solution` and an optional `pythonic`; the adder checks both against the tests. | Back |
| `Tests` | Assert statements. Blank lines separate test cases, and each case runs in a fresh namespace (setup, then the answer, then the case), so in-place mutation can't leak between cases. For unordered results, compare `sorted(...)`. | No |
| `Notes` | Optional: the one-line why, or the idiom to notice. | Back |
| `Source` | The source footer. | Back |
| `Variants` | Optional JSON list of rewordings, each `{front, setup, tests}`. Each review shows the card or one of its variants, so it can't be answered from one memorised string. The reference must pass every variant's tests. | No |

New cards come one notebook at a time, the earliest notebook first (`cell_cards.new_by_notebook`), so a notebook's cards arrive together; `unseen()` in a cell lists what is waiting and in what order. To drill them: `start()`, then write each answer in a `%%submit` cell; a pass shows the reference and the next card. Passing on the first submit is Good, passing after any miss is Again (typing slips included, since Dec 18), and `give_up()` is Again. `eli5()` is `give_up()` plus a plain-language explanation from Claude of the card and its reference (contracts and meaning lines, never traces); then hide it with the button and resubmit from memory; each failed resubmit gets a follow-up explanation until one passes. Straight after a pass, `eli5()` explains the card just passed and its grade stands. `lower()` drops a grade one step (for example, it worked but wasn't idiomatic), and straight after a pass it reaches the card just passed; there's no way to raise one. A passed card's grade reaches Anki with the next submit, `give_up()`, `skip()`, `next_card()` or `finish()`. To add cards: draft `<subject>/cardsNN.json` (a list of `{front, setup, solution, tests, notes, source, tags}`, plus optional `pythonic`, `variants` and `ex`, the stable name of the exercise the card comes from), run `uv run tools/add_cell_cards.py <file> --dry-run`, then the same without `--dry-run`. It refuses the whole file if any reference fails its own tests, and it HTML-escapes the fields so `<` and `&` survive. A draft's optional `rating` (the difficulty scale in `tools/scale.py`; see "Ratings" in `docs/dsa.md`) becomes the tag `rating::N`, which the drill shows above the question. **Where a card came from (Dec 17, 2026, his ask):** under each question the drill links to the card's notebook (its `nb::` tag, else its Source), opened at the exercise when the note has an `ex::<name>` tag: a DSA notebook's prompt cell, or the heading of a lesson notebook's section (`tools/card_links.py`). `ex` in a card file becomes that tag when the card is added, and `uv run python tools/dsa_spec.py push <cards.json>` puts it on notes already in Anki. Generated DSA cards carry it from their exercise; hand-written cards should name the exercise they build on when there is one. **The reference after a pass** sits under a disclosure triangle, closed after a first-try pass and open after a miss (his ask, Dec 17). `uv run tools/tag_ratings.py arrays/cards*.json [--dry-run]` tags cards that were added before they were rated, or re-tags one whose rating changed in its file. `uv run tools/ratings.py` compares the ratings with the review history and prints; it saves nothing here.

## Rust cards (`exec-cell-v1`, tag `exec::rust`)

Added Dec 15, 2026, with Rust 1. Deck `Boot Camp::Rust`; the cell cards' note type with the tag `exec::rust`, as the shader cards do. Every answer is checked by `rustc` (edition 2024, standard library only) through `tools/rust_checks.py`, the same rules the Rust notebooks' `%%rust N` cells use. The Tests field is text with one header line per part: `// pass` callers (the body of a `fn main()` put after the answer; it must compile and run without a panic), `// fail: why` callers (must be rejected; this is how a signature that is too loose is caught), or `// stdout` for a whole program and what it must print, plus optional `// keep:` and `// forbid:` lines. No card asks what a program prints or which error rustc gives. A miss that is only a parse error or a name typed wrong (E0425, E0433, E0412, E0423, E0432) is a typing slip; a borrow or lifetime error is a real miss. Add with `uv run tools/add_rust_cards.py rust/cardsNN.json --dry-run`, then without; it refuses the file if any reference or variant fails its own checks. Drilled as the `rust` kind (`"rust"` in `start(new={...})`).

## Math cards (`exec-cell-v1`, tag `exec::math`)

Added Dec 16, 2026, with Math 1. Identities, rules, tables and exact values, from trigonometry through single-variable calculus, plus counting and probability and a few linear algebra identities: facts to remember, never problems to work. Every answer is one expression typed in plain math notation (`2sin(x)cos(x)`, `ln|x|`, `sqrt(2)/2`) and checked by SymPy through `tools/math_check.py`, the module the math notebooks' checks use. After each answer the drill shows what it read, so `1/2x` shows as `x/2`; a misreading is a miss, and only an answer that doesn't parse or an unknown name is a typing slip. Deck `Boot Camp::Math`; the cell cards' note type with the tag `exec::math`, plus `nb::math/NN`.

| Field | What goes in it |
|---|---|
| `Front` | The question, with its symbols and the form it wants where there's any doubt ("exact", "in terms of cos only"). |
| `Solution` | The reference expression, in the notation he types. |
| `Tests` | The spec, as JSON (`math_check.Spec`): the check (`value`, `identity`, `antiderivative`, `rule`, `matrix`, `interval`), the question's own expression as `ask`, and any form rules. |
| `Notes` | One line: the reason for the fact (sec′ = sec·tan because sec = 1/cos). |
| `Variants` | Optional JSON list of `{front, solution, tests}`, or `{"family": "<name>"}` for a generated table card (`tools/math_families.py`), which shows a fresh instance at each review. |

**Adding.** Claude drafts `math/cardsNN.json` from a finished notebook (a list of `{front, solution, tests, notes, source, tags, nb}` plus optional `rating`, `variants` or `family`). Check with `uv run tools/add_math_cards.py math/cardsNN.json --dry-run`, then run it without `--dry-run`. It refuses the whole file if any reference or variant fails its own spec. Drilled as the `math` kind (`"math"` in `start(new={...})`). The notation, the checks, the form rules and their messages, and the thirteen sections are in [`math.md`](math.md).

## Lean cards (`exec-lean-v1`)

Each Lean card has a notebook since Dec 8, 2026: the Natural Number Game is nine notebooks, `lean/01-tutorial-world.ipynb` to `lean/09-advanced-multiplication-world.ipynb` (design and credits in [`lean-notebooks.md`](lean-notebooks.md)), and the cards carry `nb::lean/01` and `nb::lean/02` (`tools/tag_lean_notebooks.py`). The Lean drill holds a new card until its notebook is finished (since Dec 18, 2026).

Cards for the [Natural Number Game](https://adam.math.hhu.de/#/g/leanprover-community/nng4), added 2026-11-30 (design: `docs/superpowers/specs/2026-11-28-lean-cards-design.md` in the private boot-camp folder). The game is where Nathan learns; the cards keep what he has beaten. Every answer is run through `lean` (`tools/lean_check.py`) against `lean/NNG.lean`, a small plain-Lean copy of the game's numbers, lemma names and tactics. Deck `Boot Camp::Formal`; tag every one `exec::lean`, plus `src::nng::<world>`, `topic::lean` and `topic::proof`.

Two kinds, as a ladder:

- **Step.** The card shows a goal as the game shows it, and the goal to reach. He types one tactic. Any tactic that leaves exactly the goals to reach passes.
- **Proof.** The card states a lemma. He types the proof over several lines, ending with a line containing just `.`. It can be built a line at a time, as in the game: lines that all run and leave goals show the proof so far as a transcript ("Runs so far.", then the goal he started from, each of his lines with the goal it left, and "← you are here" on the last), and are neither a miss nor a grade, so he adds the next line and submits again. A line that fails is a miss, shown under the lines that ran before it. The reference, shown after a pass, a give-up or a passing answer that differs from the card's, is laid out the same way: the card's own proof from the starting goal, each line with the goal it left (his request, Dec 12, 2026); without Lean it is the bare answer. Fronts stored before the game's `ℕ` notation say `MyNat`; the drill shows them as `ℕ`, the way Lean prints goals now. In a `%%submit` cell the lines so far stay in the cell; in the input box they are typed again.

Only the game's tactics up to that level are accepted (`rfl`, `rw`, `nth_rewrite`, `repeat`; `induction` from Addition World), and only lemmas up to the card's `After`. Anything else gets "isn't in the game yet". Under each question the drill prints what that card accepts (his request, Dec 10, 2026): a `You have` block with the tactics unlocked so far and the lemma names by world (`lean_check.inventory`), names only.

| Field | What goes in it |
|---|---|
| `Front` | What he sees: the ask ("One tactic.", "Prove zero_add."), the goal as Lean prints it, and for a step the goals to reach. Printed by Lean when the card is added. |
| `Kind` | `step` or `proof`. |
| `Context` | The variables and hypotheses, as binders: `(a b : MyNat) (h : a = b)`. |
| `Goal` | The statement to prove. |
| `Target` | Steps only: a JSON list of the goals the tactic must leave, in order; `[]` when it finishes the goal. |
| `Answer` | A reference tactic or proof. |
| `After` | The last game lemma the answer may use. A proof card for `add_comm` has `succ_add`. |
| `Notes` | One line on what the tactic or lemma means. Never a walkthrough of the proof. |
| `Source` | The source footer, with the world and level. |
| `Variants` | Optional JSON list of other instances (other variable names, another goal for the same step), one shown at random per review. |

**Grading**, as for code cards: right first try → Good, right after any miss → Again (typing slips included, since Dec 18), `?` → Again (it shows the answer and has him type it), `??` → Again plus an explanation. On a miss he sees Lean's message, or "That gives: … The card wants: …" when the tactic ran but landed somewhere else. An unfinished proof is not a miss (since Dec 7): a proof finished without a failed line is Good however many submits it took. A check that takes over 30 seconds leaves the card due. They drill in the terminal's input box (`uv run tools/exec_cards.py`, after the code cards) or in cells (`tools/drill.ipynb`), where a proof gets an editor.

**Adding.** Each new world's cards are drafted after he finishes it, never before. Claude drafts `lean/cardsNN.json` (a list of `{kind, ask, context, goal, target, answer, after, notes, source, tags, variants}`); give every non-trivial card two variants. Check with `uv run tools/add_lean_cards.py <file> --dry-run`; after Nathan approves, run it without `--dry-run`. A draft whose reference answer fails is never added. The note type is created once by `uv run tools/make_lean_model.py`. A new world needs its lemmas (with `-- @lemma` markers, in the game's order) in `lean/NNG.lean` and its tactics in `WORLD_TACTICS` in `tools/lean_check.py` first. Drill them with the others: `uv run tools/exec_cards.py`. They come after the code cards; `--no-lean` skips them. Lean itself comes from [elan](https://github.com/leanprover/elan); if `lean` isn't on the path the drill leaves the cards due and says so.

## Shader cards (`exec::wgsl`)

Cards for the shader notebooks in `shaders/`, added 2026-12-07. He writes WGSL in a `%%submit` cell, as he does in the notebooks: `fn shade(pos: vec2f) -> vec3f`, with `size` and `time` there to read. The check is the notebooks' check: the shader is rendered on the GPU (`shaders/gpu.py`) and the picture is compared with the picture the card's own shader draws, at each size and time the card names. Any shader that draws the same picture passes. Two colors within 1.5/255 are the same color, and one pixel in a thousand may differ, since a hard edge can land a pixel differently.

The cards use the cell cards' note type, `exec-cell-v1`, with the tag `exec::wgsl` and the deck `Boot Camp::Graphics`, so nothing new is needed in Anki. The `dsa` and `ml` kinds select by `exec::cell` and never show them.

| Field | What goes in it |
|---|---|
| `Front` | The task, in words: the shape, its numbers and its colors. A picture of any shape must come out right, so say when something has to be round. |
| `Setup` | WGSL the card gives him, or nothing: a helper such as `inside_circle` when the card is about using it, or the `shade` that calls the helper when the card is about writing it. It is shown under the question and put before his answer and before the reference. |
| `Solution` | The reference shader. |
| `Tests` | The renders to compare, one per line: `height width`, or `height width time`. Give two shapes (`120 200` and `60 40`) wherever the shader should read `size`, and several times wherever it reads `time`. |
| `Notes` | One line: what the function or the idiom does. |
| `Variants` | Optional JSON list of `{front, setup, solution, tests}`: other instances (another radius, center or color), each with its own reference, one shown at random per review. |

**Grading** is the engine's, as for every checked card. A shader that doesn't compile is a miss of the typing-slip sort (logged as `SyntaxError`), and the message gives wgpu's reason with the line and column counted in his own shader, not from the top of what the card gives. A shader that runs and draws another picture gets "N of M pixels differ", and in the notebook his picture is drawn beside the card's. If the GPU can't be reached, the cards are skipped and left due.

**Adding.** Claude drafts `shaders/cardsNN.json` from a finished notebook: a list of `{front, setup, solution, tests, notes, source, tags, nb}` plus optional `rating` and `variants`. Check with `uv run tools/add_shader_cards.py <file> --dry-run`; after Nathan approves, run it without `--dry-run`. It refuses the whole file if a card has no `nb`, if a reference doesn't render, if a reference's picture is all black (a shader that draws nothing would pass), or if a variant draws the card's own picture. A card whose `Front` is already in the deck is skipped. `tests/test_shader_cards.py` runs the same validation over every shader draft in the repository. Shaders 1 is NumPy, so its cards are one-line code cards (`shaders/cards01.json`, added with `tools/add_code_cards.py`).

## Prose cards and design cards (removed)

Prose cards (`prose-v1`, own-words answers graded by Claude) and design cards (`design-v1`, system design beats graded by Claude) were removed on Dec 5, 2026, from Anki and from the drill. Neither had a notebook behind it, so they broke the rule above that every card has a notebook. Their wording is kept in `archive/prose-cards-removed-2026-12-05.md` in the private boot-camp folder. None are added until there is a design that gives them a notebook.
