# notebooks

Jupyter notebooks, published at [notebooks.bottomuplabs.ai](https://notebooks.bottomuplabs.ai).
A push to `main` publishes.
The rules for working here, including what must never be committed, are in [`CLAUDE.md`](CLAUDE.md).

## Layout

One top-level folder per **subject**. A folder is a subject if it has an
`index.yaml`; any other folder (tools, data, tests) is ignored by the site.

```
nes/
  index.yaml
  01-meet-mario.ipynb          ->  /nes/01-meet-mario/
  mario.py  checks01.py        helper modules sit beside the notebooks
arena-preparation/
  index.yaml
  einops-basics/
    einops-basics.ipynb        ->  /arena-preparation/einops-basics/
    EINOPS-TUTORIAL-LICENSE    a notebook with companions gets a folder of its own name
```

Folder and notebook names become URLs, so they are lowercase letters, digits
and hyphens. A notebook is `<subject>/<name>.ipynb` or
`<subject>/<name>/<name>.ipynb`, no deeper.

## index.yaml

```yaml
title: NES and Interpretability     # required
description: …                      # optional
notebooks:                          # in the order they appear on the site
  01-meet-mario:
    status: complete                # draft | in-progress | complete
    started: 2026-11-05             # optional; defaults to the first commit
    completed: 2026-11-06           # required when complete
    by: nathan-and-claude           # nathan | nathan-and-claude | claude | third-party
    title: …                        # optional; defaults to the notebook's own heading
    description: …                  # optional; defaults to its first paragraph
  some-tutorial:
    status: in-progress
    by: third-party
    source: https://…               # required for third-party: where it came from
    licence: SOME-LICENSE           # optional: a file beside the notebook, shown on its page
```

**Listed means published.** A notebook that is `in-progress` or `complete` has
a page. A `draft`, or a notebook not listed at all, has none. With no `by`, a
notebook is `nathan-and-claude`.

A notebook is shown as saved, outputs included, so run it before committing.
Images it shows must be files beside it (the site loads nothing from other
hosts); an image elsewhere becomes a note saying so.

## Publishing

`.github/workflows/publish.yaml` checks out this repo and the site's code
([BottomUpAI/site](https://github.com/BottomUpAI/site), `sites/notebooks`),
builds, and deploys. The build fails only for what can't be published at all:
an `index.yaml` that doesn't parse or names a notebook that isn't there, or a
listed file that isn't a notebook. Everything else in a notebook that can't be
shown becomes a note on the page and a warning in the build log.

To see what a push would publish, with the site repo checked out beside this one:

```sh
node ../site/sites/notebooks/scripts/check-content.mjs .
```

A change to the site's code reaches this site when it is merged there: the
site repo's deploy workflow builds this repo's `main` and publishes it. The
Publish workflow here also checks on a schedule, as a backstop. To publish by
hand, run it with its dry-run option off.

## Automatic commits

`tools/autocommit/autocommit.sh` commits and pushes whatever has changed here,
so that working in a notebook is all it takes to publish it. It commits only if
the site's content check passes, never while a file was saved in the last two
minutes, and never a `.env` or `*.jsonl` file. If it can't commit or push it
leaves your files alone, shows a notification and writes the reason to
`~/Library/Logs/notebooks-autocommit.log`. It only ever adds commits; it never
rewrites or discards anything.

It also pulls, so this checkout keeps up with what is pushed from elsewhere: it
fast-forwards when nothing here is waiting, and merges when something is. It
pulls nothing, and says why, if the two sides conflict, if a notebook that would
change was saved here in the last hour, or if a file outside git (or marked
`skip-worktree`) is in the way.

```sh
tools/autocommit/install.sh       # run it every 10 minutes (a launchd agent)
tools/autocommit/uninstall.sh     # stop
tools/autocommit/autocommit.sh --dry-run   # what would it do right now?
bash tests/autocommit.test.sh     # its tests
```

It needs BottomUpAI/site checked out beside this repo (`../site`), for the check.

## Tools

Start a working session with one command, from the root of this repository:

```
uv run tools/today.py
```

It writes `today.ipynb` (not committed) and opens it in JupyterLab: the drill, today's notebooks in order, and whatever is started and not finished.

`tools/` (the drill engine, the tracker and the card tools), `tests/` (their tests),
`cards/` (card sets not kept beside a notebook), `docs/` (how the cards and notebook
families work) and `data/` (the digits the ML notebooks train on) are not subjects: they
have no `index.yaml`, so the site ignores them. The drill keeps its logs and the API key
in a private folder named by `$BOOT_CAMP_HOME` (default `~/Projects/ndouglas/boot-camp`),
never in this repo.

```sh
uv sync                                                    # the environment, tools included
uv run nbstripout --install --attributes .gitattributes    # once per clone: commit tools/drill.ipynb without outputs
git update-index --skip-worktree tools/drill.ipynb         # once per clone: what you type into the drill stays out of commits
sh tools/test.sh                                           # the tests
```

Run the `nbstripout` line exactly as written. Without `--attributes .gitattributes` it
strips the outputs of every notebook, and lesson notebooks are published as saved.

The `skip-worktree` line makes git ignore your working copy of the drill notebook, so a
half-typed answer or today's `start(...)` numbers are never committed. To change the
notebook itself, run `git update-index --no-skip-worktree tools/drill.ipynb`, restore it
with `git checkout tools/drill.ipynb`, make the change, commit, and set the flag again.
