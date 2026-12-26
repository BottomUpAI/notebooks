"""A deterministic in-memory AnkiConnect (API version 6) for characterization tests.

`FakeAnki().install(monkeypatch)` routes `anki_connect.request` here, so the drill, the card-count
reports, the adders and push_card_edits run against it unchanged. It is strict: an action, a
parameter or a search term it doesn't know raises NotImplementedError naming it (and is noted in
`unsupported`, since some callers swallow every exception), never a guess.

Replies go through a JSON round trip, as on the wire: int keys become strings, tuples lists.

Time. `now` is a fake clock (epoch seconds), also patched in as `time.time`. Anki's day starts at
04:00; the fake uses 04:00 UTC (run tests with TZ=UTC where a caller converts with local time).
Day numbers (a review card's `due`) count days since 1970-01-01 04:00 UTC.

Scheduling (one 10-minute learning step, as the drill's tests model it; Anki reports an intraday
learning card's `due` in epoch seconds and a review card's as a day number):
  new or learning:  Again/Hard -> learning (type 1, queue 1, due now+600); Good on a new card ->
                    the same 10-minute step, Good on a learning card -> review, ivl 1; Easy -> ivl 4.
  review:           Hard x1.2, Good x2.5, Easy x3.25 (rounded, at least ivl+1), due today+ivl;
                    Again -> relearning (type 3, queue 1, due now+600), ivl halved (min 1), lapses+1.
  relearning:       Again/Hard -> another 10 minutes; Good/Easy -> review at the kept ivl.
Suspend sets queue -1; unsuspend restores the queue from the type, as Anki does.
Every answer appends a revlog entry (id = the clock in ms, bumped past the last id; ivl in days, or
negative seconds for a learning step; type 0 learn, 1 review, 2 relearn).

Search (findCards/findNotes): implicit AND, `or` (AND binds tighter, as in Anki's SQL), `-`,
parentheses, quoted terms; deck:, note:, tag:, is:new|due|learn|review|suspended, prop:ivl|due|
reps|lapses with < <= = != >= >, introduced:N, cid:, nid: (comma lists), and plain text (any field).
`*` and `_` are wildcards and matching is case-insensitive; deck:X and tag:X also match children X::y.
"""

from __future__ import annotations

import copy
import inspect
import json
import math
import re
import time

import anki_connect

ROLLOVER = 4 * 3600
STEP = 600             # the one learning step, seconds
LEARN_AHEAD = 1200     # Anki's is:due also takes learning cards due within 20 minutes
FIRST_ID = 1_700_000_000_000
DUPLICATE = "cannot create note because it is a duplicate"


class AnkiError(Exception):
    """An error AnkiConnect would report in its reply."""


def _glob(value: str) -> str:
    """Anki's wildcards (`*` any run, `_` one character, `\\` escapes) as a regex."""
    out, i = "", 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            out, i = out + re.escape(value[i + 1]), i + 2
            continue
        out += ".*" if ch == "*" else "." if ch == "_" else re.escape(ch)
        i += 1
    return out


def _matches(value: str, name: str, children: bool = False) -> bool:
    return re.fullmatch(_glob(value) + ("(::.*)?" if children else ""), name, re.I | re.S) is not None


def _tokens(query: str) -> list:
    """("(" | ")" | "-" | "or" | ("term", text)) in order."""
    out, i = [], 0
    while i < len(query):
        ch = query[i]
        if ch.isspace():
            i += 1
        elif ch in "()":
            out.append(ch)
            i += 1
        elif ch == "-" and i + 1 < len(query) and not query[i + 1].isspace():
            out.append("-")
            i += 1
        else:
            text, quoted = "", False
            while i < len(query) and (quoted or not (query[i].isspace() or query[i] in "()")):
                if query[i] == "\\" and i + 1 < len(query):
                    text, i = text + query[i:i + 2], i + 2
                    continue
                if query[i] == '"':
                    quoted = not quoted
                else:
                    text += query[i]
                i += 1
            if quoted:
                raise NotImplementedError(f"unterminated quote in search: {query!r}")
            if text.lower() != "and":           # AND is implicit
                out.append("or" if text.lower() == "or" else ("term", text))
    return out


class FakeAnki:
    def __init__(self, now: float = 1_798_000_000.0):
        self.now = float(now)
        self.calls: list[tuple[str, dict]] = []
        self.unsupported: list[str] = []
        self.decks = {"Default": 1}
        self.models: dict[str, dict] = {}
        self.notes: dict[int, dict] = {}     # id -> {model, fields: {name: value}, tags: [..]}
        self.cards: dict[int, dict] = {}     # id -> {note, deck, ord, type, queue, due, ivl, factor, reps, lapses}
        self.revlog: list[dict] = []
        self.next_id = FIRST_ID              # notes and cards share it, so a note id is never a card id
        self.next_small = 2                  # deck and model ids

    # ---------- the wire ----------

    def request(self, action, params=None, timeout=None) -> dict:
        params = json.loads(json.dumps(params or {}))
        self.calls.append((action, copy.deepcopy(params)))
        handler = getattr(self, "on_" + action, None)
        if handler is None:
            self._unsupported(f"action {action!r}")
        try:
            inspect.signature(handler).bind(**params)
        except TypeError:
            self._unsupported(f"parameters {sorted(params)} for {action}")
        try:
            return {"result": json.loads(json.dumps(handler(**params))), "error": None}
        except AnkiError as e:
            return {"result": None, "error": str(e)}

    def _unsupported(self, what: str):
        self.unsupported.append(what)
        raise NotImplementedError(f"FakeAnki doesn't support {what}")

    def install(self, monkeypatch):
        monkeypatch.setattr(anki_connect, "request", self.request)
        monkeypatch.setattr(anki_connect, "pin", lambda: "fake://anki")
        monkeypatch.setattr(time, "time", lambda: self.now)
        return self

    def advance(self, seconds):
        self.now += seconds

    # ---------- time ----------

    def today(self) -> int:
        return math.floor((self.now - ROLLOVER) / 86400)

    def _day_of(self, epoch: float) -> int:
        return math.floor((epoch - ROLLOVER) / 86400)

    # ---------- seeding ----------

    def _id(self) -> int:
        self.next_id += 1
        return self.next_id - 1

    def _create_deck(self, name: str) -> int:
        parts = name.split("::")
        for i in range(1, len(parts) + 1):     # Anki makes the parents too
            if "::".join(parts[:i]) not in self.decks:
                self.decks["::".join(parts[:i])] = self.next_small
                self.next_small += 1
        return self.decks[name]

    def add_note(self, model, deck, fields, tags=(), suspended=False) -> int:
        if model not in self.models:
            self.on_createModel(model, list(fields), cardTemplates=[{"Name": "Card 1", "Front": "", "Back": ""}])
        nid = self._add({"modelName": model, "deckName": deck, "fields": dict(fields), "tags": list(tags)}, make_deck=True)
        if suspended:
            self.on_suspend(self.notes[nid]["cards"])
        return nid

    def _add(self, note: dict, make_deck: bool = False) -> int:
        error = self._refusal(note, make_deck)
        if error:
            raise AnkiError(error)
        model, nid = self.models[note["modelName"]], self._id()
        if make_deck:
            self._create_deck(note["deckName"])
        self.notes[nid] = {"model": note["modelName"], "tags": self._canon(note.get("tags", [])), "cards": [],
                           "fields": {f: note["fields"].get(f, "") for f in model["fields"]}}
        for ord_, _ in enumerate(model["templates"]):
            cid = self._id()
            self.cards[cid] = {"note": nid, "deck": note["deckName"], "ord": ord_, "type": 0, "queue": 0,
                               "due": len(self.cards) + 1, "ivl": 0, "factor": 0, "reps": 0, "lapses": 0}
            self.notes[nid]["cards"].append(cid)
        return nid

    def _refusal(self, note: dict, make_deck: bool = False) -> str:
        model = self.models.get(note.get("modelName"))
        if model is None:
            return f"model was not found: {note.get('modelName')}"
        if note.get("deckName") not in self.decks and not make_deck:
            return f"deck was not found: {note.get('deckName')}"
        if set(note.get("fields", {})) - set(model["fields"]):
            return f"field(s) not in note type: {sorted(set(note['fields']) - set(model['fields']))}"
        first = self._plain(note["fields"].get(model["fields"][0], ""))
        if not first:
            return "cannot create note because it is empty"
        options = note.get("options") or {}
        if options.get("allowDuplicate"):
            return ""
        same_deck = options.get("duplicateScope") == "deck"
        for n in self.notes.values():
            if (n["model"] == note["modelName"] and self._plain(n["fields"][model["fields"][0]]) == first
                    and (not same_deck or any(self.cards[c]["deck"] == note["deckName"] for c in n["cards"]))):
                return DUPLICATE
        return ""

    @staticmethod
    def _plain(field: str) -> str:
        """A first field as Anki compares it for duplicates: HTML stripped, whitespace trimmed."""
        return re.sub(r"<[^>]+>", "", field).strip()

    @staticmethod
    def _canon(tags) -> list:
        """Tags as Anki stores them: deduplicated ignoring case, sorted ignoring case."""
        seen = {}
        for t in tags:
            seen.setdefault(t.lower(), t)
        return sorted(seen.values(), key=str.lower)

    # ---------- answering ----------

    def review(self, card_id, ease, at=None):
        """Answer a card as answerCards does; `at` moves the clock there first."""
        if at is not None:
            self.now = float(at)
        c, ease = self.cards[card_id], int(ease)
        before, last = c["type"], next((r["ivl"] for r in reversed(self.revlog) if r["cid"] == card_id), 0)
        if before in (0, 1):
            if ease == 4 or (ease == 3 and before == 1):
                c.update(type=2, queue=2, ivl=4 if ease == 4 else 1, factor=2500)
            else:
                c.update(type=1, queue=1, due=int(self.now) + STEP)
        elif before == 2:
            if ease == 1:
                c.update(type=3, queue=1, due=int(self.now) + STEP, ivl=max(1, c["ivl"] // 2), lapses=c["lapses"] + 1)
            else:
                c["ivl"] = max(c["ivl"] + 1, round(c["ivl"] * {2: 1.2, 3: 2.5, 4: 3.25}[ease]))
        elif ease <= 2:
            c["due"] = int(self.now) + STEP
        else:
            c.update(type=2, queue=2)
        if c["type"] == 2:
            c["due"] = self.today() + c["ivl"]
        c["reps"] += 1
        rid = max(int(self.now * 1000), self.revlog[-1]["id"] + 1 if self.revlog else 0)
        self.revlog.append({"id": rid, "cid": card_id, "usn": -1, "ease": ease, "factor": c["factor"], "time": 0,
                            "ivl": c["ivl"] if c["queue"] == 2 else -STEP, "lastIvl": last,
                            "type": {0: 0, 1: 0, 2: 1, 3: 2}[before]})

    def _button(self, card_id: int, ease: int) -> str:
        """The label Anki writes over an answer button, by answering a copy."""
        trial = FakeAnki(self.now)
        trial.cards = {card_id: dict(self.cards[card_id])}
        trial.review(card_id, ease)
        c = trial.cards[card_id]
        if c["queue"] == 1:
            return f"<{(c['due'] - int(self.now)) // 60}m"
        d = c["ivl"]
        return f"{d}d" if d < 30 else f"{d / 30:.1f}mo" if d < 365 else f"{d / 365:.1f}y"

    # ---------- search ----------

    def search(self, query: str) -> list[int]:
        """Card ids matching an Anki search, in id order."""
        toks = _tokens(query)
        pos = 0

        def peek():
            return toks[pos] if pos < len(toks) else None

        def take():
            nonlocal pos
            pos += 1
            return toks[pos - 1]

        def any_of():
            parts = [all_of()]
            while peek() == "or":
                take()
                parts.append(all_of())
            return lambda c: any(p(c) for p in parts)

        def all_of():
            parts = []
            while peek() not in (None, ")", "or"):
                parts.append(one())
            if not parts:
                raise NotImplementedError(f"empty clause in search: {query!r}")
            return lambda c: all(p(c) for p in parts)

        def one():
            t = take()
            if t == "-":
                inner = one()
                return lambda c: not inner(c)
            if t == "(":
                inner = any_of()
                if take() != ")":
                    raise NotImplementedError(f"unbalanced parentheses in search: {query!r}")
                return inner
            if isinstance(t, tuple):
                return self._term(t[1])
            raise NotImplementedError(f"unexpected {t!r} in search: {query!r}")

        pred = any_of() if toks else (lambda c: True)
        if pos != len(toks):
            raise NotImplementedError(f"unbalanced parentheses in search: {query!r}")
        return [cid for cid in sorted(self.cards) if pred(cid)]

    def _term(self, term: str):
        key, _, value = term.partition(":") if ":" in term else ("", "", term)
        key = key.lower()
        card, note = self.cards.get, lambda cid: self.notes[self.cards[cid]["note"]]
        if key == "deck":
            return lambda cid: _matches(value, card(cid)["deck"], children=True)
        if key == "note":
            return lambda cid: _matches(value, note(cid)["model"])
        if key == "tag":
            return lambda cid: any(_matches(value, t, children=True) for t in note(cid)["tags"])
        if key in ("cid", "nid") and re.fullmatch(r"\d+(,\d+)*", value):
            ids = {int(v) for v in value.split(",")}
            return lambda cid: (cid if key == "cid" else card(cid)["note"]) in ids
        if key == "introduced" and value.isdigit():
            cutoff = ((self.today() + 1) * 86400 + ROLLOVER - int(value) * 86400) * 1000
            first = {}
            for r in self.revlog:
                first.setdefault(r["cid"], r["id"])
            return lambda cid: first.get(cid, -1) >= cutoff
        if key == "is" and value.lower() in ("new", "due", "learn", "review", "suspended"):
            return getattr(self, "_is_" + value.lower())
        m = re.fullmatch(r"(ivl|due|reps|lapses)(<=|>=|!=|=|<|>)(-?\d+)", value) if key == "prop" else None
        if m:
            prop, op, n = m.group(1), m.group(2), int(m.group(3))
            cmp = {"<": int.__lt__, "<=": int.__le__, "=": int.__eq__, "!=": int.__ne__, ">=": int.__ge__, ">": int.__gt__}[op]
            if prop == "due":
                return lambda cid: (d := self._due_in(cid)) is not None and cmp(d, n)
            return lambda cid: cmp(card(cid)[prop], n)
        if key:
            self._unsupported(f"search term {term!r}")
        return lambda cid: any(re.search(_glob(value), v, re.I | re.S) for v in note(cid)["fields"].values())

    def _due_in(self, cid: int):
        """Days from today to the card's due day (prop:due); None for new and suspended cards."""
        c = self.cards[cid]
        if c["queue"] == 2:
            return c["due"] - self.today()
        return self._day_of(c["due"]) - self.today() if c["queue"] == 1 else None

    def _is_new(self, cid):
        return self.cards[cid]["type"] == 0      # Anki matches suspended new cards too

    def _is_due(self, cid):
        c = self.cards[cid]
        return (c["queue"] == 2 and c["due"] <= self.today()) or (c["queue"] == 1 and c["due"] <= self.now + LEARN_AHEAD)

    def _is_learn(self, cid):
        c = self.cards[cid]
        return c["queue"] == 1 or (c["queue"] < 0 and c["type"] in (1, 3))

    def _is_review(self, cid):
        return self.cards[cid]["type"] in (2, 3)

    def _is_suspended(self, cid):
        return self.cards[cid]["queue"] == -1

    # ---------- actions (on_<action>, with AnkiConnect's parameter names) ----------

    def on_version(self):
        return 6

    def on_deckNames(self):
        return sorted(self.decks)

    def on_createDeck(self, deck):
        return self._create_deck(deck)

    def on_guiDeckBrowser(self):
        return None

    def on_modelNames(self):
        return sorted(self.models)

    def _model(self, name) -> dict:
        if name not in self.models:
            raise AnkiError(f"model was not found: {name}")
        return self.models[name]

    def on_modelFieldNames(self, modelName):
        return list(self._model(modelName)["fields"])

    def on_modelStyling(self, modelName):
        return {"css": self._model(modelName)["css"]}

    def on_modelFieldAdd(self, modelName, fieldName, index=None):
        fields = self._model(modelName)["fields"]
        fields.insert(len(fields) if index is None else index, fieldName)
        for n in self.notes.values():
            if n["model"] == modelName:
                n["fields"] = {f: n["fields"].get(f, "") for f in fields}
        return None

    def on_createModel(self, modelName, inOrderFields, cardTemplates, css="", isCloze=False):
        if modelName in self.models:
            raise AnkiError("Model name already exists")
        self.models[modelName] = {"id": self.next_small, "fields": list(inOrderFields), "css": css,
                                  "templates": [dict(t) for t in cardTemplates]}
        self.next_small += 1
        return {"id": self.models[modelName]["id"], "name": modelName}

    def on_findCards(self, query):
        return self.search(query)

    def on_findNotes(self, query):
        return sorted({self.cards[c]["note"] for c in self.search(query)})

    def on_notesInfo(self, notes):
        out = []
        for nid in notes:
            n = self.notes.get(nid)
            fields = self.models[n["model"]]["fields"] if n else []
            out.append({"noteId": nid, "modelName": n["model"], "tags": list(n["tags"]), "cards": list(n["cards"]),
                        "fields": {f: {"value": n["fields"][f], "order": i} for i, f in enumerate(fields)}}
                       if n else {})
        return out

    def on_cardsInfo(self, cards):
        out = []
        for cid in cards:
            c = self.cards.get(cid)
            if c is None:
                out.append({})
                continue
            note = self.on_notesInfo([c["note"]])[0]
            out.append({"cardId": cid, "note": c["note"], "deckName": c["deck"], "modelName": note["modelName"],
                        "fields": note["fields"], "ord": c["ord"], "type": c["type"], "queue": c["queue"],
                        "due": c["due"], "interval": c["ivl"], "factor": c["factor"], "reps": c["reps"],
                        "lapses": c["lapses"], "nextReviews": [self._button(cid, e) for e in (1, 2, 3, 4)]})
        return out

    def on_answerCards(self, answers):
        took = []
        for a in answers:
            took.append(a["cardId"] in self.cards)
            if took[-1]:
                self.review(a["cardId"], a["ease"])
        return took

    def on_getIntervals(self, cards, complete=False):
        out = []
        for cid in cards:
            ivls = [r["ivl"] for r in self.revlog if r["cid"] == cid]
            if not ivls and not complete:
                raise AnkiError("list index out of range")     # AnkiConnect reads the last revlog row
            out.append(ivls if complete else ivls[-1])
        return out

    def on_getReviewsOfCards(self, cards):
        keys = ("id", "usn", "ease", "ivl", "lastIvl", "factor", "time", "type")
        return {str(cid): [{k: r[k] for k in keys} for r in self.revlog if r["cid"] == cid] for cid in cards}

    def on_cardReviews(self, deck, startID):
        keys = ("id", "cid", "usn", "ease", "ivl", "lastIvl", "factor", "time", "type")
        return [[r[k] for k in keys] for r in self.revlog
                if r["id"] > startID and r["cid"] in self.cards and self.cards[r["cid"]]["deck"] == deck]

    def on_canAddNotesWithErrorDetail(self, notes):
        return [{"canAdd": False, "error": e} if (e := self._refusal(n)) else {"canAdd": True} for n in notes]

    def on_addNotes(self, notes):
        # AnkiConnect refuses the whole batch when any note is refused (exec_cards.add_notes).
        errors, saved = [], copy.deepcopy((self.notes, self.cards, self.next_id))
        ids = []
        for n in notes:
            try:
                ids.append(self._add(n))
            except AnkiError as e:
                errors.append(str(e))
        if errors:
            self.notes, self.cards, self.next_id = saved
            raise AnkiError(str(errors))
        return ids

    def _note(self, nid) -> dict:
        if nid not in self.notes:
            raise AnkiError(f"note was not found: {nid}")
        return self.notes[nid]

    def on_updateNoteFields(self, note):
        n = self._note(note["id"])
        for name, value in note["fields"].items():
            if name in n["fields"]:          # AnkiConnect skips a field the note type lacks
                n["fields"][name] = value
        return None

    def on_addTags(self, notes, tags):
        for nid in notes:
            self._note(nid)["tags"] = self._canon(self.notes[nid]["tags"] + tags.split())
        return None

    def on_removeTags(self, notes, tags):
        drop = {t.lower() for t in tags.split()}
        for nid in notes:
            self._note(nid)["tags"] = [t for t in self.notes[nid]["tags"] if t.lower() not in drop]
        return None

    def on_getTags(self):
        return self._canon(t for n in self.notes.values() for t in n["tags"])

    def _card(self, cid) -> dict:
        if cid not in self.cards:
            raise AnkiError(f"card was not found: {cid}")
        return self.cards[cid]

    def on_suspend(self, cards):
        for cid in cards:
            self._card(cid)["queue"] = -1
        return True

    def on_unsuspend(self, cards):
        for cid in cards:
            c = self._card(cid)
            if c["queue"] == -1:
                c["queue"] = {0: 0, 1: 1, 2: 2, 3: 1}[c["type"]]
        return True

    # ---------- snapshot ----------

    def snapshot(self) -> dict:
        state = {
            "now": self.now, "next_id": self.next_id, "next_small": self.next_small,
            "decks": dict(sorted(self.decks.items())),
            "models": dict(sorted(self.models.items())),
            "notes": [{"id": i, **n} for i, n in sorted(self.notes.items())],
            "cards": [{"id": i, "suspended": c["queue"] == -1, **c} for i, c in sorted(self.cards.items())],
            "revlog": self.revlog,
        }
        return json.loads(json.dumps(state, sort_keys=True))

    def load(self, snapshot):
        s = json.loads(json.dumps(snapshot))
        self.now, self.next_id, self.next_small = s["now"], s["next_id"], s["next_small"]
        self.decks, self.models, self.revlog = s["decks"], s["models"], s["revlog"]
        self.notes = {n.pop("id"): n for n in s["notes"]}
        self.cards = {}
        for c in s["cards"]:
            del c["suspended"]                 # derived from the queue
            self.cards[c.pop("id")] = c
        return self
