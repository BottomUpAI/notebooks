from datetime import date

import cell_cards
import paths


def test_today_numbers_come_from_the_days_anki_line(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "day_file_root", lambda: tmp_path)
    day = tmp_path / "2026" / "12" / "16.md"
    day.parent.mkdir(parents=True)
    day.write_text('## Givens\n\n- [ ] Anki review: `start(new={"tensors": 0, "dsa": 5, "ml": 3}, kinds=ALL, mix=True)`\n  - [ ] DSA: 27 + 5\n')
    assert cell_cards.today_numbers(date(2026, 12, 16)) == {"tensors": 0, "dsa": 5, "ml": 3}


def test_no_day_file_or_no_call_gives_none(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "day_file_root", lambda: tmp_path)
    assert cell_cards.today_numbers(date(2026, 12, 16)) is None
    day = tmp_path / "2026" / "12" / "17.md"
    day.parent.mkdir(parents=True)
    day.write_text("## Givens\n\n- [ ] Anki review:\n")
    assert cell_cards.today_numbers(date(2026, 12, 17)) is None
