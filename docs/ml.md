# ML atoms

Atom notebooks for each ARENA section, with their check modules, card drafts and the component-card drill. Each section is a ladder in ARENA's own build order: expression, combination, function or method, class, then an assembly that runs the section's small model. See the design, `docs/superpowers/specs/2026-11-24-arena-tour-and-atoms-design.md` in the private boot-camp folder.

A notebook here is published once its subject's `index.yaml` lists it. The teaching text, worked examples and checks are drafted by Claude to Nathan's design; the exercise answers are Nathan's.

- A section's notebooks: `<subject>/NN-<name>.ipynb` (`rays/` is ARENA 0.1, `cnns/` is 0.2, `optimization/` is 0.3), opened with `uv run jupyter lab <subject>/<file>`.
- Every check is declared with a number and a stable name, `@exercise(3, "relu")`, and returns a hint or `None` when the answer is right. `exercise` comes from `tools/lesson.py` (each section's `checks01.py` puts `tools/` on the path and passes its own wording for an answer that raises). A name never changes once chosen; new ones are added to the table in `tests/test_lesson_files.py`.
- Beside each notebook: `checksNN.py` (the checks) and `figsNN.py` (the pictures). Pictures are drawn from the notebook's own values, one call per cell, and a picture that returns later comes back with one thing added.
- Building one: a one-time builder script uses `tools/atom_notebook.py`, runs the notebook with the solutions in place, then writes it with blank exercise cells and the outputs kept. Once Nathan has answered in a notebook, it is edited in place and never rebuilt.
- `loop.py` beside a section's notebooks holds the training loop and evaluation from that section's first notebook, for the later ones to import.
- One checked exercise per section at most. An exercise may simply wrap the line just worked; variation belongs to the closing *Vary it* section and to the cards.
- Card drafts for a notebook: `cardsNN*.json` beside it, every card tagged `nb::<subject>/<NN>` (for example `nb::cnns/01`). `uv run tools/tracker.py` reads the files and the tag: a finished notebook with no draft, or with drafted cards that aren't in Anki, shows as `owed`.
- Component cards (deck `Boot Camp::ML`): `uv run jupyter lab tools/drill.ipynb`, the `ml` kind. The `dsa` kind never shows them.
- `linear-algebra/` is not an ARENA section and has no ladder. Its notebook teaches the named operations (dot, matrix, outer product, transpose, trace, cross product) as one join-multiply-sum query with different patterns; `tables.py` beside it is the sqlite plumbing. Open with `uv run jupyter lab linear-algebra/01-names-as-one-query.ipynb`. Card drafts: `cards/linear-algebra-names/`.
- `tensors/` is not an ARENA section either. It is the family behind the one-line tensor cards: every operation as an index sentence (what one cell of the result is), and each form (loop, NumPy, PyTorch, einsum, einops, notation) as a translation of it. The outline, the concept-by-form table and the card coverage are in [`tensors.md`](tensors.md). Open with `uv run jupyter lab tensors/01-index-sentences.ipynb`.
