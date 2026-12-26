# Card code: design note for the slow refactor

Status: proposal, Dec 26, 2026. The drill, the counts and the adders run every day, so this is a
refactor with **no behavior change**. Anything that would change a number, a message, a card's text
or its identity is listed under "Found, not fixed" and left alone.

## Where it hurts today

The code already has the right shape (a `Kind` per sort of card, one engine, one Anki transport), but each idea is spelled several
ways. The same fact lives in several places and the copies have started to drift:

- **Kinds.** Seven kinds, five parallel lists of their names (`KEYS`, `SHOWN_KEYS`, `SHOWN_AS`, `CELL_KINDS`/`ALL`,
  `INPUT_KINDS`). Shader, Rust and Math `due()`, `_ratings`, `_family` and the variant swap in `present()` are copies. `Kind.reference` is never
  overridden, and four overrides repeat the base class.
- **Anki.** Every request ends in `anki_connect.request`, but three wrappers sit on it (`exec_cards.anki`, `card_load.anki`,
  `missed_cards.anki`) that differ only in timeout and error prefix. Query strings for "new", "due" and "unsettled" are spelled out
  by hand in five modules.
- **Cards.** Three file shapes (cell, one-line code, Lean) and eight places that turn a card file into note fields. Rust and Shader `_fields`
  and `_tags` are byte-identical. `push_card_edits` copies the cell adder's field dict and its reference-check loop. Tag prefixes
  (`nb::`, `ex::`, `rating::`, `src::`) are retyped in about ten modules.
- **Rules.** `SETTLED_DAYS` is defined four times; the hold, the WIP limit and "new today" are composed in `drill_core.wip_cap`,
  `cell_cards.start` and `exec_cards.drill` separately.

## The four ideas

1. **One Kind interface.** `drill_core.Kind` stays the one interface. A table (`drill_core.KIND_TABLE`, one row per kind: key,
   day-file name, module, factory) replaces three of the five parallel lists of names (the terminal drill's `INPUT_KINDS` stays: it is a
   real subset, not a spelling). What the math, rust and shader kinds do identically moves up into `solution_kind.SolutionKind`
   (`due`, `unseen`, `answer_text`; each kind says only its `base` search and how a note becomes its card); what differs stays in the kind.
2. **One Anki gateway.** `anki_connect` gains `gateway(timeout, prefix)`, which builds the checked call (`reply["error"]` becomes
   `RuntimeError`). The three wrappers become three instances of it, with their old timeout and prefix as arguments.
   The three keep their module names (tests patch `exec_cards.anki`, `card_load.anki`). Query strings are *not* pulled together:
   the same search is spelled with its terms in another order in two places, and the wire log is part of the proof, so
   one spelling would be a visible change. They are listed under "Found, not fixed".
3. **One card model and file schema.** The schema is *documented*, not unified: cell (`solution`, `tests`), code (`answer`, `alts`,
   `compare`) and Lean (`ask`, `goal`, `answer`). What is shared in code is shared: `card_tags` owns the tag prefixes and the tags the
   math, rust and shader adders write; `card_fields` owns reading a note's rating and Variants into a card and the fields the rust and
   shader adders write. `push_card_edits` calls the adders' own field builders instead of keeping a copy.
4. **One place for the rules.** `wip.py` already owns the limit, the room and the day's number (`left_today`, `cap`);
   what it did not own was `SETTLED_DAYS`, defined four times. It owns it now. The hold stays in `card_hold` and
   `schedule`; only their prefixes and constants move. `drill_core.wip_cap` is left as it is: it composes the three
   and words the line, and moving it would only rename.

## Order of the commits

Each commit passes the whole suite and the sameness proof; each does one of: remove one difference, or give one idea one name.
First the tests, then these slices (smallest and most mechanical first):

1. Constants and prefixes: `SETTLED_DAYS`, tag prefixes, the kind table.
2. Dead and redundant `Kind` overrides.
3. The Anki gateway.
4. Shader/Rust/Math twins: `_ratings`, `_family`, `_variants`, `due()`, the variant swap, `answer_text`.
5. Adders: shared tags and fields; `push_card_edits` stops copying the cell adder's fields.
6. Two rounds of review by other models; what they found changed the names, not the behavior (see the PR).

## Deliberately not changed

- Card JSON files and the notes in Anki: no card's text, tags or identity changes. The adders keep writing the tag sets they write.
- Field encodings: code cards store `card_markup.to_html`, the others `encode`. They are different on purpose in what Anki already holds.
- The two front ends' answer loops (`exec_cards.input_round` and `cell_cards.Session.submit`). They are two copies of one state machine, and
  merging them touches the held grade and Stop handling. It is the best next slice, not this one.
- `anki_connect`'s choosing, pinning and never-resend rules; every timeout; every message he reads; every log row.
- Public function names and signatures (boot-camp's standup and the notebooks call them), the `tools/drill.ipynb` cell, `tools/autocommit/`, `.github/`.
- The grading rules (Good, Again, typo, partial), what a miss is, what is left due.

## Found, not fixed

Kept as a list for Nathan to decide (each would change a number or a message):
`docs/card-code-found.md`.

## How sameness is shown

`tests/test_characterization_*.py` pin the drill, the counts, the adders and `push_card_edits` against a fake in-memory AnkiConnect
(`tests/fake_anki.py`) and temporary copies of the card files. `tests/sameness.py` runs the old and the new tree over every card file
in the repo and a seeded, recorded week of drills (7 days, each a scripted sitting with right and wrong answers, skips, give-ups, a Stop mid-send)
and compares the transcripts, the wire log, the final Anki state and the drill logs byte for byte.
