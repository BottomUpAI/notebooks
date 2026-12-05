"""What an expression does to its tensors, one step at a time.

The code-card drill (tools/exec_cards.py) uses this to show the shape at every step of an
answer, so a wrong shape that a later `.mean()` hides is still on the screen:

    logp                (4, 10) float32
    y                   (4,) int64
    logp[:, y]          (4, 4) float32
    logp[:, y].mean()   () float32

`trace` runs the expression once and records each sub-expression's value. `lines` is the
text view (any terminal). `draw` is the picture (Jupyter): one grid per step with the
numbers in the cells, a vector as a row, an (n, 1) as a column, three dimensions as slices
along the first.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

HOOK = "__tensor_view_step__"
STEP_NODES = (ast.Name, ast.Attribute, ast.Subscript, ast.Call, ast.BinOp, ast.UnaryOp, ast.Compare,
              ast.BoolOp, ast.IfExp)
RUN_LATER = (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)   # many times, or never

TEXT_WIDTH = 60          # the longest expression text a line shows
VALUES_UP_TO = 48        # elements: the text view prints values up to this size
NUMBERS_UP_TO = 120      # cells: a grid carries its numbers up to this size
SLICES_UP_TO = 6         # a 3-D tensor is drawn when its first axis is at most this long
CELL = 0.42              # inches per grid cell
ROW_UNITS = 32           # cells across one figure before a trace wraps


@dataclass
class Step:
    text: str            # the sub-expression as typed
    value: object


def is_array(x) -> bool:
    """A NumPy array or scalar, or a torch tensor (the numpy module itself has a `shape`, a function)."""
    return isinstance(getattr(x, "shape", None), tuple) and hasattr(x, "dtype") and not isinstance(x, type)


def plain(x):
    """Torch tensors (even ones that need grad) as NumPy; everything else unchanged."""
    if hasattr(x, "detach") and hasattr(x, "cpu"):
        return x.detach().cpu().numpy()
    return x


# ---------- Running ----------


class _Recorder(ast.NodeTransformer):
    """Wrap each sub-expression in a call that records its value and hands it back."""

    def __init__(self, source: str):
        self.source = source
        self.texts: list[str] = []

    def visit(self, node):
        if isinstance(node, RUN_LATER):
            return node
        is_step = isinstance(node, STEP_NODES) and isinstance(getattr(node, "ctx", ast.Load()), ast.Load)
        text = ast.get_source_segment(self.source, node) if is_step else None
        node = self.generic_visit(node)
        if text is None:
            return node
        self.texts.append(text)
        return ast.Call(func=ast.Name(id=HOOK, ctx=ast.Load()),
                        args=[ast.Constant(len(self.texts) - 1), node], keywords=[])


def trace(expr: str, ns: dict) -> tuple[list[Step], str]:
    """Evaluate `expr` once in a copy of `ns`. Returns (steps, error).

    The steps are the array-valued sub-expressions in the order they were computed, each text
    once, and the whole expression last whatever it is. If it raises, `error` names the
    exception and the steps are the ones that finished before it.
    """
    source = expr.strip()
    try:
        recorder = _Recorder(source)
        tree = ast.fix_missing_locations(recorder.visit(ast.parse(source, mode="eval")))
        code = compile(tree, "<answer>", "eval")
    except Exception as e:
        return [], f"{type(e).__name__}: {e}"
    seen: list[tuple[int, object]] = []

    def record(i, value):
        seen.append((i, value))
        return value

    error = ""
    try:
        eval(code, {**ns, HOOK: record})
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
    whole = len(recorder.texts) - 1
    steps, listed = [], set()
    for i, value in seen:
        text = recorder.texts[i]
        if text in listed or not (is_array(value) or i == whole):
            continue
        listed.add(text)
        steps.append(Step(text, value))
    return steps, error


def inputs(ns: dict) -> list[Step]:
    """What a card's setup built: its arrays and plain values, in the order it made them."""
    return [Step(name, value) for name, value in ns.items()
            if not name.startswith("_") and (is_array(value) or isinstance(value, (bool, int, float, str, list, tuple)))]


# ---------- Text ----------


def describe(x) -> str:
    """`(4, 10) float32` for an array; the type and value for anything else."""
    if is_array(x):
        return f"{tuple(x.shape)} {str(x.dtype).removeprefix('torch.')}"
    shown = repr(x)
    return f"{type(x).__name__} {shown if len(shown) <= 40 else shown[:37] + '...'}"


def _clip(text: str, width: int = TEXT_WIDTH) -> str:
    """A long expression keeps its end: the steps of one answer share their start."""
    text = " ".join(text.split())
    return text if len(text) <= width else "..." + text[-(width - 3):]


def lines(steps: list[Step], values: bool = False) -> list[str]:
    """One aligned line per step: the expression, its shape, its dtype. With `values`, a small
    array's numbers follow on indented lines."""
    import numpy as np

    width = max((len(_clip(s.text)) for s in steps), default=0)
    out = []
    for s in steps:
        out.append(f"{_clip(s.text):<{width}}  {describe(s.value)}")
        if values and is_array(s.value) and 1 <= s.value.ndim <= 3:
            a = np.asarray(plain(s.value))
            if 0 < a.size <= VALUES_UP_TO:
                shown = np.array2string(a, precision=2, suppress_small=True, max_line_width=100)
                out.extend("    " + line for line in shown.splitlines())
    return out


# ---------- Pictures ----------


def _grids(value) -> list | None:
    """The 2-D grids that draw a value: one, or a 3-D tensor's slices. None if it can't be drawn."""
    import numpy as np

    if not is_array(value):
        return None
    try:
        a = np.asarray(plain(value))
        if a.dtype != bool:
            a = a.astype(float)
    except (TypeError, ValueError):
        return None
    if a.size == 0 or a.ndim > 3 or (a.ndim == 3 and a.shape[0] > SLICES_UP_TO):
        return None
    if a.ndim == 3:
        return list(a)
    return [a.reshape(1, -1) if a.ndim < 2 else a]      # a scalar is one cell, a vector is a row


def _cell_text(x) -> str:
    import numpy as np

    if isinstance(x, (bool, np.bool_)):
        return "T" if x else "F"
    if np.isnan(x):
        return "nan"
    if float(x).is_integer() and abs(x) < 1e6:
        return str(int(x))
    return f"{x:.2g}" if abs(x) < 0.1 or abs(x) >= 1000 else f"{x:.3g}"


def _panels(steps: list[Step]) -> list[tuple]:
    """(title, grid, low, high) for every axes: a step's one grid, or one per slice. The low
    and high are the step's own, so its slices share one color scale."""
    import numpy as np

    out = []
    for s in steps:
        grids = _grids(s.value)
        if grids is None:
            continue
        whole = np.stack(grids).astype(float)
        lo, hi = np.nanmin(whole), np.nanmax(whole)
        head = f"{_clip(s.text, 34)}\n{tuple(s.value.shape)}"
        if len(grids) == 1:
            out.append((head, grids[0], lo, hi))
        else:
            out.extend((f"{head} [0]" if i == 0 else f"\n[{i}]", g, lo, hi) for i, g in enumerate(grids))
    return out


def _units(title: str, grid, *_) -> float:
    """How wide a panel is, in cells: its columns, or enough for its title."""
    return max(grid.shape[1], 0.2 * max(len(line) for line in title.split("\n")), 2.0)


def draw(steps: list[Step], show: bool = True) -> list:
    """Draw the steps left to right as grids with their numbers. Returns the figures (one per
    row; a long trace wraps). Steps that can't be drawn (not numeric, empty, over three
    dimensions, too many slices) are left out."""
    import numpy as np
    import matplotlib.pyplot as plt

    panels = _panels(steps)
    rows, row, used = [], [], 0.0
    for panel in panels:
        w = _units(*panel) + 0.6
        if row and used + w > ROW_UNITS:
            rows.append(row)
            row, used = [], 0.0
        row.append(panel)
        used += w
    if row:
        rows.append(row)
    figs = []
    for row in rows:
        widths = [_units(*p) for p in row]
        tall = max(p[1].shape[0] for p in row)
        fig, axes = plt.subplots(1, len(row), squeeze=False, gridspec_kw={"width_ratios": widths},
                                 figsize=(CELL * (sum(widths) + 0.6 * len(row)) + 0.4, CELL * tall + 0.9))
        for ax, wide, (title, grid, lo, hi) in zip(axes[0], widths, row):
            shade = grid.astype(float)
            shade = (shade - lo) / (hi - lo) if hi > lo else np.full(shade.shape, 0.5)
            ax.imshow(shade, cmap="viridis", vmin=0, vmax=1, interpolation="nearest", aspect="equal")
            h, w = grid.shape                  # every axes spans the same number of cells per inch,
            ax.set_xlim((w - wide) / 2 - 0.5, (w + wide) / 2 - 0.5)     # so a cell is one size
            ax.set_ylim(tall - 0.5, -0.5)                               # everywhere in the row,
                                                                        # and sits under its title
            ax.set_frame_on(False)
            if grid.size <= NUMBERS_UP_TO:
                for (r, c), x in np.ndenumerate(grid):
                    ax.text(c, r, _cell_text(x), ha="center", va="center", fontsize=7,
                            color="black" if shade[r, c] > 0.55 else "white")
            ax.set_title(title, fontsize=8, family="monospace")
            ax.set_xticks([]); ax.set_yticks([])
        fig.tight_layout()
        figs.append(fig)
    if show and figs:
        plt.show()
    return figs
