"""The rays notebooks (ARENA 0.1's preparation, docs/ml.md): each likely wrong answer gets its own message, and exercise cells are handed over unrun.

The checks that every ML notebook shares (shown solutions pass, no check raises, names are declared) are in
test_ml_atoms.py and test_lesson_files.py, which pick these notebooks up through tracker.SUBJECTS.
"""
import json

import pytest

pytest.importorskip("torch")
import torch  # noqa: E402

from test_ml_atoms import CHECK, EXERCISE, ROOT, STARTED, _checks, _verdict  # noqa: E402

NOTEBOOKS = sorted((ROOT / "rays").glob("[0-9][0-9]-*.ipynb"))
O, D = torch.tensor([1.0, 1.0]), torch.tensor([2.0, 1.0])
O3, D3 = torch.zeros(3), torch.tensor([4.0, 2.0, 0.0])
RAYS = torch.tensor([[[100.0 * n + 10 * p + c for c in range(3)] for p in range(2)] for n in range(4)])


def _c01():
    return _checks(ROOT / "rays" / "01-a-line-from-a-parameter.ipynb")


def _zeros(n, x=None, y=None, z=None, origin=None):
    """A fan of n rays built slot by slot, so each wrong answer below reads as what was written where."""
    rays = torch.zeros((n, 2, 3))
    for slot, value in ((0, x), (1, y), (2, z)):
        if value is not None:
            rays[:, 1, slot] = value
    if origin is not None:
        rays[:, 0] = origin
    return rays


def test_there_are_notebooks():
    assert NOTEBOOKS


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_exercise_and_check_cells_are_handed_over_unrun(path):
    """No saved output can give an answer away: exercise cells and their check cells have none."""
    if path.stem in STARTED:
        pytest.skip("started: the cells hold his answers and their results")
    for cell in json.loads(path.read_text())["cells"]:
        src = "".join(cell["source"])
        if cell["cell_type"] == "code" and (EXERCISE.search(src) or CHECK.search(src)):
            assert cell["outputs"] == [] and cell["execution_count"] is None, src


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_the_notebook_names_its_sources_near_the_top(path):
    first = "".join(json.loads(path.read_text())["cells"][0]["source"])
    assert "**Sources:**" in first


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_no_cell_kept_an_error(path):
    for cell in json.loads(path.read_text())["cells"]:
        assert not any(o.get("output_type") == "error" for o in cell.get("outputs", [])), "".join(cell["source"])


# --- notebook 1: what each check says to the likely wrong answer ---

WRONG_VALUES = [
    (1, 1.5 * D, "The steps start at O"),
    (1, 1.5 * (O + D), "Only the step is multiplied"),
    (1, O + D, "the point at u = 1"),
    (1, [4.0, 2.5], "should be a tensor"),
    (5, 4.0, "That is D3's x"),
    (5, 1.0, "at D3 itself"),
    (5, 0.5, "the x is 2"),
    (5, D3, "should be one number"),
    (6, torch.cat([O3, D3]), "torch.cat"),
    (6, torch.stack([O3, D3], dim=1), "three rows of two"),
    (6, torch.stack([D3, O3]), "The origin goes first"),
    (7, RAYS[2, 0, 1], "origin (point 0)"),
    (7, RAYS[2, 1, 0], "the x of ray 2's direction"),
    (7, RAYS[3, 1, 1], "Positions start at 0"),
    (7, RAYS[2, 1], "one position for each of the three axes"),
    (8, RAYS[:, 0, 1], "y's of the origins"),
    (8, RAYS[:, 1, 0], "x's of the directions"),
    (8, RAYS[:, 1], "every direction whole"),
    (8, RAYS[1, :, 1], "from ray 1 only"),
    (9, _zeros(4, x=1, y=1, z=1), "Only x should be"),
    (9, _zeros(4, y=1), "x is coordinate 0"),
    (9, _zeros(4, x=1, origin=torch.tensor([1.0, 0.0, 0.0])), "origins"),
    (9, torch.zeros((3, 2, 3)), "(4, 2, 3)"),
    (10, torch.arange(-2, 2, 0.5), "leaves the end out"),
    (10, torch.linspace(-2, 2, 4), "counts the numbers"),
    (10, torch.linspace(-2, 2, 5), "how many numbers to make"),
    (11, _zeros(4, x=1), "still zero"),
    (11, _zeros(4, x=1, z=torch.linspace(-1, 1, 4)), "went into z"),
    (11, _zeros(4, y=torch.linspace(-1, 1, 4)), "Run exercise 9's cell again"),
    (12, _zeros(5, x=1), "out="),
    (12, _zeros(5, x=1, y=torch.linspace(-1, 1, 5)), "it should be"),
    (13, RAYS[:2], "range went on the first axis"),
    (13, RAYS[:, :, 2], "2 alone picks one coordinate"),
    (13, RAYS[:, :, 1:], "keeps y and z"),
    (17, "frames, rays, 2, 3", "not commas"),
    (17, "rays 2 3", "three axes"),
    (17, "frames rays points dims", "written as the numbers 2 and 3"),
    (17, "4 9 2 3", "gets a name"),
    (17, "n n 2 3", "different names"),
    (17, ("frames", "rays", 2, 3), "should be a string"),
]


@pytest.mark.parametrize("n, answer, says", WRONG_VALUES, ids=[f"ex{n}: {says}" for n, _, says in WRONG_VALUES])
def test_a_wrong_value_gets_its_named_message(n, answer, says, capsys):
    out = _verdict(getattr(_c01(), f"ex{n}"), answer, capsys=capsys)
    assert out.startswith(f"Exercise {n}: not yet.") and says in out, out


def _fan(n, y):
    rays = torch.zeros((n, 2, 3))
    rays[:, 1, 0] = 1
    rays[:, 1, 1] = torch.linspace(-y, y, n)
    return rays


def _changes_eye(eye, n, y):
    rays = _fan(n, y)
    rays[:, 0] = eye
    eye += 1
    return rays


WRONG_FUNCTIONS = [
    (2, lambda O, D, u: u * (O + D), "Only D is multiplied"),
    (2, lambda O, D, u: D + u * O, "The start is O"),
    (2, lambda O, D, u: (O + u * D).tolist(), "should be a tensor"),
    (3, lambda a, b, v: a + v * b, "not L2 itself"),
    (3, lambda a, b, v: a + v * (a - b), "steps away from L2"),
    (3, lambda a, b, v: b + v * (a - b), "starts at L2"),
    (4, lambda a, b, v: v * a + (1 - v) * b, "wrong way round"),
    (4, lambda a, b, v: a + v * b, "add to 1"),
    (14, lambda x: x[:, :, :2], "IndexError"),
    (14, lambda x: x[:, :2], "IndexError"),
    (14, lambda x: x[:2], "it should be"),
    (15, lambda n, y: _zeros(n, x=1, z=torch.linspace(-y, y, n)), "went into z"),
    (15, lambda n, y: _zeros(n, x=1, y=torch.linspace(0, y, n)), "from 0 to"),
    (15, lambda n, y: _zeros(n, x=1, y=torch.linspace(y, -y, n)), "Ray 0 is the lowest"),
    (15, lambda n, y: _zeros(n, y=torch.linspace(-y, y, n)), "should be 1"),
    (15, lambda n, y: _fan(n, y)[:, 1], "it should be (4, 2, 3)"),
    (15, lambda n, y: _fan(n, y).long(), "whole numbers"),
    (15, lambda n, y: _zeros(n, x=1, y=torch.linspace(-y, y, n), origin=torch.ones(3)), "(0, 0, 0)"),
    (16, lambda eye, n, y: _fan(n, y), "origins are still zero"),
    (16, lambda eye, n, y: _zeros(n, origin=eye, x=eye[0], y=eye[1], z=eye[2]), "point 1"),
    (16, lambda eye, n, y: _zeros(n, origin=eye, x=1 + eye[0], y=torch.linspace(-y, y, n) + eye[1], z=eye[2]), "A direction is a step"),
    (16, _changes_eye, "changed eye itself"),
]


@pytest.mark.parametrize("n, answer, says", WRONG_FUNCTIONS, ids=[f"ex{n}: {says}" for n, _, says in WRONG_FUNCTIONS])
def test_a_wrong_function_gets_its_named_message(n, answer, says, capsys):
    out = _verdict(getattr(_c01(), f"ex{n}"), answer, capsys=capsys)
    assert out.startswith(f"Exercise {n}: not yet.") and says in out, out


def test_out_and_plain_assignment_both_pass_exercise_12(capsys):
    """The check can't see how the slot was filled, so it accepts either way of filling it."""
    assert _verdict(_c01().ex12, _zeros(5, x=1, y=torch.linspace(-3, 3, 5)), capsys=capsys) == "Exercise 12: correct."


# --- notebook 2: what each check says to the likely wrong answer ---

def _c02():
    return _checks(ROOT / "rays" / "02-where-two-lines-meet.ipynb")


O2, D2 = torch.tensor([0.0, 0.0]), torch.tensor([2.0, 1.0])
L1, L2 = torch.tensor([1.0, 3.0]), torch.tensor([3.0, -1.0])
A2 = torch.stack([D2, L1 - L2], dim=-1)

WRONG_VALUES_02 = [
    (1, (O2 + 1.0 * D2) - (L1 + 0.5 * L2), "not L2"),
    (1, (O2 + 0.5 * D2) - (L1 + 1.0 * (L2 - L1)), "swapped"),
    (3, 1.0 * A2[0] + 0.5 * A2[1], "adds the rows"),
    (4, A2.T, "rows of A"),
    (4, torch.cat([D2, L1 - L2]), "torch.cat"),
    (4, torch.stack([D2, L2 - L1], dim=-1), "L1 - L2"),
    (5, torch.linalg.solve(A2.T, L1 - O2), "swapped"),
    (5, torch.linalg.solve(torch.stack([D2, L2 - L1], dim=-1), L1 - O2), "L1 - L2"),
]


@pytest.mark.parametrize("n, answer, says", WRONG_VALUES_02, ids=[f"ex{n}: {says}" for n, _, says in WRONG_VALUES_02])
def test_a_wrong_value_in_02_gets_its_named_message(n, answer, says, capsys):
    out = _verdict(getattr(_c02(), f"ex{n}"), answer, capsys=capsys)
    assert out.startswith(f"Exercise {n}: not yet.") and says in out, out


def test_02_exercise_2_names_each_sign_slip(capsys):
    ex2 = _c02().ex2
    assert "changes its sign" in _verdict(ex2, L2 - L1, L1 - O2, capsys=capsys)
    assert "O - L1" in _verdict(ex2, L1 - L2, O2 - L1, capsys=capsys)


def _system_rows(O, D, L1, L2):
    return torch.stack([D, L1 - L2]), L1 - O


def _meets_unguarded(O, D, L1, L2):
    """Right everywhere except that it calls solve on parallel lines."""
    u, v = torch.linalg.solve(torch.stack([D, L1 - L2], dim=-1), L1 - O).tolist()
    return u >= 0 and 0 <= v <= 1


WRONG_FUNCTIONS_02 = [
    (6, _system_rows, "rows of A"),
    (6, lambda O, D, L1, L2: (torch.stack([D, L2 - L1], dim=-1), L1 - O), "L2 - L1"),
    (6, lambda O, D, L1, L2: (torch.stack([D, L1 - L2], dim=-1), O - L1), "O - L1"),
    (6, lambda O, D, L1, L2: torch.stack([D, L1 - L2], dim=-1), "two things"),
    (7, lambda x: x[0] >= 0 and 0 <= x[1] <= 1, "tensor"),
    (7, lambda x: x[0].item() >= 0 and x[1].item() >= 0, "past L2"),
    (7, lambda x: x[0].item() > 0 and 0 < x[1].item() < 1, "The ends count"),
    (8, lambda M: (M[0, 1] * M[1, 0] - M[0, 0] * M[1, 1]).item(), "wrong sign"),
    (8, lambda M: (M[0, 0] * M[1, 1] + M[0, 1] * M[1, 0]).item(), "adds the two products"),
    (9, lambda A: torch.linalg.det(A).item() == 0, "tolerance"),
    (9, lambda A: torch.linalg.det(A).item() < 1e-6, "Compare the size"),
    (9, lambda A: abs(torch.linalg.det(A)) < 1e-6, "tensor"),
    (10, _meets_unguarded, "singular"),
]


@pytest.mark.parametrize("n, answer, says", WRONG_FUNCTIONS_02, ids=[f"ex{n}: {says}" for n, _, says in WRONG_FUNCTIONS_02])
def test_a_wrong_function_in_02_gets_its_named_message(n, answer, says, capsys):
    out = _verdict(getattr(_c02(), f"ex{n}"), answer, capsys=capsys)
    assert out.startswith(f"Exercise {n}: not yet.") and says in out, out


def test_02_exercise_10_catches_a_test_of_u_alone(capsys):
    def meets(O, D, L1, L2):
        A = torch.stack([D, L1 - L2], dim=-1)
        if abs(torch.linalg.det(A).item()) < 1e-6:
            return False
        return torch.linalg.solve(A, L1 - O)[0].item() >= 0
    out = _verdict(_c02().ex10, meets, capsys=capsys)
    assert out.startswith("Exercise 10: not yet.") and "stops short" in out, out
