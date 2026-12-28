from datetime import date

import notebook_cards as nc

REAL_FETCH = nc._fetch   # conftest replaces nc._fetch with a stub that raises

KEYS = {"arrays/09-prefix-suffix", "arrays/10-triple-reversal", "lean/02-addition-world", "cnns/01-modules-to-mlp"}


def card(cid, source, type_=2, interval=10, queue=2):
    return {"cardId": cid, "type": type_, "interval": interval, "queue": queue,
            "fields": {"Source": {"value": source}}}


def test_notebook_of_reads_each_source_form():
    assert nc.notebook_of("dsa/arrays/09-prefix-suffix", KEYS) == "arrays/09-prefix-suffix"
    assert nc.notebook_of("cnns/01-modules-to-mlp, *Modules to a trained MLP*: preparation", KEYS) == "cnns/01-modules-to-mlp"
    assert nc.notebook_of("*Natural Number Game* (Lean community) · Addition World, level 1", KEYS) == "lean/02-addition-world"
    assert nc.notebook_of("ARENA 0.0 Prerequisites, einops exercises.", KEYS) == nc.OTHER
    assert nc.notebook_of("", KEYS) == nc.OTHER


def test_tally_splits_new_learning_settled_and_due_and_skips_suspended():
    cards = [card(1, "dsa/arrays/09-prefix-suffix", type_=0, interval=0),
             card(2, "dsa/arrays/09-prefix-suffix", interval=3),
             card(3, "dsa/arrays/09-prefix-suffix", interval=7),
             card(4, "dsa/arrays/09-prefix-suffix", type_=3, interval=0),
             card(5, "dsa/arrays/09-prefix-suffix", queue=-1)]
    r = nc.tally(cards, due={2, 4}, keys=KEYS)["arrays/09-prefix-suffix"]
    assert (r.cards, r.new, r.learning, r.settled, r.due) == (4, 1, 2, 1, 2)


def test_tally_counts_by_the_nb_tag_and_falls_back_to_source_without_one():
    cards = [dict(card(1, "cnns/02-pooling, *x*"), note=11),            # tagged cnns/01: the tag wins over its Source
             dict(card(2, "ARENA 0.2, residual networks"), note=12),    # tagged, Source names no notebook
             dict(card(3, "dsa/arrays/10-triple-reversal"), note=13)]   # no nb:: tag: its Source
    rows = nc.tally(cards, set(), KEYS, {11: "cnns/01", 12: "cnns/01", 13: ""})
    assert {k: r.cards for k, r in rows.items()} == {"cnns/01-modules-to-mlp": 2, "arrays/10-triple-reversal": 1}


def name(key):
    return {"arrays/09-prefix-suffix": "Arrays 9", "arrays/10-triple-reversal": "Arrays 10"}.get(key, key)


def test_lead_names_the_next_notebook_and_whether_it_is_done():
    rows = {"arrays/09-prefix-suffix": nc.Row("arrays/09-prefix-suffix", 13, 13),
            "arrays/10-triple-reversal": nc.Row("arrays/10-triple-reversal", 17, 17)}
    line = nc.lead(rows, {"arrays/09-prefix-suffix": (0, 10)}, 8, name)
    assert "next from Arrays 9 (13 waiting)" in line
    assert "30 DSA cards are not yet shown, some held until their notebooks are finished." in line
    assert "about" not in line and "a day" not in line   # no days figure: the hold's count is not known here
    assert "Do Arrays 9 before its cards come up (0 of 10 exercises)" in line
    assert "Then Arrays 10 (17)" in line
    assert "is done" in nc.lead(rows, {"arrays/09-prefix-suffix": (10, 10)}, 8, name)


def test_lead_with_nothing_waiting_says_next_notebook():
    rows = {"arrays/09-prefix-suffix": nc.Row("arrays/09-prefix-suffix", 13, 0, 13)}
    assert "time for the next notebook" in nc.lead(rows, {}, 8, name)


def test_section_lists_dsa_first_and_other_last_and_dates_old_counts():
    rows = {nc.OTHER: nc.Row(nc.OTHER, 5, 0, 5),
            "cnns/01-modules-to-mlp": nc.Row("cnns/01-modules-to-mlp", 3, 0, 0, 3, 1),
            "arrays/09-prefix-suffix": nc.Row("arrays/09-prefix-suffix", 13, 13)}
    text = nc.section(rows, date(2026, 12, 14), date(2026, 12, 15), {"arrays/09-prefix-suffix": (0, 10)}, 8, name)
    lines = [l for l in text.splitlines() if l.startswith("| ") and "Notebook" not in l]
    assert lines[0].startswith("| Arrays 9 | 0 of 10 | 13 | 13 |")
    assert lines[-1].startswith("| Other sources")
    assert "Counts are from Dec 14" in text
    assert nc.section({}, None, date(2026, 12, 15), {}, 8, name) == ""


def test_read_falls_back_to_the_kept_counts(tmp_path, monkeypatch):
    import paths
    monkeypatch.setattr(paths, "PRIVATE", tmp_path)
    (tmp_path / "drill").mkdir()
    rows, on = nc.read(date(2026, 12, 15), KEYS, fetch=lambda keys: {"arrays/09-prefix-suffix": nc.Row("arrays/09-prefix-suffix", 2, 1, 1)})
    assert on == date(2026, 12, 15)

    def closed(keys):
        raise OSError("closed")
    rows, on = nc.read(date(2026, 12, 16), KEYS, fetch=closed)
    assert on == date(2026, 12, 15) and rows["arrays/09-prefix-suffix"].new == 1


def test_every_count_is_shown_with_its_zeros_and_each_notebook_has_a_status():
    """His ask (Dec 18): "the 0s in the rows of that table, just for clarity", and a status column."""
    rows = {"arrays/09-prefix-suffix": nc.Row("arrays/09-prefix-suffix", 13, 13),
            nc.OTHER: nc.Row(nc.OTHER, 5, 0, 5)}
    status = {"arrays/09-prefix-suffix": "settling (0 of 13 settled)", "arrays/10-triple-reversal": "locked"}
    text = nc.section(rows, date(2026, 12, 15), date(2026, 12, 15), {"arrays/09-prefix-suffix": (10, 10)}, 8, name, status)
    lines = [l for l in text.splitlines() if l.startswith("| ")]
    assert lines[0] == "| Notebook | Exercises | Cards | Not yet shown | Learning | Settled | Due today | Status |"
    assert "| Arrays 9 | 10 of 10 | 13 | 13 | 0 | 0 | 0 | settling (0 of 13 settled) |" in lines
    assert "| Other sources (ARENA preparation, tutorials) | — | 5 | 0 | 5 | 0 | 0 |  |" in lines
    assert not any(l.startswith("| Arrays 10 ") for l in lines)    # a notebook with no row of cards is added by the caller


def test_rows_for_notebooks_without_cards_come_from_the_schedule():
    rows = nc.with_schedule_rows({"arrays/09-prefix-suffix": nc.Row("arrays/09-prefix-suffix", 13, 13)},
                                 ["arrays/09-prefix-suffix", "atproto/01-handle-to-did"])
    assert rows["atproto/01-handle-to-did"] == nc.Row("atproto/01-handle-to-did")
    assert rows["arrays/09-prefix-suffix"].cards == 13


def test_fetch_survives_a_note_that_vanished_between_the_two_reads(monkeypatch):
    import card_load
    calls = {"findCards": [3], "cardsInfo": [dict(card(3, "dsa/arrays/09-prefix-suffix"), note=9)], "notesInfo": [{}]}
    monkeypatch.setattr(card_load, "anki", lambda action, **kw: calls[action])
    assert REAL_FETCH(KEYS)["arrays/09-prefix-suffix"].cards == 1
