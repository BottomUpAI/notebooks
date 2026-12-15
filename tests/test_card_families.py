import random
import re

import card_families
from code_checks import check


def _forms(solution):
    loop, pythonic = solution.split("\n\n# Pythonic\n")
    return loop.removeprefix("# Loop\n"), pythonic


def test_every_by_value_combination_passes_its_own_tests():
    n = 0
    for inst in card_families.by_value_all(random.Random(1)):
        for form in _forms(inst["solution"]):
            assert check(inst["setup"], form, inst["tests"]) is None, inst["front"]
        n += 1
    assert n == len(card_families.TESTS) * len(card_families.RESULTS) * len(card_families.STORIES)


def test_a_boundary_slip_fails():
    """Strict vs inclusive is the point of the family: the wrong comparison must not pass."""
    swaps = {"x > k": "x >= k", "x >= k": "x > k", "x < k": "x <= k", "x <= k": "x < k",
             "lo <= x <= hi": "lo <= x < hi", "lo <= x < hi": "lo <= x <= hi",
             "x < 0": "x <= 0", "x % 2 == 0": "x % 2 == 1", "x % 2 != 0": "x % 2 == 0"}
    for seed in range(5):
        for inst in card_families.by_value_all(random.Random(seed)):
            loop, _ = _forms(inst["solution"])
            cond = re.search(r"if (.*):", loop).group(1)
            if "def total_negative" in loop:
                continue  # adding zero changes no sum: x <= 0 is also right there
            wrong = loop.replace(f"if {cond}:", f"if {swaps[cond]}:")
            assert check(inst["setup"], wrong, inst["tests"]) is not None, inst["front"]


def test_the_wrong_result_fails():
    for inst in card_families.by_value_all(random.Random(2)):
        loop, _ = _forms(inst["solution"])
        name = re.search(r"def (\w+)", loop).group(1)
        other = "total" if name.startswith("count") else "count"
        for alt in card_families.by_value_all(random.Random(2)):
            alt_loop, _ = _forms(alt["solution"])
            alt_name = re.search(r"def (\w+)", alt_loop).group(1)
            if alt_name == name.replace(name.split("_")[0], other, 1) and alt["setup"].split(" =")[0] == inst["setup"].split(" =")[0]:
                assert check(inst["setup"], alt_loop.replace(alt_name, name), inst["tests"]) is not None, inst["front"]
                break


def test_front_names_the_function_and_setup_defines_the_list():
    inst = card_families.by_value(random.Random(3))
    name, args = re.search(r"Write `(\w+)\(([^)]*)\)`", inst["front"]).groups()
    assert f"def {name}({args})" in inst["solution"]
    assert inst["setup"].startswith(args.split(",")[0] + " = [")


def test_instances_differ_across_reviews():
    rng = random.Random(4)
    assert len({card_families.by_value(rng)["front"] for _ in range(40)}) > 15


def test_every_by_value_combination_agrees_with_its_block():
    """The given block (tools/dsa_spec.py) holds for every instance, across a few seeds."""
    import dsa_spec
    for seed in range(5):
        for inst in card_families.by_value_all(random.Random(seed)):
            loop, _ = _forms(inst["solution"])
            assert inst["front"].startswith("```\n")
            assert dsa_spec.problems(inst["spec"], inst["setup"], loop, inst["tests"]) == [], inst["front"]
