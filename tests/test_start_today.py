from datetime import date

import cell_cards
import day_cards
import paths

BARE = "## Givens\n\n- [ ] Anki review:\n  - [x] Tensors: 27 + 0, 27 done\n  - [ ] DSA: 27 + 5\n  - [ ] ML: 9 + 3\n- [ ] MathAcademy:\n"


def test_the_numbers_are_the_plus_on_each_kind_line():
    assert day_cards.numbers(BARE) == {"tensors": 0, "dsa": 5, "ml": 3}


def test_a_math_line_reads_as_the_math_kind():
    text = "## Givens\n\n- [ ] Anki review:\n  - [ ] Math: 12 + 3\n  - [ ] Rust: 2 + 1\n- [ ] MathAcademy:\n"
    assert day_cards.numbers(text) == {"math": 3, "rust": 1}


def test_the_older_start_call_is_still_read():
    old = '- [ ] Anki review: `start(new={"dsa": 8, "ml": 0}, kinds=ALL, mix=True)`\n  - [ ] DSA:\n'
    assert day_cards.numbers(old) == {"dsa": 8, "ml": 0}


def test_no_numbers_is_none():
    assert day_cards.numbers("## Givens\n\n- [ ] Anki review:\n  - [ ] DSA:\n") is None
    assert day_cards.numbers("") is None


def test_today_numbers_read_the_days_file(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "day_file_root", lambda: tmp_path)
    assert cell_cards.today_numbers(date(2026, 12, 16)) is None
    day = tmp_path / "2026" / "12" / "16.md"
    day.parent.mkdir(parents=True)
    day.write_text(BARE)
    assert cell_cards.today_numbers(date(2026, 12, 16)) == {"tensors": 0, "dsa": 5, "ml": 3}
