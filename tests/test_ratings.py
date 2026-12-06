from datetime import datetime

import ratings
from card_load import AGAIN, GOOD, HARD, LEARN, REVIEW, Review

T = ["dsa", "arrays", "ranges", "atom::half-open"]


def rev(card, ease, last_ivl=10, kind_of_review=REVIEW):
    return Review(datetime(2026, 12, 1, 9), card, ease, kind_of_review, "DSA cells", last_ivl)


def rows(reviews, tags, **kw):
    return {r.card: r for r in ratings.card_rows(reviews, tags, subjects={"arrays", "hashing"}, **kw)}


def test_only_settled_reviews_of_rated_cards_count():
    reviews = [rev(1, GOOD), rev(1, HARD), rev(1, AGAIN), rev(1, GOOD, last_ivl=3), rev(1, GOOD, kind_of_review=LEARN),
               rev(2, GOOD)]
    got = rows(reviews, {1: T + ["rating::3"], 2: T})
    assert set(got) == {1}                                    # card 2 is unrated: left out
    r = got[1]
    assert (r.subject, r.atom, r.rating, r.settled, r.right) == ("arrays", "half-open", 3, 3, 1)


def test_a_rated_card_with_no_reviews_still_has_a_row():
    r = rows([], {1: ["hashing", "rating::2"]})[1]
    assert (r.subject, r.atom, r.settled, r.right) == ("hashing", "", 0, 0)
    assert rows([], {1: ["rating::2"]})[1].subject == "other"


def test_slips_and_seconds_come_from_the_drill_log():
    times = [{"card": 1, "seconds": 40.0, "misses": ["SyntaxError"]}, {"card": 1, "seconds": 60.0, "misses": []},
             {"card": 1, "seconds": 9000.0, "misses": ["AssertionError"]}, {"card": 9, "seconds": 5.0, "misses": []}]
    r = rows([], {1: T + ["rating::3"]}, times=times)[1]
    assert r.slips == 1 and r.seconds == [40.0, 60.0]         # the 9000-second one was him being elsewhere


def _card(card, rating, right, settled):
    return ratings.CardRow(card, "arrays", "a", rating, settled, right, 0, [])


def test_by_subject_pools_cards_of_one_rating():
    cells = ratings.by_subject([_card(1, 3, 4, 5), _card(2, 3, 2, 5), _card(3, 2, 0, 0)])
    c = cells[("arrays", 3)]
    assert (c.cards, c.settled, c.rate) == (2, 10, 0.6)
    assert cells[("arrays", 2)].rate is None


def test_a_card_far_from_its_mates_is_named_with_its_effective_rating():
    mates = [_card(i, 3, 8, 10) for i in range(2, 9)]            # 80% right
    hard = _card(1, 3, 4, 20)                                    # 20%, over enough reviews to mean it
    few = _card(9, 3, 0, 4)                                      # too few settled reviews to say
    (found,) = ratings.off_rating([hard, few, *mates])
    assert found[0] is hard and 4.5 <= found[1] <= 5.5
    assert ratings.off_rating([few, *mates]) == []


def test_loss_is_the_average_gap_and_none_without_enough_reviews():
    assert ratings.loss([_card(1, 3, 1, 4)]) is None
    assert ratings.loss([_card(i, 3, 8, 10) for i in range(4)]) == 0.0
    assert ratings.loss([_card(1, 3, 4, 20), *[_card(i, 3, 8, 10) for i in range(2, 9)]]) > 0


_names = iter(range(10**6))


def _attempt(module, rating, how):
    return {"module": module, "exercise": f"x{next(_names)}", "rating": rating, "how": how, "tries": 1}


def test_levels_count_alone_as_solved_and_group_by_subject():
    a = "arrays.ex15_whole_problems"
    def some(n, rating, how):
        return [_attempt(a, rating, how) for _ in range(n)]
    attempts = (some(6, 4, "alone") + some(2, 4, "hint") + some(2, 6, "alone") + some(6, 6, "reference")
                + [_attempt("hashing.ex06_whole", 4, "alone"), _attempt(a, None, "alone")])
    got = ratings.levels(attempts)
    assert 4.8 <= got["arrays"][0] <= 5.2 and got["arrays"][1] == 16
    assert got["hashing"] == (None, 1)


def test_an_empty_report_says_so():
    out = ratings.render([], [])
    assert "No rated cards yet" in out and "No unseen problems logged yet" in out


def test_the_report_names_subject_rating_and_off_rating_cards():
    cards = [_card(1, 3, 4, 20), *[_card(i, 3, 8, 10) for i in range(2, 9)]]
    out = ratings.render(cards, [], fronts={1: "Write `sheltered(heights, i)`.\nMore."})
    assert "arrays" in out and "plays harder" in out and "Write `sheltered(heights, i)`." in out and "More." not in out
    assert "Average gap" in out


def test_anki_closed_is_one_line_and_exit_1(monkeypatch, capsys):
    def down(action, **params):
        raise OSError("refused")
    monkeypatch.setattr(ratings.card_load, "anki", down)
    assert ratings.main([]) == 1
    assert capsys.readouterr().out.strip() == "Anki isn't reachable — is it open with AnkiConnect?"


def test_a_missing_or_damaged_attempts_log_reads_as_what_it_holds(tmp_path):
    assert ratings.read_attempts(tmp_path / "none.jsonl") == []
    p = tmp_path / "log.jsonl"
    p.write_text('{"module": "arrays.x", "rating": 4, "how": "alone"}\nnot json\n')
    assert len(ratings.read_attempts(p)) == 1


def test_a_few_reviews_that_differ_by_chance_are_not_named():
    perfect = [_card(1, 3, 5, 5), *[_card(i, 3, 17, 20) for i in range(2, 9)]]       # 5 of 5 against mates at 85%
    one_miss = [_card(1, 3, 4, 5), *[_card(i, 3, 19, 20) for i in range(2, 9)]]      # 4 of 5 against mates at 95%
    assert ratings.off_rating(perfect) == [] and ratings.off_rating(one_miss) == []
    assert ratings.loss(perfect) < 0.5


def test_a_rerun_notebook_does_not_count_a_problem_twice():
    a = "arrays.ex15_whole_problems"
    first = [dict(_attempt(a, 4, "alone"), exercise=f"p{i}") for i in range(5)]
    again = [dict(x, how="reference") for x in first]
    assert ratings.levels(first + again)["arrays"] == (None, 5)


def test_lines_that_are_not_attempts_are_ignored():
    assert ratings.levels([5, "x", {"how": "alone", "rating": 4}, {"module": None, "how": "alone", "rating": 4}]) == {}
