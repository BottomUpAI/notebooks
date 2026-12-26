"""Shader cards: WGSL answers, checked by rendering them and comparing pictures."""
import json
import pathlib

import numpy as np
import pytest

import card_times
import cell_cards
import drill_core
import exec_cards
import shader_cards as sc

ROOT = pathlib.Path(__file__).resolve().parent.parent

ORANGE = "fn shade(pos: vec2f) -> vec3f {\n    return vec3f(1.0, 0.6, 0.1);\n}"
TEAL = "fn shade(pos: vec2f) -> vec3f {\n    return vec3f(0.0, 0.5, 0.5);\n}"
BROKEN = "fn shade(pos: vec2f) -> vec3f {\n    return vec3f(1.0, 0.6 0.1);\n}"
COLORS = {"ORANGE": (1.0, 0.6, 0.1), "TEAL": (0.0, 0.5, 0.5), "HALF": (0.0, 0.5, 0.5)}


def card(card_id=7, **kw):
    fields = dict(front="Every pixel orange, (1.0, 0.6, 0.1).", setup="", solution="ORANGE", tests="3 5", notes="")
    fields.update(kw)
    return sc.ShaderCard(card_id, **fields)


@pytest.fixture
def fake_gpu(monkeypatch):
    """A scripted GPU: the code is a color's name (after any given lines), and "BROKEN" doesn't compile.
    A color whose name starts with "PULSE" changes with the time. `rendered` lists every call."""
    rendered = []

    def render(code, height, width, time=0.0):
        rendered.append((code, height, width, time))
        name = code.strip().split("\n")[-1]
        if name == "BROKEN":
            raise RuntimeError("Validation Error\n\nShader '' parsing error: expected ',', found '0.1'\n  at line 2")
        picture = np.zeros((height, width, 3))
        picture[:] = (time, 0, 0) if name.startswith("PULSE") else COLORS["ORANGE" if name == "NEARLY" else name]
        if name == "NEARLY":       # orange, with one pixel off
            picture[0, 0] = (1, 1, 1)
        return picture
    monkeypatch.setattr(sc, "_render", render)
    monkeypatch.setattr(sc, "_gpu_problem", lambda: "")
    return rendered


class Anki:
    def __init__(self):
        self.queries, self.sent, self.added, self.decks = [], [], [], []
        self.cards, self.tags, self.fronts = {}, {}, []

    def __call__(self, action, **params):
        if action == "findCards":
            self.queries.append(params["query"])
            query = params["query"].removesuffix(" -is:suspended")
            return [cid for cid, (query_end, _) in self.cards.items() if query.endswith(query_end)]
        if action == "cardsInfo":
            return [{"cardId": cid, "note": cid + 1000, "fields": {k: {"value": v} for k, v in self.cards[cid][1].items()}}
                    for cid in params["cards"]]
        if action == "notesInfo":
            return [{"noteId": n, "tags": self.tags.get(n - 1000, []),
                     "fields": {"Front": {"value": f}}} for n, f in zip(params["notes"], self.fronts or [""] * len(params["notes"]))]
        if action == "findNotes":
            return list(range(2001, 2001 + len(self.fronts)))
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
def anki(monkeypatch):
    a = Anki()
    monkeypatch.setattr(exec_cards, "anki", a)
    return a


def stored(**kw):
    fields = dict(Front="Every pixel orange.", Setup="", Solution="ORANGE", Tests="3 5", Notes="", Source="", Variants="")
    fields.update(kw)
    return fields


# --- the renders a card asks for ---

def test_renders_are_read_one_per_line_with_time_optional():
    assert sc.renders("120 200\n3 5 1.5708\n") == [(120, 200, 0.0), (3, 5, 1.5708)]


def test_a_card_with_no_renders_line_is_broken():
    with pytest.raises(ValueError):
        sc.renders("")
    with pytest.raises(ValueError):
        sc.renders("120")


# --- checking an answer ---

def test_the_same_picture_passes(fake_gpu):
    assert sc.ShaderKind().check(card(), "ORANGE").passed


def test_another_picture_fails_and_says_how_many_pixels_differ(fake_gpu):
    v = sc.ShaderKind().check(card(), "TEAL")
    assert v.state == "failed" and "15 of 15 pixels differ" in v.message and "3 tall and 5 wide" in v.message
    mine, target = v.detail
    assert mine.shape == target.shape == (3, 5, 3) and tuple(target[0, 0]) == COLORS["ORANGE"]
    assert card_times.label(v.message if v.log is None else v.log) == "value"


def test_a_few_pixels_on_an_edge_are_forgiven_as_the_notebook_checks_forgive_them(fake_gpu):
    assert not sc.ShaderKind().check(card(tests="3 5"), "NEARLY").passed          # 1 of 15 is too many
    assert sc.ShaderKind().check(card(tests="120 200", solution="ORANGE"), "NEARLY").passed   # 1 of 24,000 is an edge


def test_a_shader_that_does_not_parse_is_a_typo(fake_gpu):
    v = sc.ShaderKind().check(card(), "BROKEN")
    assert v.state == "typo" and "expected ',', found '0.1'" in v.message and "Validation Error" not in v.message
    assert card_times.label(v.log) in card_times.SLIPS


def test_every_render_must_match_and_the_miss_names_the_time(fake_gpu):
    c = card(solution="PULSE", tests="3 5\n3 5 0.5")
    assert sc.ShaderKind().check(c, "PULSE2").passed                    # red follows the time in both
    monkeypatch_free = sc.ShaderKind().check(card(solution="PULSE", tests="3 5 0.5"), "HALF")
    assert monkeypatch_free.state == "failed" and "at time 0.5" in monkeypatch_free.message
    first = sc.ShaderKind().check(card(solution="ORANGE", tests="3 5\n3 5 0.5"), "TEAL")
    assert first.state == "failed" and "time" not in first.message      # the render at time 0 already differs


def test_what_the_card_gives_is_put_before_the_answer_and_the_reference(fake_gpu):
    sc.ShaderKind().check(card(setup="fn given() {}", solution="ORANGE"), "ORANGE")
    assert {code for code, *_ in fake_gpu} == {"fn given() {}\nORANGE"}


def test_a_gpu_that_fails_for_another_reason_leaves_the_card_due(monkeypatch):
    def render(code, height, width, time=0.0):
        raise OSError("device lost")
    monkeypatch.setattr(sc, "_render", render)
    v = sc.ShaderKind().check(card(), "ORANGE")
    assert v.state == "undecided" and "device lost" in v.message


def test_a_reference_that_does_not_render_is_a_broken_card(fake_gpu):
    import random
    with pytest.raises(drill_core.BrokenCard):
        sc.ShaderKind().present(card(solution="BROKEN"), random.Random(0))


# --- the kind ---

def test_the_front_shows_what_is_given_as_wgsl():
    k = sc.ShaderKind()
    assert k.front(card()) == "Every pixel orange, (1.0, 0.6, 0.1)."
    front = k.front(card(setup="fn inside_circle() {}"))
    assert front.endswith("Given, already in your shader:\n\n```wgsl\nfn inside_circle() {}\n```")


def test_a_variant_brings_its_own_reference(fake_gpu):
    class First:
        def choice(self, options):
            return options[1]
    c = card(variants=[{"front": "Every pixel teal.", "setup": "", "solution": "TEAL", "tests": "3 5"}])
    shown = sc.ShaderKind().present(c, First())
    assert (shown.front, shown.solution, shown.card_id) == ("Every pixel teal.", "TEAL", 7)
    assert sc.ShaderKind().check(shown, "TEAL").passed and not sc.ShaderKind().check(shown, "ORANGE").passed


def test_due_cards_come_from_the_graphics_deck_by_tag_and_new_ones_wait_for_their_notebook(anki, monkeypatch):
    anki.cards = {1: ("is:due", stored()), 2: ("is:new", stored(Front="New one.")), 3: ("is:new", stored(Front="Held."))}
    asked = []

    def released(ids, kind):
        asked.append((list(ids), kind))
        return [i for i in ids if i != 3]
    monkeypatch.setattr(exec_cards, "released", released)
    cards = sc.ShaderKind().due(new=5)
    assert anki.queries[:2] == ['"deck:Boot Camp::Graphics" note:exec-cell-v1 tag:exec::wgsl is:due',
                                '"deck:Boot Camp::Graphics" note:exec-cell-v1 tag:exec::wgsl is:new -is:suspended']
    assert asked == [([2, 3], "shader")]
    assert [c.card_id for c in cards] == [1, 2] and cards[1].front == "New one."
    assert [c.card_id for c in sc.ShaderKind().due(new=0)] == [1]


def test_the_kind_is_registered_with_the_engine_the_cell_drill_and_the_explainer():
    import explainer
    assert "shader" in drill_core.KEYS and "shader" in cell_cards.ALL
    k = drill_core.kind("shader")
    assert isinstance(k, sc.ShaderKind) and (k.key, k.log_name, k.rules) == ("shader", "shader", "shader")
    assert "WGSL" in explainer.KIND_RULES["shader"]
    assert drill_core.SHOWN_AS["shader"] == "Shaders"


def test_without_a_gpu_the_cards_are_skipped_and_left_due(anki, monkeypatch, capsys):
    anki.cards = {1: ("is:due", stored())}
    monkeypatch.setattr(sc, "_gpu_problem", lambda: "no GPU adapter was found")
    cell_cards.start(kinds=["shader"])
    assert "Shader cards skipped: no GPU adapter was found (1 left due)." in capsys.readouterr().out


def test_a_shader_card_drills_in_cells(anki, fake_gpu, capsys):
    anki.cards = {1: ("is:due", stored())}
    cell_cards.start(kinds=["shader"])
    assert "Every pixel orange." in capsys.readouterr().out
    cell_cards.submit_cell("TEAL\n")
    assert "15 of 15 pixels differ" in capsys.readouterr().out
    cell_cards.submit_cell("ORANGE\n")
    out = capsys.readouterr().out
    assert "→ Again" in out and "Reference:\nORANGE" in out
    assert anki.sent == [(1, 1)]                                   # the queue ran out, so the grade went
    row = json.loads(card_times.LOG.read_text().splitlines()[-1])
    assert row["kind"] == "shader" and row["misses"] == ["value"]


def test_a_card_missed_only_by_a_shader_that_did_not_compile_is_again(anki, fake_gpu):
    anki.cards = {1: ("is:due", stored())}
    cell_cards.start(kinds=["shader"])
    cell_cards.submit_cell("BROKEN\n")
    cell_cards.submit_cell("ORANGE\n")
    assert anki.sent == [(1, 1)]      # a compile error is a miss like any other (Dec 18)


# --- the day file and the load report know the kind ---

def test_the_day_files_shaders_line_is_ticked_from_the_log():
    import card_ticks
    from datetime import date
    text = "- [ ] Anki review: go\n  - [ ] Tensors: 1 + 0\n  - [ ] Shaders: 2 + 1\n- [ ] Rowed:\n"
    rows = [{"at": "2026-12-07T09:00:00", "card": n, "kind": "shader"} for n in (1, 2, 3)]
    out = card_ticks.ticked(text, card_ticks.done_today(date(2026, 12, 7), rows))
    assert "  - [x] Shaders: 2 + 1, 3 done" in out and "  - [ ] Tensors: 1 + 0" in out


def test_the_today_page_reads_a_shaders_line():
    import today
    assert today.CARD.match("  - [ ] Shaders: 2 + 1")


def test_the_load_report_has_a_shaders_row():
    import card_load as cl
    how = {label: how for label, _, how in cl.KINDS}
    assert ("Shaders", "exec-cell-v1", how["Shaders"]) in cl.KINDS and '"shader" number' in how["Shaders"]
    assert cl.KIND_DECK["Shaders"] == "Boot Camp::Graphics" and cl.LOG_KIND["shader"] == "Shaders"


# --- drafts and the adder ---

def draft(**kw):
    d = dict(front="Every pixel orange, (1.0, 0.6, 0.1).", setup="", solution="ORANGE", tests="3 5",
             notes="One color for every pixel.", source="Shaders 2", tags=["topic::shaders"], nb="shaders/02")
    d.update(kw)
    return d


def run(tmp_path, drafts, *flags):
    import add_shader_cards
    p = tmp_path / "cards01.json"
    p.write_text(json.dumps(drafts))
    return add_shader_cards.main([str(p), *flags])


def test_a_good_draft_has_no_problems(fake_gpu):
    assert sc.problems([draft(variants=[{"front": "Every pixel teal.", "setup": "", "solution": "TEAL", "tests": "3 5"}])]) == []


def test_drafts_are_refused_for_each_thing_that_would_break_a_review(fake_gpu):
    lines = sc.problems([
        draft(front="No notebook.", nb=""),
        draft(front="Broken.", solution="BROKEN"),
        draft(front="No renders.", tests=""),
        draft(front="Same picture.", variants=[{"front": "Again.", "setup": "", "solution": "ORANGE", "tests": "3 5"}]),
        draft(front="Half a variant.", variants=[{"front": "Teal."}]),
        draft(front="Two lines.", notes="one\ntwo"),
        draft(),
        draft(),
    ])
    text = "\n".join(lines)
    assert "card 1" in text and "no nb" in text
    assert "card 2" in text and "reference does not render" in text and "expected ','" in text
    assert "card 3" in text and "renders" in text
    assert "card 4" in text and "variant 1 draws the same picture as the card" in text
    assert "card 5" in text and "variant 1 needs front, solution and tests" in text
    assert "card 6" in text and "notes must be one line" in text
    assert "card 8" in text and "same front as card 7" in text
    assert len(lines) == 7


def test_a_reference_that_draws_one_flat_color_where_a_shape_is_asked_is_not_our_business_but_black_is(fake_gpu, monkeypatch):
    monkeypatch.setitem(COLORS, "BLACK", (0.0, 0.0, 0.0))
    assert any("all black" in line for line in sc.problems([draft(solution="BLACK")]))


def test_the_adder_stores_wgsl_cards_in_the_graphics_deck(tmp_path, anki, fake_gpu, capsys):
    v = {"front": "Every pixel teal, (0.0, 0.5, 0.5).", "setup": "", "solution": "TEAL", "tests": "3 5"}
    assert run(tmp_path, [draft(setup="fn a() -> f32 { return 1.0 < 2.0; }", variants=[v], rating=2)]) == 0
    (note,) = anki.added
    assert note["modelName"] == "exec-cell-v1" and note["deckName"] == "Boot Camp::Graphics"
    assert set(note["tags"]) == {"exec::wgsl", "nb::shaders/02", "topic::shaders", "rating::2"}
    assert "&lt;" in note["fields"]["Setup"] and note["fields"]["Tests"] == "3 5"
    assert json.loads(exec_cards.decode(note["fields"]["Variants"])) == [v]
    assert anki.decks == ["Boot Camp::Graphics"] and "Added 1 of 1" in capsys.readouterr().out


def test_what_is_stored_reads_back_as_the_card_drafted(tmp_path, anki, fake_gpu):
    d = draft(setup="fn a() {\n    let x = 1 < 2;\n}", solution="ORANGE")
    run(tmp_path, [d])
    anki.cards = {1: ("is:due", anki.added[0]["fields"])}
    (c,) = sc.ShaderKind().due()
    assert (c.front, c.setup, c.solution, c.tests, c.notes) == (d["front"], d["setup"], d["solution"], d["tests"], d["notes"])


def test_a_dry_run_prints_a_line_per_card_and_adds_nothing(tmp_path, anki, fake_gpu, capsys):
    assert run(tmp_path, [draft(), draft(front="Every pixel teal.", solution="TEAL")], "--dry-run") == 0
    out = capsys.readouterr().out
    assert out.count("✓") == 2 and "Dry run: nothing added." in out and anki.added == []


def test_a_problem_refuses_the_whole_file(tmp_path, anki, fake_gpu, capsys):
    assert run(tmp_path, [draft(), draft(front="Broken.", solution="BROKEN")]) != 0
    assert anki.added == [] and "Nothing added" in capsys.readouterr().out


def test_a_front_already_in_the_deck_is_skipped_so_a_file_can_be_run_again(tmp_path, anki, fake_gpu, capsys):
    anki.fronts = [draft()["front"]]
    assert run(tmp_path, [draft(), draft(front="Every pixel teal.", solution="TEAL")]) == 0
    assert [n["fields"]["Front"] for n in anki.added] == ["Every pixel teal."]
    assert "1 already there" in capsys.readouterr().out


# --- the real GPU, and the real drafts ---

def gpu_or_skip():
    pytest.importorskip("wgpu")
    why = sc._gpu_problem()
    if why:
        pytest.skip(why)


def test_on_the_gpu_a_right_shader_passes_and_a_wrong_or_broken_one_is_a_miss():
    gpu_or_skip()
    k = sc.ShaderKind()
    c = card(solution=ORANGE)
    assert k.check(c, ORANGE.replace("    ", "  ")).passed
    assert "15 of 15 pixels differ" in k.check(c, TEAL).message
    v = k.check(c, BROKEN)
    assert v.state == "typo" and card_times.label(v.log) in card_times.SLIPS and v.message.endswith("(line 2, column 27)")


@pytest.mark.parametrize("line, state, says", [
    ("var t = 0.0; for (var i = 0, i < 4; i++) { t += 0.1; } return vec3f(t);", "typo", "expected `;`"),
    ("return vec3f(circle(pos));", "typo", "circle"),
    ("var t = 0.0; for (var i = 0; i < 4; i++) { t = i * 0.4; } return vec3f(t);", "failed", "f32("),
    ("return vec3f(1.0 - step(0.3, pos));", "failed", "`step`"),
    ("return vec3f(vec3f(1.0), 0.5);", "failed", "expects 3 components"),
    ("return pos;", "failed", "not the type it declares"),
])
def test_on_the_gpu_a_typo_is_told_from_a_wrong_type(line, state, says):
    gpu_or_skip()
    v = sc.ShaderKind().check(card(solution=ORANGE), "fn shade(pos: vec2f) -> vec3f {\n    " + line + "\n}")
    assert v.state == state and says in v.message and "Validation Error" not in v.message


def test_on_the_gpu_given_functions_reach_both_shaders_and_time_is_passed():
    gpu_or_skip()
    given = "fn level() -> f32 {\n    return 0.5 + 0.5 * sin(time);\n}"
    shade = "fn shade(pos: vec2f) -> vec3f {\n    return vec3f(level());\n}"
    c = card(setup=given, solution=shade, tests="3 5\n3 5 1.5708")
    assert sc.ShaderKind().check(c, shade).passed
    still = "fn shade(pos: vec2f) -> vec3f {\n    return vec3f(0.5);\n}"
    assert "at time 1.5708" in sc.ShaderKind().check(c, still).message
    broken = sc.ShaderKind().check(c, BROKEN)
    assert broken.message.endswith("(line 2, column 27)")           # counted in his shader, not from the top of what is given


def shader_draft_files():
    return sorted(p for p in ROOT.glob("*/cards[0-9]*.json")
                  if p.parent.name not in ("cards", "tools", "tests", "docs", "data")
                  and sc.is_shader_drafts(json.loads(p.read_text())))


def test_shader_drafts_are_told_from_cell_drafts():
    cell = [{"front": "Sum.", "setup": "", "solution": "def f(): pass", "tests": "assert f() is None"}]
    assert not sc.is_shader_drafts(cell) and sc.is_shader_drafts([draft()])
    assert ROOT / "shaders" / "cards02.json" in shader_draft_files()


@pytest.mark.parametrize("path", shader_draft_files(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_shader_draft_passes_the_adders_validation(path):
    gpu_or_skip()
    assert sc.problems(json.loads(path.read_text())) == []
