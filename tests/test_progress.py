import json
from datetime import date

import progress

TODAY = date(2026, 12, 8)


def row(at, kind="code", seconds=30.0):
    return {"at": at, "card": 1, "kind": kind, "grade": "good", "seconds": seconds, "misses": []}


def test_answers_are_counted_by_anki_day_and_kind_and_a_long_card_counts_as_a_typical_one():
    rows = [row("2026-12-08T09:00:00"), row("2026-12-08T09:01:00", "cell", 90.0), row("2026-12-08T09:02:00", "cell", 4000.0),
            row("2026-12-08T02:00:00", "lean"),          # before 4am: still the 7th
            row("2026-11-01T09:00:00"), {"at": "nonsense"}, row("2026-12-08T09:00:00", "unknown")]
    span, count, minutes = progress.answers(rows, TODAY, days=3)
    assert span == [date(2026, 12, 6), date(2026, 12, 7), TODAY]
    assert count["Tensors"] == [0, 0, 1] and count["DSA"] == [0, 0, 2] and count["Lean"] == [0, 1, 0]
    assert minutes == [0, 0.5, (30 + 90 + 90) / 60]


def test_new_today_reads_the_start_call():
    assert progress.new_today('start(new={"code": 1, "lean": 3, "dsa": 9, "shader": 3}, kinds=ALL, mix=True)') == {
        "Tensors": 1, "DSA": 9, "Lean": 3, "ML": 0, "Shaders": 3, "Rust": 0, "Math": 0}
    assert progress.new_today('start(new={"tensors": 4, "dsa": 2})')["Tensors"] == 4
    assert set(progress.new_today("").values()) == {0} and set(progress.new_today("start(new={oops})").values()) == {0}


def test_runs_out_counts_today_as_the_first_day():
    assert progress.runs_out(6, 3, TODAY) == date(2026, 12, 9)
    assert progress.runs_out(7, 3, TODAY) == date(2026, 12, 10)
    assert progress.runs_out(0, 3, TODAY) is None and progress.runs_out(5, 0, TODAY) is None
    assert progress.card_words("Lean", 19, 25, 3, TODAY) == "19 of 25, 6 waiting: all shown by Dec 9 at 3 a day"
    assert progress.card_words("Lean", 25, 25, 3, TODAY) == "25 of 25: all shown"
    assert progress.card_words("Lean", 19, 25, 0, TODAY) == "19 of 25, 6 waiting: none new today"


def test_card_counts_are_kept_for_a_day_when_anki_is_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(progress.paths, "PRIVATE", tmp_path)
    assert progress.card_counts(TODAY) == ({}, None)                  # Anki closed, nothing kept, no drill folder
    (tmp_path / "drill").mkdir()
    assert progress.card_counts(TODAY, lambda: {"Tensors": [3, 5]}) == ({"Tensors": (3, 5)}, TODAY)
    assert json.loads(progress.counts_file().read_text())["on"] == "2026-12-08"
    assert progress.card_counts(date(2026, 12, 9)) == ({"Tensors": (3, 5)}, TODAY)


FILES = [
    (date(2026, 11, 28), "- [x] MathAcademy: 60 XP\n  - Course: Mathematical Foundations III, 55%\n"),
    (date(2026, 12, 7), "- [x] MathAcademy: 58 XP\n  - [x] Lesson: something - 10\n"),
    (date(2026, 12, 8), "- [x] MathAcademy: `open https://mathacademy.com/learn`\n"
                        "  - Course: Mathematical Foundations III, 61%, MathAcademy's estimate: April 2027\n"),
]


def test_xp_and_done_days_come_from_the_ticked_mathacademy_line():
    span, xp, done = progress.xp_by_day(FILES + [(date(2026, 12, 6), "- [ ] MathAcademy: 40 XP\n")], TODAY, days=3)
    assert span[0] == date(2026, 12, 6) and xp == [0, 58, 0] and done == 2


def test_pace_prefers_two_readings_a_week_apart_and_falls_back_to_the_sites_estimate():
    seen = progress.readings(FILES)
    assert seen == [(date(2026, 11, 28), "Mathematical Foundations III", 55.0, None, None),
                    (TODAY, "Mathematical Foundations III", 61.0, date(2027, 4, 15), None)]
    course, percent, rate, source = progress.pace(seen)
    assert (course, percent) == ("Mathematical Foundations III", 61.0)
    assert abs(rate - 0.06 * 323 / 10) < 1e-9 and source == "your readings of Nov 28 and Dec 8"
    course, percent, rate, source = progress.pace(seen[1:])
    assert abs(rate - 0.39 * 323 / 128) < 1e-9 and source == "MathAcademy's own estimate (April 2027)"
    assert progress.pace([]) is None and progress.pace([(TODAY, "Mathematical Foundations III", 61.0, None, None)]) is None
    assert progress.pace([(TODAY, "A course not in the table", 10.0, date(2027, 4, 15), None)]) is None


def test_a_pace_stated_on_the_course_line_beats_the_sites_estimate_which_becomes_the_slow_lane():
    line = "  - Course: Mathematical Foundations III, 61%, 11.2 topics a week (156 lessons, Sep 1 to Dec 7), MathAcademy's estimate: April 2027\n"
    seen = progress.readings([(TODAY, line)])
    course, percent, rate, source = progress.pace(seen)
    assert abs(rate - 1.6) < 1e-9 and source == "156 lessons, Sep 1 to Dec 7"
    implied = progress.estimate_pace(seen)
    assert abs(implied[0] - 0.39 * 323 / 128) < 1e-9 and implied[1] == date(2027, 4, 15)
    lanes = progress.lanes_for(course, percent, rate, TODAY, implied, done_share=0.5)
    assert [name for name, _ in lanes] == ["Full chain", "Proofs early", "ML course first",
                                           "Full chain, at MathAcademy's estimate", "Full chain, done every day"]
    ends = {name: spans[-1][2] for name, spans in lanes}
    assert ends["Full chain"] == ends["Proofs early"]                      # the same courses in another order
    assert ends["Full chain, done every day"] < ends["Full chain"] < ends["Full chain, at MathAcademy's estimate"]
    assert all(spans[0][0] == "Mathematical Foundations III" for _, spans in lanes)


def test_the_timeline_runs_the_rest_of_this_course_and_then_the_path_end_to_end():
    spans = progress.timeline("Mathematical Foundations III", 61.0, 1.0, TODAY, path=("Linear Algebra",))
    assert spans == [("Mathematical Foundations III", TODAY, date(2027, 4, 13)), ("Linear Algebra", date(2027, 4, 13), date(2027, 10, 11))]


def test_the_section_draws_what_it_has_and_is_empty_with_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(progress.paths, "PRIVATE", tmp_path)
    assert progress.section(tmp_path, TODAY) == ("", {})
    (tmp_path / "2026" / "12").mkdir(parents=True)
    (tmp_path / "2026" / "12" / "08.md").write_text(FILES[2][1])
    (tmp_path / "2026" / "12" / "07.md").write_text(FILES[1][1])
    (tmp_path / "drill").mkdir()
    (tmp_path / "drill" / "card-times.jsonl").write_text(json.dumps(row("2026-12-08T09:00:00")) + "\n")
    text, images = progress.section(tmp_path, TODAY, 'start(new={"code": 2})', fetch=lambda: {"Tensors": [3, 5]})
    assert text.startswith("## Progress\n") and sorted(images) == ["answers.png", "cards.png", "courses.png", "xp.png"]
    assert all(png.startswith(b"\x89PNG") for png in images.values())
    assert "| Full chain | Mathematical Foundations III Apr 2027 · Linear Algebra Oct 2027 · " in text
    assert "### Notebooks" not in text


def test_math_is_a_kind_with_its_own_color():
    assert "Math" in progress.KINDS and progress.LOG_KIND["math"] == "Math" and progress.START_KEY["Math"] == "math"
    assert len(set(progress.COLOR.values())) == len(progress.COLOR)
