# ask(): a question from inside a lesson notebook

`ask()` sends one question to Claude together with the part of the notebook he is in, and prints a short answer. It lives in `tools/ask.py`; the prompt is in `tools/explainer.py` (`ASK_SYSTEM`, `FAMILY_RULES`), beside the one `eli5()` uses in the drill.

## Using it

```python
ask()
```

A prompt opens under the cell; type the question there. This is the form to prefer: the question is never in a cell.

```python
ask("why does hi start at len(xs) - 1 here?")
```

and, when the question has quotes or code in it,

```
%%ask
why `hi - 1` and not "hi"?
```

work too. See "What stays in the notebook" for the difference.

- DSA notebooks have it already: `%run ../tools/bootstrap.py` loads it.
- The ML, shader and NES notebooks load it in their first code cell with `from ask import ask` (since Dec 8, 2026; plain Python, so the tests that run a notebook's cells can run that line too). Importing it in a notebook also loads `%%ask`. The shader and NES notebooks put `../tools` on the path first. In any other notebook, `%load_ext ask` or `%run ../tools/bootstrap.py` does the same.
- A follow-up question needs no restating: the last three exchanges in the notebook are sent along. They are forgotten when the kernel restarts.

The answer opens with the question and a line saying where it thinks he is, as `(arrays/05-two-pointers · 2. In-place reversal · rev-part)`. If that line is wrong, so is the answer's footing.

## What stays in the notebook

A listed notebook is published as saved, so neither the question nor the answer may be in the saved file. Three things keep them out.

1. **The answer is shown in a widget** (an ipywidgets `Output`), with the question and the "where" line. The cell's saved output is then only a pointer to the widget, its id; the text lives in the kernel and the open page. It is gone after a kernel restart or a reload of the page, and the cell then shows an empty or broken widget. Delete the cell.
2. **The question is taken out of the cell.** When the run ends, `ask` has JupyterLab replace the cell's text with the same text minus the `ask(...)` call (a `%%ask` cell becomes empty).
3. **`ask()` with no argument takes the question at a prompt** and wipes the prompt's echo from the output before anything else happens.

**Watch out!** With `ask("...")` and `%%ask` the question sits in the cell from the time it is typed until the run ends. JupyterLab saves by itself every two minutes, so a question typed and left unrun can be saved, and then committed. `ask()` at the prompt has no such gap.

**Caution:** point 1 depends on JupyterLab's "Save Widget State Automatically" being off, which is its default (Settings menu). With it on, the answer is saved in the notebook's metadata. `jupyter nbconvert --execute` always saves widget state. A kernel without ipywidgets prints the answer into the cell and says so.

`tests/test_ask.py` fails if any tracked notebook holds an `ask(` or `%%ask` cell, so a stray one is caught by `sh tools/test.sh` before it reaches main by hand. The automatic commit doesn't run the tests.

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

- In a real JupyterLab window (JupyterLab 4.6 in headless Chrome, driven by a script): a notebook with `ask("...")`, `ask(...)` among other code, `%%ask` and `ask()` at the prompt was run and saved, and the saved file read. None of the four questions and none of the answer text was in it; each ask cell held a widget id and nothing else, and the notebook's metadata held no widget state. The answers were on the page.
- In a real kernel started through a Jupyter server session (jupyter_server 2.21, ipykernel 7.4), with run requests carrying `cellId` as JupyterLab sends it: the path, the cell, the section, the DSA recheck, both refusals, and two real answers.
- Under `jupyter nbconvert --execute`, which gives the kernel neither a path nor a cell id: the guess from the working directory, and the refusal under `arena/`.
- Not checked: VS Code, where neither the widget nor the cell rewrite is known to work.
