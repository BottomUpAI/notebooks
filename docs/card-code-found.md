# Card code: found, not fixed

Dec 26, 2026. Line numbers are those of the tree before the refactor (c1d19ba). Each item below was seen while pinning today's behavior for the card-code refactor
(`docs/card-code-design.md`) and is pinned by a characterization test (`tests/test_characterization_*.py`),
mostly with a `PINNED BUG` comment. **None was fixed by the refactor** (the fixes are listed in the next section): each would change a number, a message, a tag or a
log row, and the refactor changes none. Decide each one separately, with its own commit.

## Sorted and fixed (citadel/card-found, Dec 26)

Fixed, each in its own commit with its pinned test changed: the drill's "Done" count (drill item 1); `drill(kinds=["rust"])` (drill item 3, now a plain line); `push_card_edits` on a missing card file (adders, "deleted card file", now refused, nothing sent); the Today page's unlock status when the schedule can't read Anki (counts item 4); its "waiting ... days" lead (item 15); its Cards column by tag (items 3). Everything else below is untidy or not a fault, left as listed. The 115 cards "whose setups don't import" are file copies only: 102 are live in his Anki and he reviews them (see the report).

## The drill (`drill_core`, `exec_cards`, `cell_cards`, the kinds)

- tools/exec_cards.py:854 `_grade` adds to the tally before sending. A grade Anki refuses (answerCards [False]) or that fails to send is still counted: "Done: 2 good" with nothing recorded (notebook and terminal).
- tools/math_cards.py:146, tools/rust_cards.py:123, tools/lean_cards.py:62 (`pick`): `present` sets no `variant` on a variant it shows, so the drill log's `variant` is null for math, rust and lean variants. Code and cell cards record 1, 2, ... Shader would too, but it can't be presented on this machine.
- tools/exec_cards.py:831 `exec_cards.drill(kinds=["rust"])` (or "shader") raises `ValueError: tuple.index(x): x not in tuple`. plan() accepts every kind, only dsa and ml are sent to the notebook, and the sort by INPUT_KINDS crashes.
- tools/cell_cards.py:658 `finish()` after the queue has already run out (which printed the summary) prints "Done: ..." a second time. Minor.
- tools/exec_cards.py:759 vs tools/cell_cards.py:517: an undecided check. The terminal moves to the next card and writes no skip-log row. The notebook keeps the card up, and finish() logs it "abandoned" with its submits.
- tools/exec_cards.py:772: `return xs.reshape(2, 3)` is read as the answer and logged `matched: "answer"`, but "Card's version: ..." is still printed. same_text compares the raw typed text.
- tools/drill_core.py:239: the tries typed after '?' / give_up() (and the notebook's resubmits) count in `submits`, but are neither `misses` nor `attempts`.
- tools/drill_core.py:282: after lower(), a first-try pass is logged `outcome: "passed"` with `grade: "again"`.
- tools/cell_cards.py:628 vs tools/exec_cards.py:706: in a relearn follow-up, the notebook sends his latest try as "His attempt" as well as in the follow-up. The terminal keeps the attempt from before '??' (empty).
- tools/drill_core.py:372: `Session.next()` drops an ungraded current card with no skip row. Only the front ends call abandon().
- tools/cell_cards.py:437 (`close`) on a rerun of start(): an owed Again prints "  → Again", but a held Good goes out quietly.
- tools/lean_cards.py:250: Lean's intro says "Lean card(s)". Every other kind uses its lowercase key ("dsa card(s)", "ml card(s)").
- tools/lean_cards.py:316: `explain_parts` passes the stored front (`MyNat`), while `front()` shows `ℕ`.
- tools/drill_core.py:475 vs :487: the two unknown-kind errors differ. kind() refuses "tensors" and lists "code, lean, ...". plan() takes "tensors" and lists "tensors, lean, ...".
- tools/drill_core.py:484: plan() accepts a count for a kind that wasn't asked for and drops it without a word (`plan(["dsa"], {"tensors": 3})` gives `[("dsa", 0)]`).
- tools/cell_cards.py:770: the "No ... cards due" hint names "code" (the engine's key) where he types "tensors".
- tools/card_times.py:139 vs :114: a graded row's `at` is local and naive, while a skip row's carries its UTC offset.
- tools/cell_cards.py:470 and tools/exec_cards.py:726: a broken card (its Setup doesn't run) is skipped with a line and leaves no log row.
- tools/cell_cards.py:545: a code card passed first try in the notebook shows no reference (only the grade, then the next card). Cell kinds show "Reference:".
- tools/drill_core.py:332: a plug-in kind's key with no day-file name gets the default WIP limit (15) in its rows.

## Counts and rules (`wip`, `card_hold`, `schedule`, `card_load`, `notebook_cards`, `today`)

1. tools/schedule.py:239 vs :231 — "settled" two ways: counts_for (the hold's stale check, by search `-is:new prop:ivl>=7`) counts a relearning card with ivl >= 7 as settled; read_counts (the schedule, card_load, today page) needs type 2. Same notebook: Cards(11, 8, 3) vs Cards(11, 8, 2).
2. tools/wip.py:44 vs tools/card_load.py:485-487 — the same "unsettled" search spelled with the terms in another order (`-is:new -is:suspended prop:ivl<7` vs `-is:suspended -is:new prop:ivl<7`); same number (6), different wire string. Both count buried cards (and buried cards are not "due").
3. tools/notebook_cards.py:66-82,150-157 vs tools/schedule.py:218-232 — cards by Source vs by nb:: tag disagree: cnns/01 is 1 card by Source and 5 by tag (ML cards whose Source names cnns/02 or ARENA, and Tensors cards tagged nb::cnns/01); Source also invents arrays/06 and cnns/02 rows.
4. tools/today.py:240-246 — the today table's Cards column counts by Source while its Status column comes from nb:: counts (one row: "1 card ... settling (1 of 5 settled)"); when only the schedule's read fails, the fallback runs the schedule on Source counts and CNNs 2 flips from "locked" to "next in".
5. tools/card_load.py:448,555 — waiting_by_notebook keys a DSA card by its two-digit number alone and asks the hold about `arrays/<NN>` whatever the series: a released graphs/03 card is merged with arrays/03 and shown as held; a card with no nb:: tag is reported against arrays/06 by its Source.
6. tools/drill_core.py:448 + :456-470 — a kind whose WIP limit is 0 is cut to 0 new cards with no line at all (new_line gets unsettled=0, read as "the limit didn't cut it").
7. tools/drill_core.py:440 + tools/cell_cards.py:188 (also exec_cards.py:204 and the other kinds' `[:new]`) — a negative `new` skips wip_cap (`n > 0`) and slices the released cards `[:-1]`: start(new=-1) brings in 3 new DSA cards.
8. tools/drill_core.py:475 vs :487 — the same unknown-kind error lists the engine's keys (`code, ...`) from kind() and the typed names (`tensors, ...`) from plan().
9. tools/day_cards.py:40-41 — a kind line with no `+ N` stops the reading: every kind listed after it gets no number for the day.
10. tools/today.py:43,78 — a day item written "`path`: words" keeps its colon and the page adds another (": : the second window").
11. tools/schedule.py:302,313,323 — view()/shared_line()/over_limit() use WAITING_LIMIT, not the `limit` plan() was given: with plan(limit=1) notebooks are locked "cards waiting 2 of 1" while the view says "next once waiting cards drop to 70" and prints no "All series" line.
12. tools/cell_cards.py:161-163 — waiting_line shows a Source with no notebook path whole as the group's name ("ARENA 0.2, residual networks (1)"); ML cards are grouped by Source but held by tag.
13. tools/exec_cards.py:538, tools/lean_cards.py:245 vs tools/card_load.py:63-74 — "not yet seen" per kind is searched differently from card_load's per-kind counts: Tensors by tag `exec::python` with no deck (card_load: the whole `Boot Camp` deck, any tag), Lean with no deck (card_load: `Boot Camp::Formal`).
14. tools/exec_cards.py:253 / cell_cards.py:153 — the held-back line names the kind "DSA"/"ML" for cell cards but by the engine key ("code", "lean", "shader") for the others ("Held back: 1 new code card(s) ...").
15. Five numbers for "DSA cards waiting" on one collection: unseen_line 10 (held included), card_load `new left` 10, the today lead 9 (Source arrays/* only), card_load "DSA new cards the drill can show now" 4, the hold's released groups 4 (tools/notebook_cards.py:128, tools/card_load.py:558, tools/drill_core.py:409).
16. tools/schedule.py:237 — counts_for by tag mixes kinds: nb::cnns/01 counts ML and Tensors cards together for the hold's stale check (pinned as behavior).
17. tools/schedule.py:242-257 — stale() treats every notebook as finished (finished=True into latest_pass); an unfinished, reset notebook is "stale" by its reset date. Only released()'s finished() check in front keeps it from mattering.
18. tools/cell_cards.py:126-150 — suspending a notebook's unpassed exercise cards releases its drafted cards ("suspended ones aside"), pinned in test_waiting_line_when_nothing_can_come.

## Adders and `push_card_edits`

- tools/add_code_cards.py:152: the code adder ignores a card's `ex` and `rating`. Only push_card_edits writes `ex::`/`rating::`, so the first push (or `--reconcile`) of a freshly added code card adds both tags.
- tools/lean_cards.py:220: the Lean note gets only the file's tags plus `exec::lean`. `ex` and `rating` never become tags, and push adds them later.
- tools/add_math_cards.py:96, add_shader_cards.py:42, add_rust_cards.py:64: these write `rating::` but not `ex::`. push_card_edits.tags (push_card_edits.py:141) adds `ex::`, so push and reconcile tag sets differ from the adders' for math, shader and rust too. Only the cell adder agrees with push.
- tools/push_card_edits.py:76: kind is read from the path's top folder. A math, shader or rust card outside math/, shaders/ or rust/ (for example cards/<set>/) is treated as a cell card. For a math card, the cell field builder (line 105) needs `setup`, so main raises KeyError.
- tools/push_card_edits.py:72 vs add_code_cards.py:40: push calls a card "lean" only when it has both `goal` and `ask`. A card with `goal` and `answer` but no `ask` is "code" to push, while add_code_cards.is_code_drafts rejects any card with a `goal`.
- tools/push_card_edits.py:88: fields() replaces lean_check.goal_text, process-wide, with an lru_cache wrapper the first time it meets a Lean card. This is a global side effect that outlives the call.
- tools/push_card_edits.py:132: the cell refusal reads "not pushed, the reference fails its own tests: <first line of the failure>: <front>". The cell adder says "❌ reference fails its own tests: <front>" plus the full failure. These are two wordings for one check.
- tools/push_card_edits.py:391: "N left alone" counts every problem, including "edited in Anki; kept Anki's" on a note whose other fields were updated. Any such line makes the exit code 1.
- Rerun messages differ by adder:
  - cell and lean have no front check of their own. exec_cards.add_notes prints "Skipped, Anki says cannot create note because it is a duplicate: <first line>".
  - code prints "Skipped, already in <deck>: <front>".
  - math, rust and shader print nothing per card.
- tools/add_shader_cards.py:82 vs add_math_cards.py:130 / add_rust_cards.py:102: the shader adder prints "(N already there)" only when something was skipped. Math and rust always print it, including "(0 already there)".
- tools/add_rust_cards.py:75: without rustc nothing else is checked, not even a missing `nb`. Today rust_run.rustc() also finds ~/.cargo/bin/rustc even though it isn't on PATH.
- tools/card_duplicates.py:80 (dsa_spec.py:584): a card with no `solution` in a named file raises KeyError, because main_name reads card["solution"] before _load checks for it. The docstring says such cards are left out.
- tools/card_drift.py:35,54: known_unlinked() and card_files() take their defaults from paths.REPO at import time, so patching paths.REPO doesn't redirect main(). This is a test seam only: the tests wrap both public functions.
- tools/exercise_cards.py:147 (docs/dsa-atoms.md): notebooks 10 to 14 have committed cardsNN-exercises.json files, but dsa-atoms.md still lists them as drafted. A plain run skips them ("skipped: not finished"), and only `--force` regenerates them (byte-identical today). Notebook 15 has no exercises file, and `--force 15` would write one.

## Seen while refactoring

- The same search is spelled with its terms in another order in `wip.query` and `card_load.fetch_counts` (same cards, different text on the wire); one spelling would be a visible change, so the queries were not pulled together.
- `wip.line` is tested but nothing in this repo calls it; boot-camp's standup may, so it stays.
- `exec_cards.drill` has a `make()` that falls through to Lean for any key but code and math; the keys it could get are already refused, so the fall-through is unreachable. The kinds that `plan()` accepts but the terminal can't run (`rust`, `shader`) crash the drill earlier (see "The drill").
- `card_load.LOG_KIND` and `progress.LOG_KIND` repeat the day-file names that `drill_core.KIND_TABLE` now holds; they map log kinds, a different key, so they were left.
- `card_fields.variants_of(warn_dropped=...)`: shader and cell cards say "skipping variants without ..." when a stored variant lacks a key; math and rust drop it without a word. An accident of copying, kept as an argument.
- `anki_connect.gateway(timeout, prefix)`: the `prefix` exists only because `exec_cards.anki` words its errors "AnkiConnect <action>: ..." and the other two "<action>: ..."; one wording would change what he reads.
- Still spelled out once per module: `exercise_cards.py` types `nb::`, `missed_cards.py` types `atom::`; `day_cards.KEYS` and `progress.START_KEY` are the same dict. Next slice: derive them from `KIND_TABLE` (and make its rows a NamedTuple).
- Seams that moved (no code or test uses them): `exec_cards.TIMEOUT` is read when the module loads; the gateway looks up `anki_connect.request` itself, so swapping a module's `anki_connect` attribute no longer reroutes it; `SolutionKind.base` is read when the class is made.
