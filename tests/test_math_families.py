import random

import math_check as mc
import math_families as mf


def test_every_family_instance_passes_its_own_check():
    for name in mf.FAMILIES:
        for inst in mf.all_instances(name):
            r = mc.check(mc.spec_from_json(inst["tests"]), inst["solution"], inst["solution"])
            assert r.ok, (name, inst["front"], r.hint)


def test_family_covers_all_six_functions():
    fronts = " ".join(i["front"] for i in mf.all_instances("unit-circle-value"))
    for f in ("sin", "cos", "tan", "csc", "sec", "cot"):
        assert f in fronts


def test_solutions_are_the_exact_values_and_undefined_where_it_is():
    by_ask = {mc.spec_from_json(i["tests"]).ask: i["solution"] for i in mf.all_instances("unit-circle-value")}
    assert by_ask["tan(pi/2)"] == "undefined" and by_ask["csc(0)"] == "undefined"
    assert by_ask["cos(pi/3)"] == "1/2" and by_ask["sin(5*pi/4)"] == "-sqrt(2)/2"
    assert by_ask["tan(pi/6)"] == "sqrt(3)/3"


def test_axes_cover_function_and_quadrant():
    insts = mf.all_instances("unit-circle-value")
    assert {i["axes"]["function"] for i in insts} == {"sin", "cos", "tan", "csc", "sec", "cot"}
    assert {i["axes"]["quadrant"] for i in insts} == {"I", "II", "III", "IV", "axis"}


def test_instance_is_drawn_with_the_rng_and_has_every_key():
    a = mf.instance("unit-circle-value", random.Random(1))
    assert set(a) >= {"front", "solution", "tests", "notes", "axes"}
    assert a == mf.instance("unit-circle-value", random.Random(1))
    assert "\n" not in a["notes"]
