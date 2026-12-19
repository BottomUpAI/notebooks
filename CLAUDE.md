# CLAUDE.md

This repository is **public**. It holds Nathan's lesson notebooks, the cards drafted from them, and the tools that drill and track them. A push to `main` publishes [notebooks.bottomuplabs.ai](https://notebooks.bottomuplabs.ai), and `tools/autocommit/` commits and pushes saved work every few minutes, so anything saved here should be assumed public within minutes. `README.md` has the layout, the `index.yaml` format and the setup lines.

## What is where

- A **subject** is a top-level folder of notebooks (`arrays/`, `cnns/`, `optimization/`, `linear-algebra/`, `lean/`, `shaders/`, `nes/`, `arena-preparation/`, ...). It is on the site once it has an `index.yaml`; the site shows nothing else.
- `tools/`, `tests/`, `cards/`, `docs/` and `data/` are not subjects. They never get an `index.yaml`, which is what keeps them off the site.
- One level only: a notebook is `<subject>/<name>.ipynb`, or `<subject>/<name>/<name>.ipynb` when it has companions of its own. Folder and notebook names are slugs (`a-z`, `0-9`, hyphens) because they become URLs. Deeper nesting breaks the site build.
- `index.yaml` files are drafted for Nathan's review; don't add or change a listing without it. A notebook is published only when it is listed as `in-progress` or `complete`, and it is shown as saved, outputs included.

## What must never be committed

- No `.env`, no `*.jsonl` log, no drill output, and nothing else that records how a card or an exercise went.
- The drill's logs, the API key and the day-file ticks live in the private folder named by `$BOOT_CAMP_HOME` (default `~/Projects/ndouglas/boot-camp`). Every tool reaches it through `tools/paths.py` (`paths.PRIVATE`, `drill_log()`, `family_log()`, `env_file()`, `day_file_root()`). A tool that needs to write something private gets a function there; it never writes under `paths.REPO`.
- Tests never touch the private folder: `tests/conftest.py` points the logs and the day-file root at a temporary folder. A new private path gets the same treatment.
- The `nbstripout` filter covers `tools/drill.ipynb` and nothing else. Set it up with the exact line in `README.md` (`uv run nbstripout --install --attributes .gitattributes`), never a plain `nbstripout --install`, which would strip the outputs of every lesson notebook. Keep `.gitattributes` to that one filter line.
- `tools/drill.ipynb` is marked `skip-worktree` in a working clone (`git update-index --skip-worktree tools/drill.ipynb`), because the filter strips outputs but not what is typed into the `%%submit` cell or the `start(...)` call, and the auto-commit job would publish it. To change the notebook: `--no-skip-worktree`, `git checkout tools/drill.ipynb`, edit, commit, set the flag again.
- Copies of other people's problem statements or book text are not kept here. Problem statements, lemma names and level order may be taken from a source with credit; the no-copying rule covers the prose around them (introductions, hints, explanations).

## Cards and the drill

- Every card is checked by running the answer: one-line code cards, Lean cards, multi-line cell cards and shader cards (WGSL, checked by the picture it draws). No basic, cloze, prose or design cards.
- **Every card has a notebook.** Cards come only from finished notebook exercises. Claude drafts them as `cardsNN*.json` beside the notebook (or under `cards/<set>/`), and adds them with the adder tools once the dry run passes. This happens on its own when a notebook is finished, in the session that sees it finished, with no request and no approval step (his call, Dec 10, 2026: the drafts have been good, and he rewords, splits or drops a card when he meets one he doesn't like) (`tools/add_code_cards.py` for one-line code cards, `tools/add_cell_cards.py`, `tools/add_lean_cards.py`; dry-run first). Nothing is written straight to Anki. The standard and the card formats are in [`docs/decks.md`](docs/decks.md).
- There is one daily drill, `tools/drill.ipynb`, and one engine, `tools/drill_core.py`, which holds the rules of every kind of card. A new kind of card is a plug-in to that engine, never a new drill loop or a new drill notebook. `uv run tools/exec_cards.py` runs the code and Lean kinds in a terminal on the same engine.
- **Pretests and predictions** follow [`docs/predictions.md`](docs/predictions.md): multiple choice with real misconceptions as the wrong options, committed with `check.pN("b", sure=...)` (`tools/predict.py`), and never on cards. A notebook's pretest is written first, as its spec. Cards missed again and again (`tools/missed_cards.py`) get a ladder of rungs in their notebook.
- Give non-trivial cards a few variants (rewordings with their own setup and tests), so a review can't be answered from one memorized string.

## Lesson notebooks

- **Numbering (his call, Dec 18, 2026):** Notebooks are numbered 01, 02, … in every subject, and named by that number in prose (Shaders 1 is shaders/01). `tests/test_numbering.py` holds every subject to it.
- **Notebook titles** (the first `# ` heading) read `Series N: title in sentence case`, as in `Arrays 8: running values`, `CNNs 2: convolution and pooling`, `Lean 1: Tutorial World`: the series as a word, the notebook's number without leading zeros, a colon, then the title, with proper names keeping their capitals. No ARENA section numbers or `·` separators in titles. Third-party notebooks keep their authors' titles. The Today page (`tools/today.py`) shows house-style titles as they are and puts the series in front of any other (Dec 13, 2026).
- Every checked exercise has a stable name, declared beside its check through `tools/lesson.py`: `@exercise(3, "relu")` in the ML subjects, an `EXERCISES` table in the shader and NES check modules, named entries in the DSA exercise modules. A name is lowercase words joined by hyphens, unique within its notebook, and **never changes once chosen**: the tracker, the cards (`nb::<subject>/<NN>` tags) and notes all use it, as in `cnns/01#relu`. `tests/test_lesson_files.py` holds the record of every name.
- A new notebook family reports through `tools/lesson.py`, never through a helper of its own. `uv run tools/tracker.py` reads the names for every family.
- How each family works: [`docs/dsa.md`](docs/dsa.md) and [`docs/dsa-atoms.md`](docs/dsa-atoms.md) for the array notebooks (generated from `exNN_name.py` with `tools/dsa_sync.py`; contracts and meaning lines, no execution traces or walkthroughs), [`docs/ml.md`](docs/ml.md) for the ML atom notebooks.
- Nathan writes the code in exercise cells. Claude writes the teaching text and the checks.

## Teaching text

Anything written to teach (notebook prose, card notes, explanations) follows house rules whose full text is kept in the private folder (`docs/explaining-like-mathacademy.md`). In short:

1. One idea per section, with a heading that names the case; open with the meaning in one plain sentence, the term in bold.
2. Work one small concrete instance to a value before the general form, then run the general form on the same instance and show that it agrees.
3. Change one thing per section and say which; show every step, one change per line, with no "clearly" and no skipped lines.
4. Name the likely wrong move where it would happen ("Watch out!", "Caution:", "Note:"), give the degenerate case its own section, and say what is deferred.
5. No motivation paragraphs, history or cheerleading; never more than two or three sentences without something to look at; end each section with the result in a sentence.

American English in everything written here: notebooks, cards, code, docs (color, behavior, neighbor, toward, -ize). Quotations stay as their source wrote them.

## ARENA

Capstone notebooks in `arena/` are typed by Nathan himself, with no AI inside those notebooks. Claude does not write code or solutions for ARENA exercises, there or anywhere else; it answers questions in conversation when asked. Preparation for a section (`arena-preparation/`, the atom notebooks, cards) is where Claude helps.

## Before anything reaches main

```sh
sh tools/test.sh                                            # the full suite, about two minutes
node ../site/sites/notebooks/scripts/check-content.mjs .    # what a push would publish; must exit 0
```

Both must pass. Commit messages carry no attribution lines and no session links. `tools/autocommit/`, `tests/autocommit.test.sh` and `.github/` belong to the site's publishing; leave them alone unless that is the task.

## One place to work

`uv run tools/today.py` writes `today.ipynb` (git-ignored: it is built from the private day file) and opens it in one JupyterLab: the drill, then the notebooks today's day file names, then every notebook that is started and not finished. `--no-launch` only rewrites it. Keep it the single way in: a new notebook family needs no new command, only an entry in `tracker.SUBJECTS` (for exercise progress) or its subject's `index.yaml`.
