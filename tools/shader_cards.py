"""Shader cards: he writes WGSL, and the picture it draws is compared with the reference's.

The notebooks in shaders/ check a shader by rendering it on the GPU (shaders/gpu.py) and
comparing the picture with one worked out another way. A card does the same with two
shaders: his and the card's own, rendered at the sizes and times the card names. Any
shader that draws the same picture passes, whatever it is called and however it is laid out.

The cards use the cell cards' note type (exec-cell-v1), with their own tag and deck:

    Front      the task, in the small Markdown the cell cards use.
    Setup      WGSL the card gives him (a helper such as inside_circle), or nothing. It is
               shown under the question and put before his answer and before the reference.
    Solution   the reference WGSL: `fn shade(pos: vec2f) -> vec3f`, and any helper it needs.
    Tests      the renders to compare, one per line: `height width`, or `height width time`.
    Variants   optional JSON list of {front, setup, solution, tests}: other instances, each
               with its own reference (a variant draws a different picture).

Drilled in cells (tools/drill.ipynb), the `shader` kind. The rules of a review are in
tools/drill_core.py. A shader that doesn't parse, or uses a name that isn't defined, is a
typo and isn't counted, as on the Python cards. One the compiler refuses for any other reason (the
wrong type or number of arguments, assigning to a `let`) is a miss, logged as "CompileError".
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field, replace

import exec_cards
import paths
import scale
from drill_core import BrokenCard, Kind, Verdict

MODEL = "exec-cell-v1"            # the cell cards' note type (tools/cell_cards.py)
WGSL_TAG = "exec::wgsl"
SHADER_DECK = "Boot Camp::Graphics"
COLOR_STEP = 1.5 / 255            # two colors this close are the same color (shaders/checks02.py)
EDGE_SHARE = 1000                 # and one pixel in this many may differ: a hard edge lands a little differently
SLIP = "SyntaxError"              # what a typo in a shader is logged as (card_times.SLIPS)


@dataclass
class ShaderCard:
    card_id: int
    front: str
    # Hidden from repr: Jupyter displays return values, and these are the answer.
    setup: str = field(repr=False)
    solution: str = field(repr=False)
    tests: str = field(repr=False)
    notes: str = field(repr=False)
    variants: list = field(default_factory=list, repr=False)
    rating: int | None = None


# ---------- The GPU ----------


def _gpu():
    """shaders/gpu.py, which the shader notebooks use."""
    folder = str(paths.REPO / "shaders")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import gpu
    return gpu


def _render(code: str, height: int, width: int, time: float = 0.0):
    return _gpu().render(code, height, width, time=time)


def _gpu_problem() -> str:
    """Why shaders can't be rendered on this machine right now, or "" when they can."""
    try:
        _gpu()._get_device()
    except ImportError as e:
        return f"wgpu isn't installed ({e.name})"
    except Exception as e:      # no adapter, a driver that refuses: whatever it is, the cards wait
        return f"no GPU to render on ({str(e).splitlines()[0] if str(e) else type(e).__name__})"
    return ""


TYPO = ("expected ", "no definition in scope for identifier", "unknown type")   # how wgpu's parser words a typo


def is_typo(error: Exception) -> bool:
    """Whether a shader was refused for how it was typed: it doesn't parse, or a name isn't defined.
    A wrong type or number of arguments is something else, though the parser reports some of those."""
    m = re.search(r"^\s*Shader '[^']*' parsing error: (.*)$", str(error), re.M)
    return bool(m) and m.group(1).startswith(TYPO)


def _invalid(error: Exception) -> str:
    """What a shader that parses but isn't valid did wrong: wgpu's last reason, with the line of code it
    points at. "" when the error isn't of that sort."""
    text = str(error)
    if not re.search(r"^\s*Shader validation error: ", text, re.M):
        return ""
    reasons = re.findall(r"^\s*= (.+)$", text, re.M)
    if not reasons:
        return ""
    why = reasons[-1].strip()
    if "does not match the declared return type" in why:
        why = "What the function returns is not the type it declares"
    elif why == "Abstract types may only appear in constant expressions":
        why += " (often an integer and a float in one operation: convert with f32(...))"
    source = ""
    for line in text.splitlines():
        numbered = re.match(r"\s*\d+ │ ?(.*)$", line)
        if numbered:
            source = numbered.group(1).lstrip("│╭ ").strip()
        elif "^" in line and "╰" not in line:
            return f"{why}, at `{source}`"
    return why


def compile_error(error: Exception, given_lines: int = 0) -> str:
    """What a wgpu validation error says is wrong, and the line and column of his shader it names.
    `given_lines` is how many lines the card put before his, which are taken off the line number."""
    lines = [line.strip() for line in str(error).splitlines() if line.strip()]
    said = [line for line in lines if "error" in line.lower() and "validation error" not in line.lower()]
    what = re.sub(r"^Shader '[^']*' (parsing )?error: ", "", (said or lines or ["unknown error"])[0])
    what = _invalid(error) or what
    where = re.search(r"wgsl:(\d+):(\d+)", str(error))
    if not where:
        return what
    line, column = int(where.group(1)), int(where.group(2))
    if line <= given_lines:
        return f"{what} (line {line}, column {column} of what the card gives)"
    return f"{what} (line {line - given_lines}, column {column})"


# ---------- Checking ----------


def renders(tests: str) -> list[tuple[int, int, float]]:
    """A card's Tests field as (height, width, time) renders. ValueError if it names none."""
    out = []
    for line in tests.splitlines():
        parts = line.split()
        if not parts:
            continue
        if len(parts) not in (2, 3):
            raise ValueError(f"a render is `height width` or `height width time`, not {line.strip()!r}")
        out.append((int(parts[0]), int(parts[1]), float(parts[2]) if len(parts) == 3 else 0.0))
    if not out:
        raise ValueError("no renders: the card says nowhere how large a picture to compare")
    return out


def whole(setup: str, code: str) -> str:
    """The shader that is rendered: what the card gives, then what was written."""
    return f"{setup.strip()}\n{code.strip()}" if setup.strip() else code.strip()


def differing(mine, target) -> int:
    """How many pixels have a different color in the two pictures."""
    import numpy as np
    return int((np.abs(np.asarray(mine) - np.asarray(target)).max(axis=-1) > COLOR_STEP).sum())


def same_picture(mine, target) -> bool:
    return differing(mine, target) <= (target.shape[0] * target.shape[1]) // EDGE_SHARE


def reference_pictures(card) -> list:
    """The reference rendered at each of the card's renders. BrokenCard if it can't be."""
    try:
        return [_render(whole(card.setup, card.solution), h, w, time) for h, w, time in renders(card.tests)]
    except ValueError as e:
        raise BrokenCard(f"Card {card.card_id}: {e}") from None
    except Exception as e:
        raise BrokenCard(f"Card {card.card_id}: its reference shader doesn't render ({compile_error(e)})") from None


def check(card, answer: str) -> Verdict:
    """Render his shader where the card says and compare each picture with the reference's."""
    try:
        wanted = list(zip(renders(card.tests), reference_pictures(card)))
    except BrokenCard as e:
        return Verdict("undecided", str(e))
    for (height, width, time), target in wanted:
        try:
            mine = _render(whole(card.setup, answer), height, width, time)
        except (OSError, MemoryError) as e:
            return Verdict("undecided", f"the GPU didn't render it: {e}")
        except Exception as e:
            given = len(card.setup.strip().splitlines())
            said = f"The shader did not run. {compile_error(e, given)}"
            return Verdict("typo", said, log=SLIP) if is_typo(e) else Verdict("failed", said, log="CompileError")
        if not same_picture(mine, target):
            when = f", at time {time:g}" if time else ""
            return Verdict("failed", f"{differing(mine, target):,} of {height * width:,} pixels differ from the card's picture "
                                     f"({height} tall and {width} wide{when}).", detail=(mine, target))
    return Verdict("passed")


def show_pictures(mine, target) -> None:
    """In Jupyter, his picture beside the card's."""
    if not exec_cards.in_jupyter():
        return
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(7, 2.4))
    for ax, picture, title in zip(axes, (mine, target), ("yours", "the card's")):
        ax.imshow(picture, vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(title, fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
    plt.show()


# ---------- The kind ----------


def _variants(card_id: int, raw: str) -> list:
    if not raw:
        return []
    try:
        vs = json.loads(raw)
    except ValueError:
        print(f"Card {card_id}: its Variants field isn't valid JSON; drilling it without variants.")
        return []
    good = [v for v in vs if isinstance(v, dict) and VARIANT_NEEDS <= v.keys()] if isinstance(vs, list) else []
    if len(good) != (len(vs) if isinstance(vs, list) else 1):
        print(f"Card {card_id}: skipping variants without front, solution and tests.")
    return good


VARIANT_NEEDS = {"front", "solution", "tests"}
BASE = f'"deck:{SHADER_DECK}" note:{MODEL} tag:{WGSL_TAG}'    # the deck term is quoted whole: it holds spaces and colons


def _ratings(infos: list) -> dict:
    notes = [c["note"] for c in infos if "note" in c]
    if not notes:
        return {}
    try:
        return {n["noteId"]: scale.from_tags(n.get("tags", [])) for n in exec_cards.anki("notesInfo", notes=notes) if n}
    except Exception:      # a rating is a label: the drill starts without it
        return {}


class ShaderKind(Kind):
    """WGSL cards. A pass is the same picture as the reference at every render the card names."""
    key = log_name = rules = "shader"

    def due(self, new: int = 0) -> list:
        ids = exec_cards.due_now(BASE)
        if new:
            # A new card waits for its notebook (tools/card_hold.py).
            ids += exec_cards.released(exec_cards.new_ids(BASE), self.key)[:new]
        if not ids:
            return []
        infos = exec_cards.anki("cardsInfo", cards=ids)
        ratings = _ratings(infos)
        out = []
        for c in infos:
            f = {k: exec_cards.decode(v["value"]) for k, v in c["fields"].items()}
            out.append(ShaderCard(c["cardId"], f["Front"], f.get("Setup", ""), f["Solution"], f["Tests"], f.get("Notes", ""),
                                  _variants(c["cardId"], f.get("Variants", "")), ratings.get(c.get("note"))))
        return out

    def unseen(self) -> int:
        return len(exec_cards.new_ids(BASE))

    def unavailable(self) -> str:
        return _gpu_problem()

    def present(self, card, rng):
        """The card or one of its variants. The reference is rendered now, so a card that can't
        be checked is dropped before he writes anything."""
        v = rng.choice([None, *card.variants])
        shown = card if v is None else replace(card, front=v["front"], setup=v.get("setup", ""),
                                               solution=v["solution"], tests=v["tests"])
        reference_pictures(shown)
        return shown

    def front(self, card) -> str:
        given = card.setup.strip()
        return card.front if not given else f"{card.front}\n\nGiven, already in your shader:\n\n```wgsl\n{given}\n```"

    def is_multiline(self, card) -> bool:
        return True

    def check(self, card, answer: str) -> Verdict:
        return check(card, answer)

    def on_miss(self, card, v: Verdict) -> None:
        if v.detail is not None:
            show_pictures(*v.detail)

    def answer_text(self, card) -> str:
        return card.solution

    def explain_parts(self, card) -> tuple[str, str, str, str]:
        return card.front, card.solution, card.notes, card.setup


# ---------- Drafts ----------


def is_shader_drafts(drafts) -> bool:
    """Whether a draft file is in this format: the cell cards' keys, with renders where their tests are."""
    def one(d) -> bool:
        if not (isinstance(d, dict) and {"front", "solution", "tests"} <= d.keys() and isinstance(d["tests"], str)):
            return False
        try:
            return bool(renders(d["tests"]))
        except ValueError:
            return False
    return isinstance(drafts, list) and bool(drafts) and all(one(d) for d in drafts)


def _pictures(form: dict) -> tuple[list, str]:
    """(the reference's pictures, "") or ([], why they can't be made)."""
    try:
        sizes = renders(form.get("tests") or "")
    except ValueError as e:
        return [], f"renders: {e}"
    try:
        return [_render(whole(form.get("setup") or "", form["solution"]), h, w, time) for h, w, time in sizes], ""
    except Exception as e:
        return [], f"reference does not render: {compile_error(e)}"


def problems(drafts: list) -> list[str]:
    """Every reason this file can't be added, one line each; empty when it can. Needs the GPU, not Anki."""
    out, seen = [], {}
    for i, d in enumerate(drafts, 1):
        name = f"card {i} ({(d.get('front') or '').strip()[:50] or 'no front'})"
        front = (d.get("front") or "").strip()
        if front in seen:
            out.append(f"{name}: same front as card {seen[front]}")
            continue
        seen[front] = i
        if not d.get("nb"):
            out.append(f"{name}: no nb (the notebook that introduces it, like shaders/02)")
        if "\n" in (d.get("notes") or "").strip():
            out.append(f"{name}: notes must be one line")
        if not front or not (d.get("solution") or "").strip():
            out.append(f"{name}: needs front, solution and tests")
            continue
        mine, why = _pictures(d)
        if why:
            out.append(f"{name}: {why}")
            continue
        if all(not p.any() for p in mine):
            out.append(f"{name}: the reference's picture is all black, so a shader that draws nothing would pass")
        for n, v in enumerate(d.get("variants") or [], 1):
            if not (isinstance(v, dict) and VARIANT_NEEDS <= v.keys()):
                out.append(f"{name}: variant {n} needs front, solution and tests")
                continue
            theirs, why = _pictures(v)
            if why:
                out.append(f"{name}: variant {n}, {why}")
            elif len(theirs) == len(mine) and all(a.shape == b.shape and same_picture(a, b) for a, b in zip(theirs, mine)):
                out.append(f"{name}: variant {n} draws the same picture as the card, so it asks nothing new")
    return out
