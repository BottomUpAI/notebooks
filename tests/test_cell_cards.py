import json
import re
import urllib.error
from collections import Counter

import pytest

import card_hold
import card_times
import cell_cards
import exec_cards
import wip

SETUP = "nums = [3, 1, 4]"
TESTS = "assert total(nums) == 8\n\nassert total([]) == 0"
SOLUTION = "def total(xs):\n    return sum(xs)"
RIGHT = "def total(xs):\n    t = 0\n    for x in xs:\n        t += x\n    return t"
WRONG = "def total(xs):\n    return 0"


class Recorder:
    def __init__(self):
        self.queries, self.sent, self.added, self.decks = [], [], [], []

    def __call__(self, action, **params):
        if action == "findCards":
            self.queries.append(params["query"])
            return []
        if action == "answerCards":
            self.sent += [(a["cardId"], a["ease"]) for a in params["answers"]]
            return [True]
        if action == "addNotes":
            self.added += params["notes"]
            return [1] * len(params["notes"])
        if action == "createDeck":
            self.decks.append(params["deck"])
            return 1
        if action == "modelFieldNames":
            return list(cell_cards.CELL_FIELDS)
        raise AssertionError(f"unexpected {action}")


@pytest.fixture
def recorder(monkeypatch):
    r = Recorder()
    monkeypatch.setattr(exec_cards, "anki", r)
    return r


@pytest.fixture
def sent(recorder):
    return recorder.sent


def card(card_id=42):
    return cell_cards.CellCard(card_id, "Sum the list.", SETUP, SOLUTION, TESTS, "")


@pytest.fixture
def session(recorder):
    s = cell_cards.Session([card()])
    s.next_card()
    return s


@pytest.fixture
def empty_session(recorder):
    return cell_cards.Session([])


@pytest.fixture
def two(recorder):
    s = cell_cards.Session([card(), card(43)])
    s.next_card()
    return s


def test_a_pass_shows_the_next_card_and_holds_the_grade(two, sent, capsys):
    two.submit(RIGHT)
    out = capsys.readouterr().out
    assert sent == [] and two.current.card_id == 43            # no next_card() needed
    assert "Reference:" in out and "─" * 20 in out and "next_card() to go on" not in out
    two.submit(WRONG)                                          # the next thing he does sends it
    assert sent == [(42, 3)]


def test_passing_the_last_card_sends_its_grade_and_ends_the_session(session, sent, capsys):
    session.submit(RIGHT)
    assert sent == [(42, 3)] and "Done: 1 good" in capsys.readouterr().out


def test_a_pass_after_giving_up_moves_on_too(two, sent):
    two.give_up()
    two.submit(RIGHT)
    assert two.current.card_id == 43
    two.finish()
    assert sent == [(42, 1)]


def test_eli5_straight_after_a_pass_explains_the_passed_card(two, sent, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(exec_cards.explainer, "explain", lambda rules, front, *rest: asked.append(front) or "because")
    two.submit(RIGHT)
    two.eli5()
    assert asked == ["Sum the list."] and "its grade stands" in capsys.readouterr().out
    assert two.current.card_id == 43 and two.pending is None   # the new card isn't graded by it
    assert sent == [(42, 3)]


def test_pass_after_a_real_miss_is_again(session, sent):
    session.submit(WRONG)
    session.submit(RIGHT)
    session.finish()
    assert sent == [(42, 1)]


def test_lower_after_a_pass_reaches_the_card_just_passed(two, sent, capsys):
    two.submit(RIGHT)
    two.lower(); two.lower(); two.lower()
    assert "for the card you just passed" in capsys.readouterr().out and two.pending is None
    two.finish()
    assert sent == [(42, 1)]


def test_lower_no_longer_reaches_a_passed_card_once_he_has_submitted_again(two, sent, capsys):
    two.submit(RIGHT)
    two.submit(WRONG)
    capsys.readouterr()
    two.lower()
    assert "Nothing to lower yet." in capsys.readouterr().out and sent == [(42, 3)]


def test_give_up_is_again_and_resubmit_cannot_raise(session, sent, capsys):
    session.give_up()
    session.submit(RIGHT)
    session.finish()
    assert sent == [(42, 1)] and "grade stays Again" in capsys.readouterr().out


def test_after_giving_up_the_card_stays_until_a_version_passes(session, sent, capsys):
    session.give_up()
    card = session.current
    assert session.next_card() is card and sent == []         # not yet: nothing typed
    session.submit("def total(xs) return 1")
    assert session.next_card() is card and sent == []         # not yet: it doesn't pass
    assert "Write a passing version" in capsys.readouterr().out
    session.submit(RIGHT)
    session.next_card()
    assert sent == [(42, 1)] and session.current is not card  # Again, sent once, and on it goes


def test_finish_ends_the_session_even_with_a_version_owed(session, sent):
    session.give_up()
    session.finish()
    assert sent == [(42, 1)] and session.owed is False


def test_moving_on_without_submitting_leaves_card_due(session, sent, capsys):
    session.next_card()
    assert sent == [] and "left due" in capsys.readouterr().out


def test_out_of_order_calls_are_harmless(empty_session, sent, capsys):
    assert empty_session.submit(RIGHT) is False
    empty_session.lower()
    empty_session.give_up()
    out = capsys.readouterr().out
    assert "No card" in out and "Nothing to lower" in out and sent == []


@pytest.mark.parametrize("typed", ["def total(xs) return 1", "def total(xs):", "def total(xs):\n    return sum(x)", "def totl(xs):\n    return sum(xs)"])
def test_a_typo_is_named_and_not_counted(session, sent, capsys, typed):
    assert session.submit(typed) is False
    assert "Typo, not counted" in capsys.readouterr().out and session.misses == 0
    session.submit(RIGHT)
    session.finish()
    assert sent == [(42, 3)]


@pytest.mark.parametrize("typed", ["def total(xs):\n    return sum(xs) + 1", "def total(xs):\n    return xs[len(xs)]",
                                   "def total(xs):\n    if not xs:\n        s = 0\n    return s"])
def test_an_answer_that_runs_wrong_is_a_miss(session, sent, typed):
    session.submit(typed)
    session.submit(RIGHT)
    session.finish()
    assert sent == [(42, 1)]


def test_pass_shows_the_reference(session, capsys):
    session.submit(RIGHT)
    assert "return sum(xs)" in capsys.readouterr().out


def test_start_without_anki_prints_one_line(monkeypatch, capsys):
    def down(action, **params):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(exec_cards, "anki", down)
    assert cell_cards.start() is None
    assert cell_cards.SESSION.current is None
    assert "Anki isn't reachable" in capsys.readouterr().out


def test_due_query_is_cell_only_and_coding_deck_by_default(recorder):
    cell_cards.due_cell_cards()
    assert recorder.queries == ['"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:due']


def test_due_query_takes_a_deck(recorder):
    cell_cards.due_cell_cards(new=2, deck=cell_cards.ML_DECK)
    assert recorder.queries == [
        '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:due',
        '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:new -is:suspended',
    ]


def test_start_passes_its_deck_to_the_query(recorder):
    cell_cards.start(deck=cell_cards.ML_DECK)
    assert recorder.queries == ['"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:due',
                                '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:new -is:suspended']       # the second is the not-yet-seen count


def _cards_file(tmp_path, cards):
    p = tmp_path / "cards.json"
    p.write_text(json.dumps(cards))
    return str(p)


def _draft(**kw):
    d = dict(front="Sum the list.", setup=SETUP, solution=SOLUTION, tests=TESTS,
             notes="", source="test", tags=["topic::arrays"])
    d.update(kw)
    return d


def test_adder_refuses_file_with_broken_reference(tmp_path, recorder):
    import add_cell_cards
    path = _cards_file(tmp_path, [_draft(), _draft(solution=WRONG)])
    assert add_cell_cards.main([path]) != 0
    assert recorder.added == []


def test_adder_encodes_fields(tmp_path, recorder):
    import add_cell_cards
    sol = "def total(xs):\n    return sum(x for x in xs if x < 10)"
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft(solution=sol)])]) == 0
    (note,) = recorder.added
    assert "&lt;" in note["fields"]["Solution"] and "<br>" in note["fields"]["Solution"]
    assert note["modelName"] == "exec-cell-v1"
    assert note["deckName"] == "Boot Camp::Interview::Coding"
    assert set(note["tags"]) == {"exec::cell", "topic::arrays"}


def test_nothing_displayed_reveals_the_answer(recorder):
    c = card()
    assert SOLUTION not in repr(c) and TESTS not in repr(c) and SETUP not in repr(c)
    s = cell_cards.Session([card(), card(43)])
    s.next_card()
    assert SOLUTION not in repr(s)


def test_module_level_calls_return_nothing_to_display(monkeypatch, recorder):
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [card()])
    assert cell_cards.start() is None
    assert cell_cards.SESSION.current is not None
    assert cell_cards.next_card() is None


def test_anki_closing_mid_session_is_reported_not_fatal(two, monkeypatch, capsys):
    two.submit(RIGHT)
    def down(action, **params):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(exec_cards, "anki", down)
    two.submit(WRONG)
    assert "not recorded" in capsys.readouterr().out


def test_adder_checks_and_shows_the_pythonic_form(tmp_path, recorder):
    import add_cell_cards
    broken = _draft(pythonic="def total(xs):\n    return 0")
    assert add_cell_cards.main([_cards_file(tmp_path, [broken])]) != 0 and recorder.added == []
    good = _draft(pythonic="def total(xs):\n    return sum(xs) + 0")
    assert add_cell_cards.main([_cards_file(tmp_path, [good])]) == 0
    sol = exec_cards.decode(recorder.added[0]["fields"]["Solution"])
    assert sol.index("# Loop") < sol.index("return sum(xs)\n") < sol.index("# Pythonic") < sol.index("sum(xs) + 0")


class _Last:
    def choice(self, xs):
        return xs[-1]


VARIANT = {"front": "Total the readings.", "setup": "nums = [10, 20]", "tests": "assert total(nums) == 30"}


def test_variant_decides_front_setup_and_tests(recorder, sent, capsys):
    s = cell_cards.Session([cell_cards.CellCard(42, "Sum the list.", SETUP, SOLUTION, TESTS, "", [VARIANT])])
    s.rng = _Last()
    s.next_card()
    assert "Total the readings." in capsys.readouterr().out
    assert s.submit("def total(xs):\n    return 30") is True  # passes the variant's tests only
    s.finish()
    assert sent == [(42, 3)]


def test_card_without_variants_still_works(session, sent):
    session.submit(RIGHT)
    session.finish()
    assert sent == [(42, 3)]


def test_due_cards_decode_variants(monkeypatch):
    from code_checks import encode
    fields = {"Front": "F", "Setup": "", "Solution": "S", "Tests": "T", "Notes": "",
              "Variants": encode(json.dumps([VARIANT]))}
    def fake(action, **params):
        if action == "findCards":
            return [7]
        return [{"cardId": 7, "fields": {k: {"value": v} for k, v in fields.items()}}]
    monkeypatch.setattr(exec_cards, "anki", fake)
    (c,) = cell_cards.due_cell_cards()
    assert c.variants == [VARIANT]
    del fields["Variants"]                      # an old card from before the field existed
    (c,) = cell_cards.due_cell_cards()
    assert c.variants == []


def test_adder_checks_solution_against_every_variant(tmp_path, recorder):
    import add_cell_cards
    bad = _draft(variants=[{"front": "x", "setup": "nums = [1]", "tests": "assert total(nums) == 2"}])
    assert add_cell_cards.main([_cards_file(tmp_path, [bad])]) != 0 and recorder.added == []
    good = _draft(variants=[VARIANT])
    assert add_cell_cards.main([_cards_file(tmp_path, [good])]) == 0
    stored = exec_cards.decode(recorder.added[0]["fields"]["Variants"])
    assert json.loads(stored) == [VARIANT]


def test_malformed_variants_are_ignored_with_a_warning(monkeypatch, capsys):
    fields = {"Front": "F", "Setup": "", "Solution": "S", "Tests": "T", "Notes": "",
              "Variants": "[{not json"}
    def fake(action, **params):
        if action == "findCards":
            return [7]
        return [{"cardId": 7, "fields": {k: {"value": v} for k, v in fields.items()}}]
    monkeypatch.setattr(exec_cards, "anki", fake)
    (c,) = cell_cards.due_cell_cards()
    assert c.variants == []
    assert "Variants" in capsys.readouterr().out
    fields["Variants"] = json.dumps([{"front": "only a front"}])   # missing setup/tests
    (c,) = cell_cards.due_cell_cards()
    assert c.variants == []


def test_adder_refuses_variants_when_the_field_is_missing(tmp_path, monkeypatch, capsys):
    import add_cell_cards
    added = []
    def fake(action, **params):
        if action == "modelFieldNames":
            return ["Front", "Setup", "Solution", "Tests", "Notes", "Source"]
        if action == "addNotes":
            added.extend(params["notes"])
            return [1]
        raise AssertionError(action)
    monkeypatch.setattr(exec_cards, "anki", fake)
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft(variants=[VARIANT])])]) != 0
    assert added == [] and "make_cell_model.py" in capsys.readouterr().out


def test_submit_marks_are_colored_emoji(capsys):
    from code_checks import mark
    assert mark(True, "Passed") == "\x1b[1;32m✅ Passed\x1b[0m"
    assert mark(False) == "\x1b[1;31m❌\x1b[0m"


def test_adder_creates_the_deck_first(tmp_path, recorder):
    import add_cell_cards
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft()])]) == 0
    assert recorder.decks == [cell_cards.CELL_DECK] and len(recorder.added) == 1


def test_adder_takes_a_deck(tmp_path, recorder):
    import add_cell_cards
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft()]), "--deck", "Boot Camp::ML"]) == 0
    assert recorder.decks == ["Boot Camp::ML"]
    assert recorder.added[0]["deckName"] == "Boot Camp::ML"


def test_command_typed_in_a_submit_cell_runs_the_command(session, sent, monkeypatch, capsys):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    cell_cards.submit_cell("give_up()\n")
    session.finish()
    out = capsys.readouterr().out
    assert sent == [(42, 1)] and "NameError" not in out and "Reference:" in out


def test_a_command_under_code_left_by_a_miss_runs_the_command(session, sent, monkeypatch, capsys):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    cell_cards.submit_cell("def total(xs):\n    return 0\n\ngive_up()\n")
    session.finish()
    out = capsys.readouterr().out
    assert sent == [(42, 1)] and "NameError" not in out and "Reference:" in out
    assert session.misses == 0


def test_code_that_merely_calls_a_function_is_still_checked(session, monkeypatch, capsys):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    cell_cards.submit_cell("solve()")
    assert session.review.last == "solve()" and "Typo, not counted" in capsys.readouterr().out     # checked, and solve isn't defined


def test_reference_takes_the_variant_parameter_names():
    sol = "def running_min(xs):\n    # meaning: out[i] is min(xs[:i + 1])\n    return [min(xs[:i + 1]) for i in range(len(xs))]"
    names = cell_cards.param_renames(sol, "`temps` holds lows. Write `running_min(temps)`.")
    assert names == {"xs": "temps"}
    renamed = cell_cards.rename(sol, names)
    assert "running_min(temps)" in renamed and "min(temps[:i + 1])" in renamed and "xs" not in renamed


def test_rename_skips_a_name_the_reference_already_uses():
    sol = "def f(xs, t):\n    for x in xs:\n        pass"
    assert cell_cards.param_renames(sol, "Write `f(x, t)`.") == {}


def test_rename_ignores_calls_with_values():
    assert cell_cards.param_renames("def weekday(d, k):\n    return d", "`weekday(d, 7) == d`") == {}


def test_family_card_asks_a_generated_instance(recorder, sent, capsys, monkeypatch):
    inst = {"front": "Generated front.", "setup": "nums = [10, 20]", "tests": "assert total(nums) == 30",
            "solution": "def total(nums):\n    return sum(nums)", "notes": "generated"}
    monkeypatch.setitem(cell_cards.FAMILIES, "fam", lambda rng: inst)
    s = cell_cards.Session([cell_cards.CellCard(42, "Stored front.", SETUP, SOLUTION, TESTS, "", family="fam")])
    s.next_card()
    out = capsys.readouterr().out
    assert "Generated front." in out and "Stored front." not in out
    assert s.submit("def total(xs):\n    return 30") is True  # passes the generated tests only
    assert "return sum(nums)" in capsys.readouterr().out      # and shows the generated reference
    s.finish()
    assert sent == [(42, 3)]


def test_unknown_family_drills_the_stored_card(recorder, capsys):
    s = cell_cards.Session([cell_cards.CellCard(42, "Stored front.", SETUP, SOLUTION, TESTS, "", family="nope")])
    s.next_card()
    out = capsys.readouterr().out
    assert "Stored front." in out and "nope" in out
    assert s.submit(RIGHT) is True


def test_due_cards_decode_a_family(monkeypatch):
    from code_checks import encode
    fields = {"Front": "F", "Setup": "", "Solution": "S", "Tests": "T", "Notes": "",
              "Variants": encode(json.dumps({"family": "by-value"}))}
    def fake(action, **params):
        if action == "findCards":
            return [7]
        return [{"cardId": 7, "fields": {k: {"value": v} for k, v in fields.items()}}]
    monkeypatch.setattr(exec_cards, "anki", fake)
    (c,) = cell_cards.due_cell_cards()
    assert c.family == "by-value" and c.variants == []


def test_adder_stores_a_family_and_refuses_unknown_or_mixed(tmp_path, recorder):
    import add_cell_cards
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft(family="nope")])]) != 0
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft(family="by-value", variants=[VARIANT])])]) != 0
    assert recorder.added == []
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft(family="by-value")])]) == 0
    stored = exec_cards.decode(recorder.added[0]["fields"]["Variants"])
    assert json.loads(stored) == {"family": "by-value"}


def test_family_review_is_logged_with_its_axes(recorder, monkeypatch):
    logged = []
    monkeypatch.setattr(cell_cards.family_log, "record", lambda *a: logged.append(a))
    inst = {"front": "G", "setup": "nums = [10, 20]", "tests": "assert total(nums) == 30",
            "solution": SOLUTION, "notes": "", "axes": {"test": "even"}}
    monkeypatch.setitem(cell_cards.FAMILIES, "fam", lambda rng: inst)
    for dry in (True, False):
        s = cell_cards.Session([cell_cards.CellCard(42, "S", SETUP, SOLUTION, TESTS, "", family="fam")], dry_run=dry)
        s.next_card()
        s.submit(WRONG)
        s.submit("def total(xs):\n    return 30")
        s.finish()
    assert logged == [(42, "fam", {"test": "even"}, "again", 1)]  # the dry run logs nothing


def test_plain_card_review_is_not_logged(session, monkeypatch):
    monkeypatch.setattr(cell_cards.family_log, "record", lambda *a: (_ for _ in ()).throw(AssertionError("logged")))
    session.submit(RIGHT)
    session.finish()


# ---------- On the drill engine: skip, kinds, Lean cards in cells ----------

import lean_cards
import lean_check


def test_skip_leaves_the_card_due_and_shows_the_next(recorder, sent, capsys):
    s = cell_cards.Session([card(), cell_cards.CellCard(43, "Second card.", SETUP, SOLUTION, TESTS, "")])
    s.next_card()
    s.submit(WRONG)
    s.skip()
    assert sent == [] and "Second card." in capsys.readouterr().out
    s.submit(RIGHT)
    s.finish()
    assert sent == [(43, 3)]


def test_skip_is_refused_after_a_give_up(session, sent, capsys):
    session.give_up()
    session.skip()
    assert "The grade stands; next_card() to go on." in capsys.readouterr().out


def test_skip_after_a_pass_skips_the_new_card_and_sends_the_passed_one(two, sent, capsys):
    two.submit(RIGHT)
    two.skip()
    assert "(skipped; left due)" in capsys.readouterr().out
    assert sent == [(42, 3)]


def test_finish_after_next_sends_nothing_more(session, sent):
    session.submit(RIGHT)
    session.next_card()
    session.finish()
    session.finish()
    assert sent == [(42, 3)]


def test_ml_cards_are_explained_as_ml_cards(recorder, monkeypatch):
    import explainer
    kinds = []
    monkeypatch.setattr(explainer, "explain", lambda kind, *a, **kw: kinds.append(kind) or "Plain words.")
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [card()])
    cell_cards.start(deck=cell_cards.ML_DECK)
    cell_cards.eli5()
    cell_cards.start()
    cell_cards.eli5()
    assert kinds == ["ml", "dsa"] and "ML component card" in explainer.KIND_RULES["ml"]


def lcard(card_id=5):
    return lean_cards.LeanCard(card_id, "One tactic.\n\na : MyNat\n⊢ succ (a + 0) = succ a\n\nReach:\nsucc a = succ a",
                               "step", "(a : MyNat)", "succ (a + 0) = succ a", ["succ a = succ a"],
                               "rw [add_zero]", "add_succ", "add_zero a : a + 0 = a.", [])


@pytest.fixture
def lean(monkeypatch, recorder):
    """A scripted Lean: each check pops the next result; `asked` lists what reached it."""
    results, asked = [], []

    def fake(context, goal, targets, typed, after):
        asked.append(typed)
        return results.pop(0)
    monkeypatch.setattr(lean_check, "check_step", fake)
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: [lcard()])
    return results, asked


def test_a_lean_card_drills_in_cells(lean, sent, capsys):
    results, asked = lean
    results += [lean_check.Result(False, "Did not find the pattern"), lean_check.Result(True, "")]
    cell_cards.start(kinds=["lean"])
    assert "a : ℕ\n⊢ succ (a + 0) = succ a\n" in capsys.readouterr().out      # as Lean prints it, not as Markdown
    cell_cards.submit_cell("rw [add_succ]\n")
    cell_cards.submit_cell("rw [add_zero a]\n")
    out = capsys.readouterr().out
    assert "Did not find the pattern" in out and "→ Again" in out and "rw [add_zero]" in out
    cell_cards.next_card()
    assert sent == [(5, 1)] and asked == ["rw [add_succ]", "rw [add_zero a]"]
    assert json.loads(card_times_rows()[-1])["kind"] == "lean"


def card_times_rows():
    import card_times
    return card_times.LOG.read_text().splitlines()


def test_a_command_in_a_submit_cell_never_reaches_lean(lean, sent, capsys):
    results, asked = lean
    cell_cards.start(kinds=["lean"])
    cell_cards.submit_cell("give_up()\n")
    assert asked == [] and "→ Again" in capsys.readouterr().out


def test_a_lean_timeout_in_a_cell_leaves_the_card_due(lean, sent, capsys):
    results, asked = lean
    results += [lean_check.Result(False, "Lean took too long.", timed_out=True)]
    cell_cards.start(kinds=["lean"])
    cell_cards.submit_cell("rw [add_zero]\n")
    assert "Couldn't check it (Lean took too long); leaving this card due." in capsys.readouterr().out
    cell_cards.next_card()
    assert sent == []


def test_anki_closing_mid_session_with_a_lean_card(lean, monkeypatch, capsys):
    results, asked = lean
    results += [lean_check.Result(True, "")]
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: [lcard(), lcard(6)])
    cell_cards.start(kinds=["lean"])
    cell_cards.submit_cell("rw [add_zero]\n")

    def down(action, **params):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(exec_cards, "anki", down)
    # the first card from start(), the same card again at the top of the cell's output, then the next one
    assert capsys.readouterr().out.count("⊢ succ (a + 0) = succ a") == 3
    cell_cards.give_up()
    assert "not recorded" in capsys.readouterr().out


def test_lean_cards_in_cells_are_skipped_when_lean_is_missing(lean, monkeypatch, capsys):
    monkeypatch.setattr(lean_check, "available", lambda: False)
    cell_cards.start(kinds=["lean"])
    assert "Lean cards skipped: lean isn't installed (1 left due)." in capsys.readouterr().out
    assert cell_cards.SESSION.current is None


def test_start_refuses_an_unknown_kind(recorder, capsys):
    cell_cards.start(kinds=["leen"])
    out = capsys.readouterr().out.strip().splitlines()
    assert "leen" in out[0] and len(out) == 1 and recorder.queries == []


# ---------- code cards in cells, and every kind mixed ----------

def ccard(card_id=7, answer="xs.sum()"):
    return exec_cards.Card(card_id, "Add up `xs`.", "import numpy as np\nxs = np.array([1.0, 2.0, 4.0])",
                           answer, "", "The total.")


@pytest.fixture
def code(monkeypatch, recorder):
    pytest.importorskip("numpy")
    monkeypatch.setattr(exec_cards, "due_cards", lambda new=0: [ccard(7), ccard(8, "xs.max()")])
    return recorder


def test_a_code_card_passes_in_a_cell_and_the_next_one_is_shown_at_once(code, sent, capsys):
    cell_cards.start(kinds=["code"])
    cell_cards.submit_cell("\nnp.sum(xs)\n")
    out = capsys.readouterr().out
    assert sent == []                                         # held, so lower() can still reach it
    assert "→ Good" in out and "The total." in out and "Card's version: xs.sum()" in out
    # from start(), again at the top of the cell's output, then the next card (it has the same front)
    assert cell_cards.SESSION.current.card_id == 8 and out.count("Add up `xs`.") == 3
    cell_cards.submit_cell("xs.max()")
    assert sent[0] == (7, 3)                                  # sent with the next submit


def test_a_code_card_missed_in_a_cell_is_again_and_says_why(code, sent, capsys):
    cell_cards.start(kinds=["code"])
    cell_cards.submit_cell("xs.max()")
    assert "Not quite" in capsys.readouterr().out and sent == []
    cell_cards.submit_cell("xs.sum()")
    cell_cards.submit_cell("xs.max()")
    assert sent[0] == (7, 1)


def test_asides_in_a_cell_are_never_graded(code, sent, capsys):
    cell_cards.start(kinds=["code"])
    capsys.readouterr()
    cell_cards.submit_cell("i")
    cell_cards.submit_cell("= xs * 2")
    out = capsys.readouterr().out
    assert "xs" in out and "(3,)" in out and "✅" not in out and "❌" not in out
    assert cell_cards.SESSION.misses == 0 and cell_cards.SESSION.pending is None and sent == []


def test_a_code_card_variant_shown_in_a_cell_is_the_one_checked(code, sent, capsys, monkeypatch):
    v = {"front": "The largest of `ys`.", "setup": "import numpy as np\nys = np.array([3, 9, 5])", "answer": "ys.max()"}
    stored = ccard(7)
    stored.variants = [v]
    s = cell_cards.Session([(exec_cards.CodeKind(), stored)])
    s.rng = _Last()
    monkeypatch.setattr(cell_cards, "SESSION", s)
    cell_cards.next_card()
    assert "The largest of ys." in capsys.readouterr().out
    cell_cards.submit_cell("xs.sum()")                        # the stored card's answer: its inputs aren't here
    assert "NameError" in capsys.readouterr().out and sent == []
    cell_cards.submit_cell("i")
    assert "ys" in capsys.readouterr().out
    cell_cards.submit_cell("max(ys)")
    out = capsys.readouterr().out
    assert sent == [(7, 3)] and "Card's version: ys.max()" in out and "The total." in out


def test_giving_up_a_code_card_holds_it_until_it_is_typed(code, sent, capsys):
    cell_cards.start(kinds=["code"])
    cell_cards.give_up()
    assert "Answer: xs.sum()" in capsys.readouterr().out
    cell_cards.next_card()
    assert sent == [] and cell_cards.SESSION.current.card_id == 7      # still owed
    cell_cards.submit_cell("xs.sum()")
    assert sent == [] and cell_cards.SESSION.current.card_id == 8
    cell_cards.submit_cell("xs.max()")
    assert sent[0] == (7, 1)


def test_mixed_start_holds_every_kind_and_shuffles(code, monkeypatch):
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [card(40 + len(deck))])
    order = []
    monkeypatch.setattr(cell_cards.random, "shuffle", lambda q: (order.append(len(q)), q.reverse()))
    cell_cards.start(kinds=cell_cards.ALL, mix=True, dry_run=True)
    core = cell_cards.SESSION._core
    kinds = [cell_cards.SESSION.review.kind.key] + [k.key for k, _ in core.queue]
    assert order == [4] and kinds == ["ml", "dsa", "code", "code"]


def test_new_counts_reach_each_kind(monkeypatch, recorder):
    asked = {}
    monkeypatch.setattr(exec_cards, "due_cards", lambda new=0: asked.update(code=new) or [])
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: asked.update({deck: new}) or [])
    cell_cards.start(new={"code": 3, "dsa": 2}, kinds=cell_cards.ALL, mix=True)
    assert asked == {"code": 3, cell_cards.CELL_DECK: 2, cell_cards.ML_DECK: 0}


# ---------- from the final review ----------

def test_a_refused_start_keeps_the_running_session_and_its_grade(two, sent, monkeypatch, capsys):
    monkeypatch.setattr(cell_cards, "SESSION", two)
    two.submit(RIGHT)
    cell_cards.start(kinds=["leen"])
    assert cell_cards.SESSION is two and two._core.held.pending == 3
    cell_cards.finish()
    assert sent == [(42, 3)]


def test_a_kind_named_twice_is_drilled_once(recorder, sent, monkeypatch):
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [card()])
    cell_cards.start(kinds=["dsa", "dsa"])
    cell_cards.submit_cell(RIGHT)
    cell_cards.next_card()
    assert sent == [(42, 3)]


def test_a_lean_card_can_be_left_after_giving_up_when_lean_times_out(lean, sent, capsys):
    results, asked = lean
    results += [lean_check.Result(False, "Lean took too long.", timed_out=True)]
    cell_cards.start(kinds=["lean"])
    cell_cards.give_up()
    cell_cards.submit_cell("rw [add_zero]\n")
    assert "Couldn't check it (Lean took too long). next_card() to go on." in capsys.readouterr().out
    cell_cards.next_card()
    assert sent == [(5, 1)]


def test_skip_is_refused_after_a_give_up(session, sent, capsys):
    session.give_up()
    session.skip()
    assert "The grade stands" in capsys.readouterr().out and session.current is not None


def test_start_takes_one_kind_as_a_string_and_names_it_when_nothing_is_due(lean, monkeypatch, capsys):
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: [])
    cell_cards.start(kinds="lean")
    assert capsys.readouterr().out.strip().endswith('No lean cards due. start(new=5, kinds=["lean"]) pulls in new ones.')
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: [lcard()])
    monkeypatch.setattr(lean_check, "available", lambda: False)
    cell_cards.start(kinds=["lean"])
    assert "No lean cards due" not in capsys.readouterr().out       # they are due; lean is missing


def test_adder_tags_a_rated_card_and_only_a_rated_card(tmp_path, recorder):
    import add_cell_cards
    assert add_cell_cards.main([_cards_file(tmp_path, [_draft(rating=4), _draft(front="Sum it again.")])]) == 0
    rated, plain = recorder.added
    assert set(rated["tags"]) == {"exec::cell", "topic::arrays", "rating::4"}
    assert set(plain["tags"]) == {"exec::cell", "topic::arrays"}


def _due_with_tags(monkeypatch, tags):
    def anki(action, **params):
        if action == "findCards":
            return [7] if "is:due" in params["query"] else []
        if action == "cardsInfo":
            f = {"Front": "Sum the list.", "Setup": SETUP, "Solution": SOLUTION, "Tests": TESTS, "Notes": "", "Variants": ""}
            return [{"cardId": 7, "note": 70, "fields": {k: {"value": v} for k, v in f.items()}}]
        if action == "notesInfo":
            assert params["notes"] == [70]
            return [{"noteId": 70, "tags": tags}]
        raise AssertionError(f"unexpected {action}")
    monkeypatch.setattr(exec_cards, "anki", anki)
    (c,) = cell_cards.due_cell_cards()
    return c


def test_a_due_card_carries_the_rating_its_note_is_tagged_with(monkeypatch):
    assert _due_with_tags(monkeypatch, ["dsa", "rating::5"]).rating == 5
    assert _due_with_tags(monkeypatch, ["dsa"]).rating is None
    assert _due_with_tags(monkeypatch, ["rating::x"]).rating is None


def _rated(card_id=42, rating=5):
    c = card(card_id)
    c.rating = rating
    return c


def test_the_drill_shows_a_rating_before_the_question(recorder, capsys):
    cell_cards.Session([_rated()]).next_card()
    out = capsys.readouterr().out
    assert out.index("Rating 5 · whole problem, atoms combined") < out.index("Sum the list.")


def test_the_drill_can_hide_ratings_and_an_unrated_card_looks_as_before(recorder, capsys):
    cell_cards.Session([card()]).next_card()
    plain = capsys.readouterr().out
    cell_cards.Session([_rated()], ratings=False).next_card()
    assert capsys.readouterr().out == plain
    assert "Rating" not in plain


def test_start_takes_ratings(recorder):
    cell_cards.start(ratings=False)
    assert cell_cards.SESSION.ratings is False
    cell_cards.start()
    assert cell_cards.SESSION.ratings is True


def test_the_drill_starts_even_if_the_ratings_cannot_be_read(monkeypatch):
    def anki(action, **params):
        if action == "findCards":
            return [7] if "is:due" in params["query"] else []
        if action == "cardsInfo":
            f = {"Front": "Sum the list.", "Setup": SETUP, "Solution": SOLUTION, "Tests": TESTS, "Notes": "", "Variants": ""}
            return [{"cardId": 7, "note": 70, "fields": {k: {"value": v} for k, v in f.items()}}]
        raise RuntimeError("notesInfo: no such action")
    monkeypatch.setattr(exec_cards, "anki", anki)
    (c,) = cell_cards.due_cell_cards()
    assert c.rating is None and c.front == "Sum the list."


def test_start_says_how_many_cards_are_not_yet_seen(monkeypatch, capsys):
    def anki(action, **params):
        if action == "findCards":
            return list(range(5)) if "is:new" in params["query"] else []
        return []
    monkeypatch.setattr(exec_cards, "anki", anki)
    cell_cards.start()
    assert "Not yet seen: DSA 5 (today's new cards included)." in capsys.readouterr().out


def test_unseen_prints_the_line_on_request(monkeypatch, capsys):
    monkeypatch.setattr(exec_cards, "anki", lambda action, **params: [1, 2, 3] if action == "findCards" else [])
    cell_cards.unseen(kinds=["dsa", "ml"])
    out = capsys.readouterr().out.strip().splitlines()
    assert out[0] == "Not yet seen: DSA 3 · ML 3 (today's new cards included)."
    assert out[1] == "No new DSA cards can come yet. Waiting for their notebook to be finished: no notebook yet (3)"


def _nb_tags(src):
    """The `nb::` tag a card from this Source carries ("dsa/arrays/09-prefix" -> nb::arrays/09)."""
    m = re.search(r"(\w+)/(\d\d)-", src)
    return [f"nb::{m.group(1)}/{m.group(2)}"] if m else []


def _deck_of_new(sources):
    """A fake Anki whose new cards have these Sources, by card id, and the matching nb:: tags."""
    def anki(action, **params):
        if action == "findCards":
            return list(sources) if params["query"].endswith("is:new -is:suspended") else []
        if action == "cardsInfo":
            f = {"Front": "Sum the list.", "Setup": SETUP, "Solution": SOLUTION, "Tests": TESTS, "Notes": "", "Variants": ""}
            return [{"cardId": c, "note": c, "fields": {**{k: {"value": v} for k, v in f.items()}, "Source": {"value": sources[c]}}}
                    for c in params["cards"]]
        if action == "notesInfo":
            return [{"noteId": n, "tags": ["exec::cell", *_nb_tags(sources[n])]} for n in params["notes"]]
        return []
    return anki


@pytest.fixture
def all_finished(monkeypatch):
    monkeypatch.setattr(card_hold, "released", lambda key: True)


def test_new_cards_come_one_notebook_at_a_time_oldest_notebook_first(monkeypatch, all_finished):
    sources = {11: "dsa/arrays/09-prefix", 12: "dsa/arrays/03-ranges", 13: "", 14: "dsa/arrays/09-prefix", 15: "dsa/arrays/03-ranges"}
    monkeypatch.setattr(exec_cards, "anki", _deck_of_new(sources))
    assert [c.card_id for c in cell_cards.due_cell_cards(new=3)] == [12, 15, 11]
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == [12, 15, 11, 14]   # 13 names no notebook: it waits


def test_a_new_dsa_card_waits_until_its_notebook_is_finished_again(monkeypatch, capsys):
    """The second pass (Dec 6): arrays/10 is reset to blank, so its cards wait even though they were
    added when it was first finished. The hold comes before the count, and order is kept."""
    sources = {11: "dsa/arrays/10-triple", 12: "dsa/arrays/03-ranges", 13: "dsa/arrays/10-triple", 14: "dsa/arrays/09-prefix"}
    monkeypatch.setattr(exec_cards, "anki", _deck_of_new(sources))
    asked = []
    monkeypatch.setattr(card_hold, "released", lambda key: asked.append(key) or key != "arrays/10")
    assert [c.card_id for c in cell_cards.due_cell_cards(new=3)] == [12, 14]
    assert capsys.readouterr().out.strip() == "Held back: 2 new DSA card(s) waiting for their notebooks (2 on arrays/10)."
    assert sorted(set(asked)) == ["arrays/03", "arrays/09", "arrays/10"]


def test_ml_cell_cards_are_held_the_same_way(monkeypatch, capsys):
    sources = {21: "cnns/01-modules", 22: "cnns/02-conv"}
    monkeypatch.setattr(exec_cards, "anki", _deck_of_new(sources))
    monkeypatch.setattr(card_hold, "released", lambda key: key == "cnns/01")
    assert [c.card_id for c in cell_cards.due_cell_cards(new=5, deck=cell_cards.ML_DECK)] == [21]
    assert "1 new ML card(s)" in capsys.readouterr().out


def test_new_cards_keep_ankis_order_if_their_notebooks_cannot_be_read(monkeypatch):
    def anki(action, **params):
        if action == "findCards":
            return [5, 4] if "is:new" in params["query"] else []
        if action == "cardsInfo" and len(params["cards"]) == 2 and not anki.asked:
            anki.asked = True
            raise RuntimeError("busy")
        if action == "cardsInfo":
            f = {"Front": "Q", "Setup": SETUP, "Solution": SOLUTION, "Tests": TESTS, "Notes": "", "Variants": ""}
            return [{"cardId": c, "note": c, "fields": {k: {"value": v} for k, v in f.items()}} for c in params["cards"]]
        return []
    anki.asked = False
    monkeypatch.setattr(exec_cards, "anki", anki)
    monkeypatch.setattr(exec_cards, "hold", lambda ids: (list(ids), Counter()))   # the hold is tested on its own
    assert [c.card_id for c in cell_cards.due_cell_cards(new=1)] == [5]


def test_waiting_line_lists_notebooks_in_the_order_their_cards_will_come(monkeypatch, capsys, all_finished):
    sources = {11: "dsa/arrays/09-prefix", 12: "dsa/arrays/03-ranges", 14: "dsa/arrays/09-prefix"}
    monkeypatch.setattr(exec_cards, "anki", _deck_of_new(sources))
    assert cell_cards.waiting_line() == "New DSA cards come in this order: arrays 03 (1) · arrays 09 (2)"


def test_waiting_line_says_which_cards_wait_on_which_notebook(monkeypatch):
    sources = {11: "dsa/arrays/09-prefix", 12: "dsa/arrays/10-triple", 13: "dsa/arrays/11-dutch", 14: "dsa/arrays/10-triple"}
    monkeypatch.setattr(exec_cards, "anki", _deck_of_new(sources))
    monkeypatch.setattr(card_hold, "released", lambda key: key == "arrays/09")
    assert cell_cards.waiting_line() == ("New DSA cards come in this order: arrays 09 (1). "
                                         "Waiting for their notebook to be finished: arrays 10 (2) · arrays 11 (1)")
    monkeypatch.setattr(card_hold, "released", lambda key: False)
    assert cell_cards.waiting_line() == ("No new DSA cards can come yet. "
                                         "Waiting for their notebook to be finished: arrays 09 (1) · arrays 10 (2) · arrays 11 (1)")


def test_start_cuts_new_cards_to_the_wip_limit_and_says_so(monkeypatch, capsys):
    """His call, Dec 18: a kind gets new cards only while it has fewer than its limit unsettled."""
    asked = {}
    monkeypatch.setattr(exec_cards, "anki", lambda action, **params: [])
    monkeypatch.setattr(wip, "unsettled", lambda name, anki=None: {"DSA": 39, "ML": 12}[name])
    monkeypatch.setattr(wip, "shown_today", lambda name, anki=None: 0)
    monkeypatch.setattr(cell_cards.CellKind, "due", lambda self, new=0: asked.update({self.key: new}) or [])
    cell_cards.start(new={"dsa": 8, "ml": 5}, kinds=["dsa", "ml"])
    out = capsys.readouterr().out
    assert asked == {"dsa": 0, "ml": 3}
    assert "DSA: no new to come today (39 still settling, limit 15)" in out and "ML: 3 new to come today (12 still settling, limit 15)" in out


# A %%submit cell's output replaces what the cell showed before, and that is where the question was
# (it came under the rule after the last pass). So each run of the cell shows the question again.

def test_a_miss_in_a_submit_cell_shows_the_question_again(session, monkeypatch, capsys):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    capsys.readouterr()
    cell_cards.submit_cell(WRONG)
    out = capsys.readouterr().out
    assert out.startswith("Sum the list.") and "Fix and resubmit" in out


def test_a_pass_in_a_submit_cell_shows_its_question_then_the_next(recorder, monkeypatch, capsys):
    s = cell_cards.Session([card(), cell_cards.CellCard(43, "Count the list.", SETUP, SOLUTION, TESTS, "")])
    s.next_card()
    monkeypatch.setattr(cell_cards, "SESSION", s)
    capsys.readouterr()
    cell_cards.submit_cell(RIGHT)
    out = capsys.readouterr().out
    assert out.startswith("Sum the list.") and out.index("Passed") < out.index("Count the list.")
    assert out.count("Sum the list.") == 1 and out.count("Count the list.") == 1


def test_giving_up_in_a_submit_cell_shows_the_question_again(session, monkeypatch, capsys):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    capsys.readouterr()
    cell_cards.submit_cell("give_up()\n")
    assert capsys.readouterr().out.startswith("Sum the list.")


def test_moving_on_in_a_submit_cell_shows_only_the_next_question(recorder, monkeypatch, capsys):
    s = cell_cards.Session([card(), cell_cards.CellCard(43, "Count the list.", SETUP, SOLUTION, TESTS, "")])
    s.next_card()
    monkeypatch.setattr(cell_cards, "SESSION", s)
    capsys.readouterr()
    cell_cards.submit_cell("skip()\n")
    out = capsys.readouterr().out
    assert "Sum the list." not in out and "Count the list." in out


def test_eli5_for_the_passed_card_leaves_the_new_question_on_screen(recorder, monkeypatch, capsys):
    monkeypatch.setattr(exec_cards.explainer, "explain", lambda *a: "because")
    s = cell_cards.Session([card(), cell_cards.CellCard(43, "Count the list.", SETUP, SOLUTION, TESTS, "")])
    s.next_card()
    monkeypatch.setattr(cell_cards, "SESSION", s)
    cell_cards.submit_cell(RIGHT)
    capsys.readouterr()
    cell_cards.submit_cell("eli5()\n")
    out = capsys.readouterr().out
    assert out.startswith("Explaining the card you just passed") and out.rstrip().endswith("Count the list.")


# A Lean proof built a line at a time: a %%submit of lines that run and leave goals shows the
# goals left, and is neither a miss nor a grade (his call, Dec 7).

def plcard(card_id=6):
    return lean_cards.LeanCard(card_id, "Prove it.\n\nn : MyNat\n⊢ succ n = n + 1", "proof", "(n : MyNat)",
                               "succ n = n + 1", [], "rw [one_eq_succ_zero]\nrw [add_succ]\nrw [add_zero]\nrfl",
                               "add_succ", "", [])


def as_trace(r):
    return r if isinstance(r, lean_check.Trace) else lean_check.Trace(r, [])


@pytest.fixture
def proof(monkeypatch, recorder):
    results = []
    monkeypatch.setattr(lean_check, "trace_proof", lambda context, goal, typed, after: as_trace(results.pop(0)))
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: [plcard()])
    return results


def test_an_unfinished_proof_in_a_cell_shows_the_goals_left_and_is_no_miss(proof, sent, capsys):
    proof += [lean_check.Result(False, "n : MyNat\n⊢ succ n = n + succ 0", partial=True), lean_check.Result(True, "")]
    cell_cards.start(kinds=["lean"])
    capsys.readouterr()
    cell_cards.submit_cell("rw [one_eq_succ_zero]\n")
    out = capsys.readouterr().out
    assert "Runs so far. Goals left:" in out and "⊢ succ n = n + succ 0" in out
    assert "✗" not in out and "give_up()" in out
    assert cell_cards.SESSION.misses == 0 and cell_cards.SESSION.pending is None
    cell_cards.submit_cell("rw [one_eq_succ_zero]\nrw [add_succ]\nrw [add_zero]\nrfl\n")
    assert "→ Good" in capsys.readouterr().out and sent == [(6, 3)]


def test_an_unfinished_proof_while_relearning_asks_for_no_follow_up(proof, sent, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(exec_cards.explainer, "explain", lambda *a: asked.append(a) or "because")
    proof += [lean_check.Result(False, "⊢ succ n = n + succ 0", partial=True)]
    cell_cards.start(kinds=["lean"])
    cell_cards.eli5()
    cell_cards.submit_cell("rw [one_eq_succ_zero]\n")
    out = capsys.readouterr().out
    assert len(asked) == 1 and "Runs so far. Goals left:" in out and "The grade stays Again." in out


# ---------- When a card comes back is said when it is graded, not under the next card ----------


def test_a_pass_says_when_the_card_comes_back_and_the_held_grade_goes_out_silently(two, sent, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(exec_cards, "next_due", lambda c, ease: asked.append((c.card_id, ease)) or "in 6 days")
    capsys.readouterr()
    two.submit(SOLUTION)
    out = capsys.readouterr().out
    assert "→ Good, back in 6 days\n" in out and asked == [(42, 3)] and sent == []
    two.lower()
    assert "→ Hard, back in 6 days for the card you just passed" in capsys.readouterr().out
    two.submit(SOLUTION)
    assert sent[0] == (42, 2) and "card before" not in capsys.readouterr().out


class FakeShell:
    def __init__(self):
        self.replaced: list[str] = []

    def set_next_input(self, text, replace=False):
        assert replace
        self.replaced.append(text)


@pytest.fixture
def shell(monkeypatch):
    import IPython
    sh = FakeShell()
    monkeypatch.setattr(IPython, "get_ipython", lambda: sh)
    return sh


def test_a_new_card_starts_the_cell_over_with_its_block_as_comments(recorder, shell, monkeypatch):
    front = "```\nf(xs: list[int]) -> int\n0 <= len(xs) <= 10\n```\n\nSum the list."
    s = cell_cards.Session([cell_cards.CellCard(n, front, SETUP, SOLUTION, TESTS, "") for n in (42, 43)])
    s.next_card()
    monkeypatch.setattr(cell_cards, "SESSION", s)
    cell_cards.submit_cell(RIGHT)
    assert shell.replaced == ["%%submit\n# f(xs: list[int]) -> int\n# 0 <= len(xs) <= 10\n"]


def test_a_miss_leaves_his_code_in_the_cell(session, shell, monkeypatch):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    cell_cards.submit_cell("solve()")
    assert shell.replaced == []


def test_a_card_without_a_block_gets_a_bare_submit_cell(two, shell, monkeypatch):
    monkeypatch.setattr(cell_cards, "SESSION", two)
    cell_cards.submit_cell(RIGHT)
    assert shell.replaced == ["%%submit\n"]


def test_rerunning_start_brings_no_fresh_batch_of_new_cards(monkeypatch, capsys):
    """His point, Dec 18: start(new=...) and start_today() ask for the day's total, not "N more".
    The cards of a kind first shown today are taken off, then the WIP limit applies on top."""
    asked = []
    shown = {"DSA": 0}
    monkeypatch.setattr(exec_cards, "anki", lambda action, **params: [])
    monkeypatch.setattr(wip, "unsettled", lambda name, anki=None: 0)
    monkeypatch.setattr(wip, "shown_today", lambda name, anki=None: shown[name])
    monkeypatch.setattr(cell_cards.CellKind, "due", lambda self, new=0: asked.append(new) or [])
    cell_cards.start(new={"dsa": 5})
    shown["DSA"] = 5          # the first run's five were all shown
    cell_cards.start(new={"dsa": 5})
    shown["DSA"] = 3          # a run where only three were reached
    cell_cards.start(new={"dsa": 5})
    out = capsys.readouterr().out
    assert asked == [5, 0, 2]
    assert "DSA: no new to come today (5 of 5 already shown)" in out and "DSA: 2 new to come today (3 of 5 already shown)" in out


def test_what_is_left_today_then_meets_the_wip_limit(monkeypatch, capsys):
    monkeypatch.setattr(exec_cards, "anki", lambda action, **params: [])
    monkeypatch.setattr(wip, "unsettled", lambda name, anki=None: 13)
    monkeypatch.setattr(wip, "shown_today", lambda name, anki=None: 2)
    asked = []
    monkeypatch.setattr(cell_cards.CellKind, "due", lambda self, new=0: asked.append(new) or [])
    cell_cards.start(new={"dsa": 8})
    assert asked == [2]       # 8 - 2 shown = 6 left, and 15 - 13 = 2 of room
    out = capsys.readouterr().out
    assert "DSA: 2 new to come today (2 of 8 already shown; 13 still settling, limit 15)" in out


# A rerun of start() or start_today() settles the session it replaces (engine review, Dec 18).


@pytest.fixture
def rerun(monkeypatch, recorder):
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [card(), card(43)])
    cell_cards.start()
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [])
    return recorder


def test_a_rerun_sends_the_grade_held_from_the_last_pass(rerun):
    cell_cards.SESSION.submit(RIGHT)         # card 42 passed: its Good is held while 43 is up
    assert rerun.sent == []
    cell_cards.start()
    assert rerun.sent == [(42, 3)]


def test_a_rerun_sends_the_again_owed_after_giving_up(rerun):
    cell_cards.SESSION.give_up()
    cell_cards.start()
    assert rerun.sent == [(42, 1)]


def test_a_rerun_with_anki_down_still_tries_the_held_grade_first(rerun, monkeypatch, capsys):
    cell_cards.SESSION.submit(RIGHT)
    def down(action, **params):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(exec_cards, "anki", down)
    cell_cards.start()
    assert "not recorded in Anki" in capsys.readouterr().out    # said, never silently dropped


def test_a_rerun_interrupted_while_sending_keeps_the_old_session(rerun, monkeypatch):
    old = cell_cards.SESSION
    old.submit(RIGHT)
    def stop(action, **params):
        raise KeyboardInterrupt
    monkeypatch.setattr(exec_cards, "anki", stop)
    with pytest.raises(KeyboardInterrupt):
        cell_cards.start()
    assert cell_cards.SESSION is old and old._core.held is not None    # the grade is still there to send


@pytest.mark.parametrize("cell", ["", "\n\n", "# def total(xs):\n#     ...\n", "-- a Lean comment\n", "// a Rust comment\n"])
def test_an_empty_or_comment_only_submit_is_no_answer(two, sent, cell, capsys):
    """A double Shift-Enter after a pass runs the prefilled cell again (engine review, Dec 18)."""
    two.submit(RIGHT)
    assert two.submit(cell) is False
    assert "Nothing to check yet" in capsys.readouterr().out
    assert two.misses == 0
    two.submit(RIGHT)
    assert sent == [(42, 3), (43, 3)]


def test_the_cell_drill_stamps_its_rows_as_the_notebook_front_end():
    assert cell_cards.Session([])._core.front_end == "notebook"


def test_present_says_which_variant_it_chose():
    import random
    c = card()
    c.variants = [{"front": "Add them up.", "setup": SETUP, "tests": TESTS}]
    seen = {getattr(cell_cards.dsa_kind().present(c, random.Random(s)), "variant", 0) for s in range(20)}
    assert seen == {0, 1}


# ---------- Leaving a card mid-way (Dec 19): one line in the skip log, nothing asked of him ----------

def skip_lines():
    return card_times.read(card_times.SKIPS)


def test_finishing_with_a_card_up_logs_it_as_abandoned(two, sent):
    two.submit(WRONG)
    two.finish()
    assert [(l["card"], l["outcome"], l["submits"]) for l in skip_lines()] == [(42, "abandoned", 1)] and sent == []


def test_a_session_replaced_with_a_card_up_logs_it_as_abandoned(session, sent):
    session.close()
    assert [(l["card"], l["outcome"]) for l in skip_lines()] == [(42, "abandoned")]


def test_a_card_given_up_or_passed_is_not_abandoned(two, sent):
    two.submit(RIGHT)            # 42 passed and held; 43 is up
    two.give_up()                # 43 graded Again
    two.finish()
    assert skip_lines() == [] and sorted(sent) == [(42, 3), (43, 1)]


def test_a_kernel_closing_with_a_card_up_logs_it_as_abandoned(session, monkeypatch):
    monkeypatch.setattr(cell_cards, "SESSION", session)
    cell_cards._kernel_closing()
    cell_cards._kernel_closing()
    assert [(l["card"], l["outcome"]) for l in skip_lines()] == [(42, "abandoned")]


def _deck_with_exercises(sources, exercise, reviews, suspended=()):
    """`_deck_of_new`, where the cards in `exercise` are exercise cards and `reviews` gives every
    exercise card's review eases by id (cards not new and not in `sources` included)."""
    base = _deck_of_new(sources)

    def anki(action, **params):
        if action == "findCards" and params["query"].endswith(" -tag:src::notebook::*"):   # unquoted: Anki reads "-tag:..." as no match
            key = re.search(r'tag:nb::([\w/]+)', params["query"]).group(1)
            return [c for c in reviews if f"nb::{key}" in _tags(c) and c not in suspended]
        if action == "notesInfo":
            return [{"noteId": n, "tags": _tags(n)} for n in params["notes"]]
        if action == "getReviewsOfCards":
            anki.asked.append(sorted(params["cards"]))
            return {str(c): [{"ease": e} for e in reviews[c]] for c in params["cards"] if reviews[c]}
        return base(action, **params)

    def _tags(c):
        src = sources.get(c, "dsa/arrays/09-prefix" if c < 100 else "dsa/arrays/10-triple")
        return ["exec::cell", *_nb_tags(src), "src::notebook-exercise" if c in exercise or c not in sources
                else "src::notebook::" + _nb_tags(src)[0][4:].replace("/", "-")]
    anki.asked = []
    return anki


def test_drafted_cards_come_after_their_notebooks_exercise_cards_have_each_passed(monkeypatch, capsys, all_finished):
    """Experiment 7 (Dec 19): exercise cards first; drafted cards wait until each exercise card has passed once."""
    # arrays/09: old exercise card 50 passed, new exercise card 12 never shown -> drafted 11 waits.
    # arrays/10: exercise cards 150 and 151 each passed once (a Hard first, then Good) -> drafted 13 and 14 come.
    sources = {11: "dsa/arrays/09-prefix", 12: "dsa/arrays/09-prefix", 13: "dsa/arrays/10-triple", 14: "dsa/arrays/10-triple"}
    reviews = {50: [3], 12: [], 150: [2, 3], 151: [4]}
    fake = _deck_with_exercises(sources, exercise={12}, reviews=reviews)
    monkeypatch.setattr(exec_cards, "anki", fake)
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == [12, 13, 14]
    assert capsys.readouterr().out.strip() == (
        "Held back: 1 drafted DSA card(s) until each exercise card of their notebook has passed once (1 on arrays/09).")
    assert cell_cards.waiting_line() == ("New DSA cards come in this order: arrays 09 (1) · arrays 10 (2). "
                                         "Drafted cards waiting for each exercise card of their notebook to pass once: arrays 09 (1)")


def test_a_miss_is_not_a_pass_and_a_suspended_exercise_card_is_not_waited_for(monkeypatch, all_finished):
    sources = {11: "dsa/arrays/09-prefix"}
    monkeypatch.setattr(exec_cards, "anki", _deck_with_exercises(sources, exercise=set(), reviews={50: [1, 2], 51: [3]}))
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == []
    monkeypatch.setattr(exec_cards, "anki", _deck_with_exercises(sources, exercise=set(), reviews={50: [1, 2], 51: [3]},
                                                                 suspended={50}))
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == [11]


def test_if_anki_cannot_give_the_reviews_new_cards_come_in_the_old_order(monkeypatch, all_finished):
    sources = {11: "dsa/arrays/09-prefix", 12: "dsa/arrays/09-prefix"}
    fake = _deck_with_exercises(sources, exercise={12}, reviews={12: []})

    def anki(action, **params):
        if action == "getReviewsOfCards":
            raise RuntimeError("busy")
        return fake(action, **params)
    monkeypatch.setattr(exec_cards, "anki", anki)
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == [11, 12]


def test_the_waiting_line_names_both_kinds_of_wait(monkeypatch):
    sources = {11: "dsa/arrays/09-prefix", 12: "dsa/arrays/10-triple"}
    monkeypatch.setattr(exec_cards, "anki", _deck_with_exercises(sources, exercise=set(), reviews={50: []}))
    monkeypatch.setattr(card_hold, "released", lambda key: key == "arrays/09")
    assert cell_cards.waiting_line() == ("No new DSA cards can come yet. Waiting for their notebook to be finished: arrays 10 (1); "
                                         "Drafted cards waiting for each exercise card of their notebook to pass once: arrays 09 (1)")


def test_drafted_cards_of_a_notebook_with_no_exercise_cards_in_play_come_at_once(monkeypatch, all_finished):
    sources = {11: "dsa/arrays/09-prefix"}
    fake = _deck_with_exercises(sources, exercise=set(), reviews={50: []}, suspended={50})
    monkeypatch.setattr(exec_cards, "anki", fake)
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == [11]
    assert fake.asked == []                     # no exercise cards: no reviews to ask for


def test_reviews_keyed_by_number_count_too(monkeypatch, all_finished):
    sources = {11: "dsa/arrays/09-prefix"}
    fake = _deck_with_exercises(sources, exercise=set(), reviews={50: [3]})

    def anki(action, **params):
        reply = fake(action, **params)
        return {int(k): v for k, v in reply.items()} if action == "getReviewsOfCards" else reply
    monkeypatch.setattr(exec_cards, "anki", anki)
    assert [c.card_id for c in cell_cards.due_cell_cards(new=9)] == [11]
def test_rerunning_the_adder_skips_what_anki_already_holds_and_adds_the_rest(tmp_path, monkeypatch, capsys):
    """Dec 18 review: Anki's addNotes refuses a whole batch holding one duplicate, so a rerun failed outright."""
    import add_cell_cards
    added = []

    def fake(action, **params):
        if action == "canAddNotesWithErrorDetail":
            return [{"canAdd": False, "error": "cannot create note because it is a duplicate"} if "Old" in n["fields"]["Front"]
                    else {"canAdd": True} for n in params["notes"]]
        if action == "addNotes":
            assert all("Old" not in n["fields"]["Front"] for n in params["notes"]), "a duplicate reached addNotes"
            added.extend(params["notes"])
            return list(range(100, 100 + len(params["notes"])))
        if action in ("createDeck", "modelFieldNames"):
            return list(cell_cards.CELL_FIELDS) if action == "modelFieldNames" else 1
        raise AssertionError(action)
    monkeypatch.setattr(exec_cards, "anki", fake)
    path = _cards_file(tmp_path, [_draft(front="Old card."), _draft(front="New card.")])
    assert add_cell_cards.main([path]) == 0
    out = capsys.readouterr().out
    assert [n["fields"]["Front"] for n in added] == ["New card."]
    assert "Skipped, Anki says cannot create note because it is a duplicate: Old card." in out
    assert "Added 1 of 2 cards" in out


def test_add_notes_keeps_one_id_per_note_and_adds_as_before_if_anki_cannot_say(monkeypatch):
    calls = []

    def fake(action, **params):
        calls.append(action)
        if action == "canAddNotesWithErrorDetail":
            return [{"canAdd": True}, {"canAdd": False, "error": "cannot create note because it is a duplicate"}, {"canAdd": True}]
        return [7, 9]
    monkeypatch.setattr(exec_cards, "anki", fake)
    notes = [{"fields": {"Front": f}} for f in "abc"]
    assert exec_cards.add_notes(notes) == [7, None, 9]

    def old(action, **params):
        if action == "canAddNotesWithErrorDetail":
            raise RuntimeError("AnkiConnect canAddNotesWithErrorDetail: unsupported action")
        return [1, 2, 3]
    monkeypatch.setattr(exec_cards, "anki", old)
    assert exec_cards.add_notes(notes) == [1, 2, 3]


def test_add_notes_skips_a_repeat_within_the_batch_and_refuses_a_batch_anki_rejects_for_another_reason(monkeypatch, capsys):
    added = []

    def fake(action, **params):
        if action == "canAddNotesWithErrorDetail":
            return [{"canAdd": True} for _ in params["notes"]]
        added.extend(params["notes"])
        return list(range(len(params["notes"])))
    monkeypatch.setattr(exec_cards, "anki", fake)
    notes = [{"modelName": "m", "fields": {"Front": f}} for f in ("a", "b", "a")]
    assert exec_cards.add_notes(notes) == [0, 1, None]
    assert "duplicate of a card earlier in this file: a" in capsys.readouterr().out

    def refusing(action, **params):
        if action == "canAddNotesWithErrorDetail":
            return [{"canAdd": True}, {"canAdd": False, "error": "model was not found: m"}]
        raise AssertionError("nothing may be added")
    monkeypatch.setattr(exec_cards, "anki", refusing)
    with pytest.raises(RuntimeError, match="model was not found"):
        exec_cards.add_notes(notes[:2])

    def down(action, **params):
        raise OSError("connection refused")
    monkeypatch.setattr(exec_cards, "anki", down)
    with pytest.raises(OSError):
        exec_cards.add_notes(notes)
