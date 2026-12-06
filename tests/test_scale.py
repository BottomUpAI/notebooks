import scale


def test_names_and_line():
    assert scale.name(0) == "trivial" and scale.name(2) == "atom" and scale.name(3) == "composition"
    assert scale.name(4) == "whole problem, one idea" and scale.name(8) == "several ideas"
    assert scale.name(10) == scale.name(13) == "contest"
    assert scale.line(3) == "Rating 3 · composition"
    assert scale.line(None) == ""


def test_tags():
    assert scale.tag(5) == "rating::5"
    assert scale.from_tags(["dsa", "rating::6"]) == 6
    assert scale.from_tags(["rating::x", "rating::"]) is None
    assert scale.from_tags(["rating::7", "rating::4"]) == 4
    assert scale.from_tags([]) is None


def test_one_point_is_three_times_the_odds():
    assert scale.p_solve(5, 5) == 0.5
    assert round(scale.p_solve(5, 4), 2) == 0.75
    assert round(scale.p_solve(5, 3), 2) == 0.90
    assert round(scale.p_solve(5, 7), 2) == 0.10


def test_effective_rating():
    assert scale.effective(3, 0.8, 0.8) == 3.0
    assert scale.effective(3, 0.5, 0.75) == 4.0      # odds 1 against odds 3: one point harder
    assert scale.effective(3, 0.9, 0.75) == 2.0
    assert scale.effective(3, 0.0, 0.75) == scale.effective(3, 0.05, 0.75)   # clamped
    assert scale.effective(3, 1.0, 1.0) == 3.0


def test_level():
    assert scale.level([]) is None
    assert scale.level([(4, True)] * 9) is None                 # no miss yet: nothing to place
    assert scale.level([(4, True)] * 4 + [(6, False)] * 3) is None   # fewer than 8
    got = scale.level([(4, True)] * 6 + [(4, False)] * 2 + [(6, True)] * 2 + [(6, False)] * 6)
    assert 4.8 <= got <= 5.2


def test_a_tag_that_only_looks_like_a_number_is_ignored():
    assert scale.from_tags(["rating::\u00b2", "rating::5.0", "rating::-1"]) is None
