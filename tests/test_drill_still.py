import time

import drill_still as ds

DAY = 86400
NOW = time.mktime((2026, 12, 19, 12, 0, 0, 0, 0, -1))


def tick(days_ago, card, ease, ivl):
    return ds.Tick(NOW - days_ago * DAY, card, ease, ivl)


def test_rows_are_todays_cards_with_their_last_two_weeks_in_order_of_first_review():
    ticks = [tick(20, 1, 3, 2), tick(10, 1, 1, -600), tick(0.1, 1, 3, 9),     # 1: reviewed today
             tick(12, 2, 3, 3), tick(0.2, 2, 2, 1),                            # 2: today, first seen earlier in the window
             tick(3, 3, 3, 8)]                                                 # 3: not today
    got = ds.rows(ticks, NOW, ds.day_start(NOW, 4))
    assert [c for c, _ in got] == [2, 1]
    assert [t.ease for t in dict(got)[1]] == [1, 3]                            # the review 20 days ago is out of the window


def test_settled_counts_each_card_by_its_latest_review_at_the_time():
    ticks = [tick(20, 1, 3, 10), tick(5, 1, 1, -600),     # settled then, not now (a lapse)
             tick(20, 2, 3, 3), tick(2, 2, 3, 12),        # not then, settled now
             tick(16, 3, 4, 30)]                          # settled both times
    assert ds.settled(ticks, NOW - 14 * DAY, 7) == 2
    assert ds.settled(ticks, NOW, 7) == 2


def test_day_start_is_ankis_rollover():
    assert time.localtime(ds.day_start(NOW, 4)).tm_hour == 4
    early = time.mktime((2026, 12, 19, 2, 0, 0, 0, 0, -1))      # 2am still belongs to Dec 18
    assert time.localtime(ds.day_start(early, 4)).tm_mday == 18


def test_the_raster_draws_a_miss_red_and_a_pass_green_and_the_caption_says_what_it_shows():
    rows = [(1, [tick(1, 1, 1, -600), tick(0.1, 1, 3, 9)])]
    out = ds.svg(rows, NOW)
    assert out.count(ds.MISS) == 1 and out.count(ds.PASS) == 1 and "aria-label" in out
    assert ds.caption(1, 40, 52, 1, 1) == (
        "The 1 card(s) you reviewed today, over the last 14 days: one row each, a tick per review, "
        "red a miss (Again or Hard), green a pass (1 pass, 1 miss). "
        "Settled (interval a week or more): 40 cards 14 days ago, 52 now.")


def test_show_says_nothing_when_anki_fails(monkeypatch, capsys):
    import card_load

    def down(action, **params):
        raise OSError("no Anki")
    monkeypatch.setattr(card_load, "anki", down)
    ds.show(NOW)
    assert capsys.readouterr().out == ""


def test_only_real_answers_are_ticks():
    rows = [[1000, 1, 0, 3, 5, 1, 2500, 9000, 1],      # a review
            [2000, 1, 0, 0, 0, 5, 2500, 0, 4],         # a forget: ease 0
            [3000, 2, 0, 1, -600, 0, 2500, 8000, 3]]   # a cram review
    assert ds.ticks_from(rows) == [ds.Tick(1.0, 1, 3, 5)]
