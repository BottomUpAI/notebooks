# ask(): a question from inside a lesson notebook

`ask()` sends one question to Claude together with the part of the notebook he is in, and prints a short answer. It lives in `tools/ask.py`; the prompt is in `tools/explainer.py` (`ASK_SYSTEM`, `FAMILY_RULES`), beside the one `eli5()` uses in the drill.

## Using it

```python
ask("why does hi start at len(xs) - 1 here?")
```

or, when the question has quotes or code in it:

```
%%ask
why `hi - 1` and not "hi"?
```

- DSA notebooks have it already: `%run ../tools/bootstrap.py` loads it.
- The other families don't run bootstrap. In those, run `%load_ext ask` once (it works wherever a checks module has put `tools/` on the path, which the ML checks do), or `%run ../tools/bootstrap.py`.
- A follow-up question needs no restating: the last three exchanges in the notebook are sent along. They are forgotten when the kernel restarts.

The first printed line says where it thinks he is, as `(arrays/05-two-pointers · 2. In-place reversal · rev-part)`. If that line is wrong, so is the answer's footing.

**Watch out!** The cell and its answer are saved with the notebook like any other cell, and a listed notebook is published as saved. Delete the cell when the question is settled.

## How it knows where he is

| what | where it comes from |
|---|---|
| the notebook | The path the front end gives the kernel: `JPY_SESSION_NAME` in JupyterLab, `__vsc_ipynb_file__` in VS Code. With neither, the one notebook in the working directory that holds the cells this kernel has run. |
| the cell | The id JupyterLab sends with each run (`cellId`), looked up in the saved `.ipynb`. A cell that isn't saved yet is placed just below the latest cell he ran that is saved; an exercise cell he has edited since the save is still found, by its name. |
| the section | From that cell back to the nearest Markdown heading, and forward to the next heading of the same level. |
| the exercise | The nearest exercise cell at or above him in the section: a `%%try name` cell (DSA) or a cell with a `# Exercise N` line. The source sent is his latest run of it, from the kernel's history, not the saved copy. |

The notebook is read from disk, so prose is as last saved. JupyterLab saves every two minutes by itself.

## What is sent

- The notebook's name and title, and its outline (the headings), with his section marked.
- The section: its prose and its code cells, with their saved text outputs (pictures become the words "a picture"). A section longer than 12,000 characters keeps its heading and the cells nearest to him.
- The exercise he is on. In a DSA notebook his latest code is run against the exercise's checks again, as `%%try` runs them, and the result is sent. In the other families the check's output is whatever was last saved, and the prompt says it may be older than his code.
- His question, and up to three earlier exchanges.

Reference solutions are never sent: every `<details>` block and every DSA `Reference` cell is cut out first (`tests/test_ask.py` checks this over every notebook in the repository).

## What the answer may do

About 60 to 150 words, following the teaching rules in `CLAUDE.md`: the meaning first, one small instance before the general statement, the likely wrong move named, no cheerleading. It explains and points to where the notebook works the idea. It does not write the answer to an exercise, in any family.

In DSA notebooks (any notebook with `%%try` cells) the answer keeps to contracts and meaning lines: no traces, no walkthroughs, no tables of values over time, even when the question asks for one.

## Where it refuses

- **Under `arena/`.** ARENA notebooks have no AI inside them. `ask()` prints one line and makes no call when any folder on the way to the notebook is named `arena`, or when the working directory is under one. Both are checked, so a kernel that doesn't know its notebook still refuses. `arena-preparation/` is not `arena/`.
- **In the drill** (`tools/drill.ipynb`). `eli5()` is the drill's explainer, and it settles the card's grade.

## What is kept

Each question is appended to `drill/notebook-questions.jsonl` in the private folder (`paths.questions_log()`): the time, the notebook, the section, the exercise and the question. The answer is not kept. Questions that repeat show where a notebook's text is thin. Nothing is written in this repository, and a machine without the private folder keeps nothing.

## What was checked, and how

- In a real kernel started through a Jupyter server session (jupyter_server 2.21, ipykernel 7.4), with run requests carrying `cellId` as JupyterLab 4.6 sends it: the path, the cell, the section, the DSA recheck, both refusals, and two real answers.
- Under `jupyter nbconvert --execute`, which gives the kernel neither a path nor a cell id: the guess from the working directory, and the refusal under `arena/`.
- Not checked: a click-through in the JupyterLab window itself, and VS Code.
