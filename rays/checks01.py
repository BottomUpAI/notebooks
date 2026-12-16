"""Checks for the exercises in 01-a-line-from-a-parameter.

    import checks01 as check
    check.ex1(P)

Each check works the answer out afresh, on the notebook's own small tensors or on inputs it
makes itself. A check prints one line and never raises.
"""
import torch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: how every check reports, and where exercises get their names)


exercise = lesson.exercise

# The pretest at the top of the notebook (docs/predictions.md). Each question comes back as an exercise.
from predict import prediction  # noqa: E402

NB = "rays/01"
pre1 = prediction(NB, "pre-1", "quarter-of-segment", answer="b",
                  why="The step from L1 to L2 is L2 - L1, and a quarter of it is taken from L1. "
                      "(c) has the weights the wrong way round: it is three quarters of the way. As a blend, the quarter point is "
                      "0.75 * L1 + 0.25 * L2, more of the endpoint it is nearer to. "
                      "Sections 3 and 4, exercises 3 and 4.")
pre2 = prediction(NB, "pre-2", "u-at-screen", answer="b",
                  why="The x at parameter u is u * 4, and that is 1 at u = 1/4. Section 5, exercise 5.")
pre3 = prediction(NB, "pre-3", "stack-shape", answer="b",
                  why="stack makes a new axis in front to line the two up on: two points, each with three "
                      "coordinates. (a) is torch.cat, which joins end to end. Section 6, exercise 6.")
pre4 = prediction(NB, "pre-4", "every-direction-x", answer="b",
                  why="Positions go ray, point, coordinate: every ray (:), point 1 (the direction), "
                      "coordinate 0 (x). Section 8, exercises 7 and 8.")
pre5 = prediction(NB, "pre-5", "linspace-count", answer="b",
                  why="The third argument counts the numbers, and both ends are in: five numbers, four gaps "
                      "of 0.5. Section 10, exercise 10.")


def _labeled():
    """The notebook's labeled batch: cell (n, p, c) holds 100 * n + 10 * p + c."""
    return torch.tensor([[[100.0 * n + 10 * p + c for c in range(3)] for p in range(2)] for n in range(4)])


def _tensor(out, what="It"):
    """A hint when `out` isn't a tensor, else None."""
    if out is None:
        return f"{what} is None. Put your code in place of the ..."
    if not isinstance(out, torch.Tensor):
        return f"{what} should be a tensor, and is a {type(out).__name__}."
    return None


def _same(a, b):
    return tuple(a.shape) == tuple(b.shape) and torch.allclose(a.double(), b.double(), atol=1e-6)


def _shape(out, want, what="It"):
    """A hint when `out` isn't a tensor of shape `want`, else None."""
    hint = _tensor(out, what)
    if hint:
        return hint
    if tuple(out.shape) != tuple(want):
        return f"{what} has shape {tuple(out.shape)}; it should be {tuple(want)}."
    return None


def _number(v, what):
    """`v` as a plain number and a hint; the hint is None when it is one number."""
    if isinstance(v, torch.Tensor) and v.numel() != 1:
        return None, f"{what} should be one number, and has shape {tuple(v.shape)}."
    if isinstance(v, bool) or not isinstance(v, (int, float, torch.Tensor)):
        return None, f"{what} should be one number, and is a {type(v).__name__}."
    return float(v), None


def _show(t):
    return str([round(float(x), 3) for x in t.flatten().tolist()])


def _function(f, name):
    return None if callable(f) else f"{name} should be a function, and is a {type(f).__name__}."


# --- 1. A point on a line ---

@exercise(1, "point-on-line")
def ex1(P=...):
    """The point at u = 1.5 on the line through O = (1, 1) with step D = (2, 1)."""
    O, D = torch.tensor([1.0, 1.0]), torch.tensor([2.0, 1.0])
    hint = _shape(P, (2,), "P")
    if hint:
        return hint
    if _same(P, O + 1.5 * D):
        return None
    if _same(P, 1.5 * D):
        return f"That is 1.5 * D, {_show(P)}: one and a half steps from (0, 0). The steps start at O, so add O."
    if _same(P, 1.5 * (O + D)):
        return f"That is 1.5 * (O + D), {_show(P)}. Only the step is multiplied by u: O + 1.5 * D."
    if _same(P, O + D):
        return f"That is O + D, {_show(P)}, the point at u = 1. Take one and a half steps: 1.5 * D."
    return f"P is {_show(P)}; the point at u = 1.5 is {_show(O + 1.5 * D)}. Start at O and add 1.5 of the step D."


# --- 2. A ray ---

@exercise(2, "along")
def ex2(along=...):
    """along(O, D, u): the point O + u * D."""
    hint = _function(along, "along")
    if hint:
        return hint
    for O, D, u in [(torch.tensor([1.0, 1.0]), torch.tensor([2.0, 1.0]), 3.0),
                    (torch.tensor([0.0, -2.0, 5.0]), torch.tensor([1.0, 4.0, -1.0]), 0.5),
                    (torch.tensor([3.0, 0.0]), torch.tensor([-1.0, 2.0]), 0.0)]:
        got = along(O.clone(), D.clone(), u)
        hint = _shape(got, O.shape, f"along(O, D, {u})")
        if hint:
            return hint
        if _same(got, O + u * D):
            continue
        if _same(got, u * (O + D)):
            return f"With O = {_show(O)}, D = {_show(D)}, u = {u} it gives {_show(got)}, which is u * (O + D). Only D is multiplied by u."
        if _same(got, D + u * O):
            return f"With O = {_show(O)}, D = {_show(D)}, u = {u} it gives {_show(got)}, which is D + u * O. The start is O and the step is D."
        return f"With O = {_show(O)}, D = {_show(D)}, u = {u} it gives {_show(got)}; the point is {_show(O + u * D)}."
    return None


# --- 3. A segment ---

@exercise(3, "on-segment")
def ex3(on_segment=...):
    """on_segment(L1, L2, v): the point L1 + v * (L2 - L1)."""
    hint = _function(on_segment, "on_segment")
    if hint:
        return hint
    for L1, L2, v in [(torch.tensor([1.0, 3.0]), torch.tensor([5.0, 1.0]), 0.25),
                      (torch.tensor([1.0, 3.0]), torch.tensor([5.0, 1.0]), 1.0),
                      (torch.tensor([-2.0, 0.0, 1.0]), torch.tensor([4.0, 3.0, 1.0]), 0.5)]:
        got = on_segment(L1.clone(), L2.clone(), v)
        hint = _shape(got, L1.shape, f"on_segment(L1, L2, {v})")
        if hint:
            return hint
        if _same(got, L1 + v * (L2 - L1)):
            continue
        where = f"With L1 = {_show(L1)}, L2 = {_show(L2)}, v = {v} it gives {_show(got)}"
        if _same(got, L1 + v * L2):
            return f"{where}, which is L1 + v * L2. The step is the way from L1 to L2, which is L2 - L1, not L2 itself."
        if _same(got, L1 + v * (L1 - L2)):
            return f"{where}, which steps away from L2. The step from L1 toward L2 is L2 - L1."
        if _same(got, L2 + v * (L1 - L2)):
            return f"{where}, which starts at L2. v = 0 should give L1 and v = 1 should give L2."
        return f"{where}; the point is {_show(L1 + v * (L2 - L1))}."
    return None


# --- 4. The same point as a blend ---

@exercise(4, "blend")
def ex4(blend=...):
    """blend(L1, L2, v): the point (1 - v) * L1 + v * L2."""
    hint = _function(blend, "blend")
    if hint:
        return hint
    for L1, L2, v in [(torch.tensor([1.0, 3.0]), torch.tensor([5.0, 1.0]), 0.25),
                      (torch.tensor([1.0, 3.0]), torch.tensor([5.0, 1.0]), 0.0),
                      (torch.tensor([-2.0, 0.0, 1.0]), torch.tensor([4.0, 3.0, 1.0]), 0.75)]:
        got = blend(L1.clone(), L2.clone(), v)
        hint = _shape(got, L1.shape, f"blend(L1, L2, {v})")
        if hint:
            return hint
        if _same(got, (1 - v) * L1 + v * L2):
            continue
        where = f"With L1 = {_show(L1)}, L2 = {_show(L2)}, v = {v} it gives {_show(got)}"
        if _same(got, v * L1 + (1 - v) * L2):
            return f"{where}: the weights are the wrong way round. At v = 0 the point is L1, so L1 takes the weight 1 - v."
        if _same(got, L1 + v * L2):
            return f"{where}, which is L1 + v * L2. The two weights add to 1: L1 takes 1 - v and L2 takes v."
        return f"{where}; the point is {_show((1 - v) * L1 + v * L2)}."
    return None


# --- 5. Three coordinates and a screen ---

@exercise(5, "reach-screen")
def ex5(u_screen=...):
    """The u at which the ray from (0, 0, 0) with D3 = (4, 2, 0) has x = 1."""
    u, hint = _number(u_screen, "u_screen")
    if hint:
        return hint
    if abs(u - 0.25) < 1e-6:
        return None
    if abs(u - 4) < 1e-6:
        return "That is D3's x. At u = 4 the ray's x is 4 * 4 = 16. You want u * 4 = 1."
    if abs(u - 1) < 1e-6:
        return "At u = 1 the ray is at D3 itself, where x is 4. The screen is at x = 1: you want u * 4 = 1."
    if abs(u - 0.5) < 1e-6:
        return "At u = 0.5 the y is 1, and the x is 2. The screen is where x is 1: you want u * 4 = 1."
    return f"At u = {u:g} the ray's x is {4 * u:g}. The screen is where x is 1: you want u * 4 = 1."


# --- 6. One ray as one tensor ---

@exercise(6, "one-ray")
def ex6(ray=...):
    """O3 and D3 stacked into one tensor of shape (2, 3): origin first, then direction."""
    O3, D3 = torch.tensor([0.0, 0.0, 0.0]), torch.tensor([4.0, 2.0, 0.0])
    hint = _tensor(ray, "ray")
    if hint:
        return hint
    shape = tuple(ray.shape)
    if shape == (6,):
        return "Its shape is (6,): that is torch.cat, which joins them end to end. torch.stack makes a new axis: two points of three."
    if shape == (3, 2):
        return "Its shape is (3, 2): three rows of two. Stack along the first axis, so the two points are the rows."
    if shape != (2, 3):
        return f"Its shape is {shape}; it should be (2, 3): two points, three coordinates each."
    if _same(ray, torch.stack([D3, O3])):
        return "The direction is in row 0 and the origin in row 1. The origin goes first."
    if not _same(ray, torch.stack([O3, D3])):
        return f"Row 0 should be O3, {_show(O3)}, and row 1 should be D3, {_show(D3)}."
    return None


# --- 7. A batch of rays ---

@exercise(7, "one-slot")
def ex7(third_y=...):
    """The y of the direction of ray 2 in the labeled batch."""
    got, hint = _number(third_y, "third_y")
    if hint:
        return hint + " Give one position for each of the three axes."
    if got == 211:
        return None
    named = {201: "the y of ray 2's origin (point 0). The direction is point 1.",
             210: "the x of ray 2's direction. y is coordinate 1.",
             212: "the z of ray 2's direction. y is coordinate 1.",
             311: "from ray 3. Positions start at 0, so ray 2 is the third ray.",
             111: "from ray 1. The question asks for ray 2.",
             121: None}
    if named.get(int(got)) and got == int(got):
        return f"That is {int(got)}, {named[int(got)]}"
    return f"That is {got:g}. Each cell holds 100 * ray + 10 * point + coordinate, so the one you want reads 211."


# --- 8. A colon keeps an axis ---

@exercise(8, "slot-across")
def ex8(ys=...):
    """The y of every direction in the labeled batch: shape (4,)."""
    rays = _labeled()
    hint = _tensor(ys, "ys")
    if hint:
        return hint
    if _same(ys, rays[:, 1, 1]):
        return None
    if _same(ys, rays[:, 0, 1]):
        return f"Those are the y's of the origins, {_show(ys)}. The direction is point 1."
    if _same(ys, rays[:, 1, 0]):
        return f"Those are the x's of the directions, {_show(ys)}. y is coordinate 1."
    if _same(ys, rays[:, 1]):
        return "That is every direction whole, shape (4, 3). Add a third position to pick the y out of each."
    if _same(ys, rays[1, :, 1]) or _same(ys, rays[1, 1, :]):
        return f"That is {_show(ys)}, taken from ray 1 only. The colon goes on the ray axis, the first one, to keep every ray."
    if tuple(ys.shape) != (4,):
        return f"ys has shape {tuple(ys.shape)}; it should be (4,), one y for each ray."
    return f"ys is {_show(ys)}; the y of every direction is {_show(rays[:, 1, 1])}."


# --- 9. Writing into a slot ---

def _fan_base(fan, n, what="fan"):
    hint = _shape(fan, (n, 2, 3), what)
    if hint:
        return hint
    if fan[:, 0].abs().sum() != 0:
        return f"The origins, {what}[:, 0], should stay at zero. Something was written into point 0; the direction is point 1."
    return None


def _x_is_one(fan, what="fan"):
    xs = fan[:, 1, 0]
    if not _same(xs, torch.ones(len(fan))):
        if (xs == 0).all() and (fan[:, 1] == 1).any():
            return f"The x of every direction should be 1, and {what}[:, 1, 0] is all zeros. The 1s went into another coordinate; x is coordinate 0."
        return f"The x of every direction should be 1, and {what}[:, 1, 0] is {_show(xs)}."
    return None


@exercise(9, "set-x")
def ex9(fan=...):
    """A (4, 2, 3) tensor of zeros with the x of every direction set to 1."""
    hint = _fan_base(fan, 4)
    if hint:
        return hint
    if _same(fan[:, 1], torch.ones(4, 3)):
        return "Every coordinate of every direction is 1. Only x should be: give the third position too, fan[:, 1, 0]."
    hint = _x_is_one(fan)
    if hint:
        return hint
    if fan[:, 1, 1:].abs().sum() != 0:
        return "The y and z of each direction should still be zero."
    return None


# --- 10. Evenly spaced numbers ---

@exercise(10, "linspace-ends")
def ex10(marks=...):
    """Nine evenly spaced numbers from -2 to 2, both ends included."""
    want = torch.linspace(-2, 2, 9)
    hint = _tensor(marks, "marks")
    if hint:
        return hint
    if _same(marks, want):
        return None
    if marks.ndim == 1 and len(marks) == 8 and _same(marks, torch.arange(-2, 2, 0.5)):
        return "That has 8 numbers and stops at 1.5: torch.arange leaves the end out. torch.linspace includes both ends."
    if marks.ndim == 1 and len(marks) == 4:
        return f"That has 4 numbers, {_show(marks)}. The third argument counts the numbers, not the gap between them: 9 numbers make gaps of 0.5."
    if marks.ndim == 1 and len(marks) != 9:
        return f"That has {len(marks)} numbers; it should have 9. The third argument of torch.linspace is how many numbers to make."
    if marks.ndim != 1:
        return f"marks has shape {tuple(marks.shape)}; it should be (9,)."
    return f"marks is {_show(marks)}; it should run from -2 to 2 in steps of 0.5."


# --- 11. Writing a vector into a slot ---

@exercise(11, "fill-y")
def ex11(fan=...):
    """The fan from exercise 9 with the y of its directions set to four numbers from -1 to 1."""
    hint = _fan_base(fan, 4) or _x_is_one(fan)
    if hint:
        return hint + (" Run exercise 9's cell again first." if "x of every" in hint else "")
    want = torch.linspace(-1, 1, 4)
    ys, zs = fan[:, 1, 1], fan[:, 1, 2]
    if _same(ys, want) and zs.abs().sum() == 0:
        return None
    if _same(zs, want) and ys.abs().sum() == 0:
        return "The numbers went into z, coordinate 2. y is coordinate 1."
    if ys.abs().sum() == 0:
        return "The y of every direction, fan[:, 1, 1], is still zero. Assign the four numbers to that slot."
    if zs.abs().sum() != 0:
        return "The z of each direction should still be zero."
    return f"The y of the directions is {_show(ys)}; it should be {_show(want)}."


# --- 12. linspace straight into a slot ---

@exercise(12, "linspace-out")
def ex12(wide=...):
    """A (5, 2, 3) tensor of zeros whose directions have x = 1 and y from -3 to 3, written with out=."""
    hint = _fan_base(wide, 5, "wide") or _x_is_one(wide, "wide")
    if hint:
        return hint
    want = torch.linspace(-3, 3, 5)
    ys = wide[:, 1, 1]
    if ys.abs().sum() == 0:
        return "The y of every direction, wide[:, 1, 1], is still zero. Pass that slot as out= to torch.linspace."
    if not _same(ys, want):
        return f"The y of the directions is {_show(ys)}; it should be {_show(want)}."
    if wide[:, 1, 2].abs().sum() != 0:
        return "The z of each direction should still be zero."
    return None


# --- 13. A range in a slot ---

@exercise(13, "drop-z")
def ex13(flat=...):
    """The labeled batch without its z coordinate: shape (4, 2, 2)."""
    rays = _labeled()
    hint = _tensor(flat, "flat")
    if hint:
        return hint
    if _same(flat, rays[:, :, :2]):
        return None
    shape = tuple(flat.shape)
    if _same(flat, rays[:2]):
        return "That keeps rays 0 and 1 whole, shape (2, 2, 3): the range went on the first axis. Keep the first two axes with colons and put :2 on the third."
    if _same(flat, rays[:, :, 2]):
        return "That is the z of every point, shape (4, 2). 2 alone picks one coordinate; :2 keeps coordinates 0 and 1."
    if _same(flat, rays[:, :, 1:]):
        return "That keeps y and z. :2 keeps coordinates 0 and 1, which are x and y."
    if shape != (4, 2, 2):
        return f"flat has shape {shape}; it should be (4, 2, 2): every ray, both points, two coordinates."
    return "The shape is right and the numbers are not: it should hold the x and y of every point."


# --- 14. Three dots ---

@exercise(14, "drop-z-any")
def ex14(drop_z=...):
    """drop_z(x): x without its last coordinate, however many axes come before."""
    hint = _function(drop_z, "drop_z")
    if hint:
        return hint
    rays = _labeled()
    cases = [("one point, shape (3,)", rays[0, 0]), ("one ray, shape (2, 3)", rays[0]),
             ("a batch, shape (4, 2, 3)", rays), ("a batch of batches, shape (2, 2, 2, 3)", rays.reshape(2, 2, 2, 3))]
    for what, x in cases:
        try:
            got = drop_z(x.clone())
        except IndexError:
            return f"It raised IndexError on {what}: the index names more axes than that has. ... stands for however many there are."
        hint = _tensor(got, f"drop_z of {what}")
        if hint:
            return hint
        if _same(got, x[..., :2]):
            continue
        if x.ndim != 3 and x.ndim >= 2 and _same(got, x[:, :2]) or x.ndim == 4 and _same(got, x[:, :, :2]):
            return f"On {what} the result has shape {tuple(got.shape)}: the :2 landed on an axis in the middle. Write x[..., :2] so it always lands on the last one."
        return f"On {what} the result has shape {tuple(got.shape)}; it should be {tuple(x[..., :2].shape)}."
    return None


# --- 15. The camera and the screen ---

def _fan(got, n, y_limit, call):
    hint = _shape(got, (n, 2, 3), call)
    if hint:
        return hint
    if not got.dtype.is_floating_point:
        return f"{call} holds whole numbers (dtype {got.dtype}). torch.zeros makes floats; build on that."
    xs, ys, zs = got[:, 1].unbind(-1)
    want = torch.linspace(-y_limit, y_limit, n)
    if not _same(xs, torch.ones(n)):
        return f"In {call} the x of every direction should be 1, and is {_show(xs)}."
    if _same(zs, want) and ys.abs().sum() == 0:
        return f"In {call} the spread went into z, coordinate 2. This fan spreads in y, coordinate 1."
    if _same(ys, torch.linspace(0, y_limit, n)) and n > 1:
        return f"In {call} the y's run from 0 to {y_limit:g}. The screen runs from -y_limit to y_limit."
    if _same(ys, want.flip(0)) and n > 1:
        return f"In {call} the y's run from {y_limit:g} down to {-y_limit:g}. Ray 0 is the lowest: start at -y_limit."
    if not _same(ys, want):
        return f"In {call} the y of the directions is {_show(ys)}; it should be {_show(want)}."
    if zs.abs().sum() != 0:
        return f"In {call} the z of each direction should be zero."
    return None


@exercise(15, "make-fan")
def ex15(make_fan=...):
    """make_fan(num_pixels, y_limit): rays from the origin through a screen at x = 1, shape (num_pixels, 2, 3)."""
    hint = _function(make_fan, "make_fan")
    if hint:
        return hint
    for n, y in [(4, 1.0), (9, 0.5), (3, 2.0)]:
        call = f"make_fan({n}, {y})"
        got = make_fan(n, y)
        hint = _fan(got, n, y, call)
        if hint:
            return hint
        if got[:, 0].abs().sum() != 0:
            return f"In {call} every origin should be (0, 0, 0), and row 0 of some ray is not."
    return None


# --- 16. A camera somewhere else ---

@exercise(16, "make-fan-from")
def ex16(make_fan_from=...):
    """make_fan_from(eye, num_pixels, y_limit): the same fan with every origin at `eye`."""
    hint = _function(make_fan_from, "make_fan_from")
    if hint:
        return hint
    for eye, n, y in [(torch.tensor([-2.0, 0.0, 0.0]), 4, 1.0), (torch.tensor([1.0, 3.0, -1.0]), 5, 0.5)]:
        call = f"make_fan_from({_show(eye)}, {n}, {y})"
        kept = eye.clone()
        got = make_fan_from(eye, n, y)
        shape = _shape(got, (n, 2, 3), call)
        if shape:
            return shape
        origins = got[:, 0]
        if origins.abs().sum() == 0:
            return f"In {call} the origins are still zero. Write eye into point 0 of every ray: rays[:, 0]."
        if _same(got[:, 1], kept.expand(n, 3)):
            return f"In {call} eye was written into the directions, point 1. The origin is point 0."
        if not _same(origins, kept.expand(n, 3)):
            return f"In {call} every origin should be {_show(kept)}, and ray 0's is {_show(origins[0])}."
        hint = _fan(got, n, y, call)
        if hint:
            return hint + " A direction is a step, so it does not change when the eye moves."
        if not _same(eye, kept):
            return "It changed eye itself. Write eye into the rays and leave it as it was."
    return None


# --- 17. A shape hint ---

@exercise(17, "shape-hint")
def ex17(hint=...):
    """The shape string for: for each frame, for each ray, two points, each with three coordinates."""
    if not isinstance(hint, str):
        return f"hint should be a string like \"n 2 3\", and is a {type(hint).__name__}."
    words = hint.replace(",", " ").split()
    if "," in hint:
        return "Separate the axes with spaces, not commas: \"n 2 3\"."
    if len(words) == 3:
        return "That names three axes. There are four here: one for frames, one for rays, then the 2 and the 3."
    if len(words) != 4:
        return f"That names {len(words)} axes; there are four: frames, rays, then the 2 and the 3."
    if words[2:] != ["2", "3"]:
        return f"The last two axes have fixed lengths, so they are written as the numbers 2 and 3, and yours end with {' '.join(words[2:])}."
    if words[0].isdigit() or words[1].isdigit():
        return "The first two axes can be any length, so each gets a name, not a number."
    if words[0] == words[1]:
        return "The first two axes have the same name, which says they must be the same length. Give them different names."
    return None
