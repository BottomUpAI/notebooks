import pytest

np = pytest.importorskip("numpy")

import tensor_view as tv


def ns():
    logp = np.arange(40, dtype=float).reshape(4, 10)
    return {"np": np, "logp": logp, "y": np.array([1, 0, 3, 2]), "n": 4, "f": len}


def shapes(steps):
    return [(s.text, np.shape(s.value)) for s in steps]


def test_trace_lists_each_array_step_inside_out():
    steps, error = tv.trace("-logp[:, y].mean()", ns())
    assert error == ""
    assert shapes(steps) == [
        ("logp", (4, 10)), ("y", (4,)), ("logp[:, y]", (4, 4)),
        ("logp[:, y].mean()", ()), ("-logp[:, y].mean()", ()),
    ]


def test_trace_shows_the_paired_pick_as_one_value_per_row():
    steps, _ = tv.trace("-logp[range(y.shape[0]), y].mean()", ns())
    assert ("logp[range(y.shape[0]), y]", (4,)) in shapes(steps)
    assert all(tv.is_array(s.value) for s in steps)        # range(...) and y.shape[0] are left out


def test_trace_shows_a_broadcast_that_crosses():
    out = {"out": np.arange(40).reshape(4, 10), "y": np.array([9, 9, 9, 9])}
    steps, _ = tv.trace("(out.argmax(axis=1) == y[:, None]).mean()", out)
    assert ("y[:, None]", (4, 1)) in shapes(steps)
    assert ("out.argmax(axis=1) == y[:, None]", (4, 4)) in shapes(steps)


def test_a_name_used_twice_is_listed_once():
    steps, _ = tv.trace("y + y", ns())
    assert [s.text for s in steps] == ["y", "y + y"]


def test_the_whole_expression_is_kept_even_when_it_is_not_an_array():
    steps, _ = tv.trace("f(y)", ns())
    assert steps[-1].text == "f(y)" and steps[-1].value == 4


def test_an_error_keeps_the_steps_before_it():
    steps, error = tv.trace("logp[:, y] + np.ones(3)", ns())
    assert "ValueError" in error
    assert shapes(steps)[:3] == [("logp", (4, 10)), ("y", (4,)), ("logp[:, y]", (4, 4))]


def test_what_cannot_be_parsed_is_an_error_not_a_crash():
    assert tv.trace("logp[", ns()) == ([], tv.trace("logp[", ns())[1])
    assert "SyntaxError" in tv.trace("logp[", ns())[1]


def test_each_step_runs_once():
    calls = []
    space = {"bump": lambda: calls.append(1) or np.zeros(2)}
    tv.trace("bump() + bump()", space)
    assert len(calls) == 2


def test_lambdas_and_comprehensions_are_not_traced_inside():
    steps, error = tv.trace("np.stack([logp[i] for i in range(2)])", ns())
    assert error == "" and steps[-1].value.shape == (2, 10)
    assert "logp[i]" not in [s.text for s in steps]


def test_the_namespace_is_left_alone():
    space = ns()
    before = set(space)
    tv.trace("logp.sum()", space)
    assert set(space) == before


def test_lines_align_and_name_shape_and_dtype():
    steps, _ = tv.trace("(logp[:, y] > 3).mean()", ns())
    out = tv.lines(steps)
    assert out[0].split() == ["logp", "(4,", "10)", "float64"]
    assert any(line.endswith("(4, 4) bool") for line in out)
    assert len({line.index("(") for line in out[:2]}) == 1      # one column of shapes


def test_lines_can_show_small_values():
    out = tv.lines([tv.Step("y", np.array([1, 0, 3, 2]))], values=True)
    assert out == ["y  (4,) int64", "    [1 0 3 2]"]
    big = tv.lines([tv.Step("x", np.zeros((30, 30)))], values=True)
    assert len(big) == 1


def test_inputs_are_what_the_setup_built():
    space = {}
    exec("import numpy as np\nrng = np.random.default_rng(0)\nout = np.zeros((4, 10))\ny = np.arange(4)\nk = 3", space)
    assert [s.text for s in tv.inputs(space)] == ["out", "y", "k"]


def test_torch_tensors_are_traced_too():
    torch = pytest.importorskip("torch")
    space = {"out": torch.arange(40.).reshape(4, 10), "y": torch.tensor([9, 9, 9, 9])}
    steps, error = tv.trace("(out.argmax(dim=1) == y).float().mean()", space)
    assert error == ""
    assert tv.lines(steps)[-1].endswith("() float32")
    assert any(line.endswith("(4,) bool") for line in tv.lines(steps))


# ---------- Pictures ----------


@pytest.fixture
def plt():
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    yield plt
    plt.close("all")


def titles(figs):
    return [ax.get_title() for fig in figs for ax in fig.axes]


def test_a_vector_is_a_row_and_a_column_is_a_column(plt):
    figs = tv.draw([tv.Step("y", np.arange(4)), tv.Step("y[:, None]", np.arange(4)[:, None])], show=False)
    row, col = figs[0].axes
    assert row.images[0].get_array().shape == (1, 4)
    assert col.images[0].get_array().shape == (4, 1)
    assert "(4,)" in row.get_title() and "(4, 1)" in col.get_title()     # the true shape, not the drawn one


def test_small_grids_carry_their_numbers(plt):
    figs = tv.draw([tv.Step("y", np.array([1, 0, 3, 2]))], show=False)
    assert [t.get_text() for t in figs[0].axes[0].texts] == ["1", "0", "3", "2"]
    figs = tv.draw([tv.Step("m", np.array([[True, False]]))], show=False)
    assert [t.get_text() for t in figs[0].axes[0].texts] == ["T", "F"]


def test_a_scalar_is_one_cell(plt):
    figs = tv.draw([tv.Step("loss", np.float64(2.5))], show=False)
    assert figs[0].axes[0].images[0].get_array().shape == (1, 1)
    assert figs[0].axes[0].texts[0].get_text() == "2.5"


def test_three_dimensions_are_drawn_as_slices(plt):
    figs = tv.draw([tv.Step("x", np.arange(24).reshape(2, 3, 4))], show=False)
    assert len(figs[0].axes) == 2
    assert all(ax.images[0].get_array().shape == (3, 4) for ax in figs[0].axes)
    assert "(2, 3, 4)" in titles(figs)[0] and "[0]" in titles(figs)[0] and "[1]" in titles(figs)[1]


def test_what_cannot_be_drawn_is_left_out(plt):
    steps = [tv.Step("big", np.zeros((2, 2, 2, 2))), tv.Step("s", "text"), tv.Step("e", np.zeros((0, 3))),
             tv.Step("many", np.zeros((40, 3, 3))), tv.Step("ok", np.ones((2, 2)))]
    figs = tv.draw(steps, show=False)
    assert ["ok" in t for t in titles(figs)] == [True]
    assert tv.draw([tv.Step("s", "text")], show=False) == []


def test_a_long_trace_wraps_onto_more_figures(plt):
    steps = [tv.Step(f"x{i}", np.zeros((2, 12))) for i in range(6)]
    figs = tv.draw(steps, show=False)
    assert len(figs) > 1 and sum(len(f.axes) for f in figs) == 6
