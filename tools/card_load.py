"""Card load report: is the pace of new cards sustainable?

Reads the Boot Camp decks over AnkiConnect (Anki must be open) and prints, for each
kind of card and for all of them together:

  seen / total      cards answered at least once, of all cards
  new left          cards never answered
  due               due today, with how many of those are overdue (due before today)
  next 7d           reviews already scheduled per day over the next 7 days, on average,
                    if no new card were added
  new/day           cards first answered per day, averaged over the days you drilled
                    in the last 7
  answers/day       answers per drill day in the last 7
  min/day           minutes per drill day. Where the drills logged shown-to-graded times
                    (drill/card-times.jsonl, from Nov 18, 2026) those are used; a card open
                    longer than AWAY_S counts as you being elsewhere and gets its kind's
                    median. Older days are estimated from the gaps between answers
  young             of reviews of cards seen before but not yet settled, the share right on the
                    first try (the drills grade first try Good, right after a miss Hard, gave up
                    Again). A card's first sitting never counts. This is a learning curve: many
                    cards teach something he first met on the card, so it starts low and is
                    reported, never judged
  settled           the same share for settled cards: ones whose last interval was SETTLED_DAYS
                    or more. This is the recall rate, and the only rate the verdict uses
                    (shown as n=<count> until there are MIN_SETTLED of them in the window)
  slips             of the cards missed at least once, the share where every failed try was a
                    typing slip: code that didn't parse or a wrong name (from the drills' log).
                    Since Dec 25, 2026 a typo is not a miss and doesn't count here; the line under
                    the table says how many cards had one.
                    This column only says which kind of miss is behind the number.
  wip               unsettled cards (shown, not suspended, interval under SETTLED_DAYS) of the
                    kind's work-in-progress limit (tools/wip.py, his call, Dec 18, 2026): a kind
                    at its limit gets no new cards, and the suggestion respects that

Then a verdict and a suggested number of new cards for today, from three signals:
overdue cards, the settled rate, and the minutes against a budget once BUDGET_MIN is set.
While more cards wait from finished notebooks than schedule.WAITING_LIMIT (the shared limit, his call,
Dec 21, 2026), the suggestion is raised to schedule.NEW_PER_DAY_TARGET a day, shared by what each kind has
waiting and capped by each kind's room under its WIP limit; overdue cards, a settled rate under
CLEAN_SLOW and a budget that says hold all keep their own number.

Run: python3 tools/card_load.py [--days 7] [--budget MINUTES]
"""

from __future__ import annotations

import argparse
import functools
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median

import anki_connect
import wip
import card_times

DECK = "Boot Camp"
KINDS = [  # (label, note type, how to drill)
    ("Tensors", "exec-python-v1", 'the "tensors" number in start(new={...}) in tools/drill.ipynb'),
    ("DSA", "exec-cell-v1", 'the "dsa" number in start(new={...}) in tools/drill.ipynb'),
    ("ML", "exec-cell-v1", 'the "ml" number in start(new={...}) in tools/drill.ipynb'),
    ("Lean", "exec-lean-v1", 'the "lean" number in start(new={...}) in tools/drill.ipynb'),
    ("Shaders", "exec-cell-v1", 'the "shader" number in start(new={...}) in tools/drill.ipynb'),
    ("Rust", "exec-cell-v1", 'the "rust" number in start(new={...}) in tools/drill.ipynb'),
    ("Math", "exec-cell-v1", 'the "math" number in start(new={...}) in tools/drill.ipynb'),
]
# Kinds that share a note type are told apart by deck; the rest cover all of DECK.
KIND_DECK = {"DSA": "Boot Camp::Interview::Coding", "ML": "Boot Camp::ML", "Lean": "Boot Camp::Formal",
             "Shaders": "Boot Camp::Graphics", "Rust": "Boot Camp::Rust", "Math": "Boot Camp::Math"}
BUDGET_MIN = 120       # minutes a day for cards, all kinds together (his call, Dec 21; drill time includes multitasking)
ROLLOVER_H = 4         # Anki's day starts at 4am
AWAY_S = 300           # longer than this on one card means he was doing something else (his rule, Nov 18)
LOG_KIND = {"code": "Tensors", "cell": "DSA", "ml-cell": "ML", "lean": "Lean", "shader": "Shaders", "rust": "Rust", "math": "Math"}
CLEAN_ADD = 0.85       # settled rate at or above this: room to add
CLEAN_SLOW = 0.70      # below this: settled cards are slipping
SETTLED_DAYS = wip.SETTLED_DAYS   # a review counts as settled when the card's interval before it was this long (defined in wip.py)
MIN_SETTLED = 20       # fewer settled reviews than this in the window: no verdict from the rate
LEARN, REVIEW, RELEARN = 0, 1, 2
AGAIN, HARD, GOOD = 1, 2, 3


@dataclass
class Review:
    at: datetime
    card: int
    ease: int
    kind_of_review: int   # LEARN, REVIEW or RELEARN
    kind: str             # "Tensors", "DSA", ...
    last_ivl: int = 0     # the card's interval before this answer, in days (negative: seconds, still in learning)

    @property
    def day(self):
        return (self.at - timedelta(hours=ROLLOVER_H)).date()


@dataclass
class Counts:
    total: int = 0
    new: int = 0
    due: int = 0
    overdue: int = 0
    next7: list[int] = field(default_factory=lambda: [0] * 7)
    unsettled: int | None = None   # shown, not suspended, interval under SETTLED_DAYS (the WIP limit, tools/wip.py)

    def __add__(self, other):
        u = None if self.unsettled is None and other.unsettled is None else (self.unsettled or 0) + (other.unsettled or 0)
        return Counts(self.total + other.total, self.new + other.new, self.due + other.due,
                      self.overdue + other.overdue, [a + b for a, b in zip(self.next7, other.next7)], u)


@dataclass
class Activity:
    drill_days: int = 0
    new_per_day: float = 0.0
    answers_per_day: float = 0.0
    min_per_day: float = 0.0
    sec_per_answer: float = 0.0
    reviews: int = 0          # answers to cards seen before, in the window
    learning_share: float = 0.0  # share of answers that were learning or relearning steps
    typos: int = 0            # logged reviews with at least one typo, which is not a miss (since Dec 25)
    slip_share: float | None = None   # of logged cards missed at least once, the share that were only typing slips
    missed_logged: int = 0    # logged cards missed at least once
    timed_days: int = 0       # drill days whose minutes come from the drills' own log
    away: int = 0             # cards open longer than AWAY_S
    clean: float | None = None           # all reviews of cards seen before
    settled: int = 0                     # of those, reviews of settled cards
    clean_settled: float | None = None   # recall: the rate the verdict uses
    clean_young: float | None = None     # learning curve: reported, not judged


def seconds_spent(reviews: list[Review]) -> dict[int, float]:
    """Seconds attributed to each review (by position), from the gap since the answer before it.

    The first answer of a sitting (a gap over AWAY_S, or nothing before it) has no usable
    gap, so it gets the median of its kind's measured gaps.
    """
    out: dict[int, float] = {}
    measured: dict[str, list[float]] = defaultdict(list)
    unknown = []
    prev = None
    for i, r in enumerate(reviews):
        gap = (r.at - prev).total_seconds() if prev else None
        prev = r.at
        if gap is None or gap > AWAY_S:
            unknown.append(i)
        else:
            out[i] = gap
            measured[r.kind].append(gap)
    everything = [g for gs in measured.values() for g in gs]
    for i in unknown:
        gs = measured.get(reviews[i].kind) or everything
        out[i] = median(gs) if gs else 0.0
    return out


def relabel(times: list[dict], ml_cards: set) -> list[dict]:
    """Both cell drills log kind "cell"; rows for cards in the ML deck become "ml-cell"."""
    return [dict(t, kind="ml-cell") if t.get("kind") == "cell" and t.get("card") in ml_cards else t for t in times]


def logged_seconds(times: list[dict]) -> tuple[dict, dict]:
    """From the drills' log: seconds per (day, kind), and cards left open over AWAY_S per (day, kind).

    A card open longer than AWAY_S, or with no time, gets the median of its kind's usable times.
    """
    usable: dict[str, list[float]] = defaultdict(list)
    rows = []
    for t in times:
        kind = LOG_KIND.get(t.get("kind"))
        try:
            at = datetime.fromisoformat(t["at"])
        except (KeyError, TypeError, ValueError):
            continue
        if kind is None:
            continue
        secs = t.get("seconds")
        if isinstance(secs, (int, float)) and secs <= AWAY_S:
            usable[kind].append(secs)
        rows.append(((at - timedelta(hours=ROLLOVER_H)).date(), kind, secs))
    total: dict = defaultdict(float)
    away: dict = defaultdict(int)
    for day, kind, secs in rows:
        fill = median(usable[kind]) if usable[kind] else 0.0
        if not isinstance(secs, (int, float)):
            secs = fill
        elif secs > AWAY_S:
            away[(day, kind)] += 1
            secs = fill
        total[(day, kind)] += secs
    return dict(total), dict(away)


def activity(reviews: list[Review], today, days: int, kind: str | None = None, times: list[dict] = ()) -> Activity:
    """What the last `days` days (not counting today) looked like, for one kind or all."""
    reviews = sorted(reviews, key=lambda r: r.at)
    spent = seconds_spent(reviews)
    first_seen: dict[int, object] = {}
    for r in reviews:
        first_seen.setdefault(r.card, r.day)
    start = today - timedelta(days=days)
    rows = [(i, r) for i, r in enumerate(reviews)
            if start <= r.day < today and (kind is None or r.kind == kind)]
    if not rows:
        return Activity()
    drill_days = len({r.day for _, r in rows})
    introduced = {r.card for _, r in rows if first_seen[r.card] == r.day}
    # Minutes: the drills' own times for a (day, kind) that has them, else the gaps between answers.
    logged, away_by = logged_seconds(list(times))
    gap_secs: dict = defaultdict(float)
    for i, r in rows:
        gap_secs[(r.day, r.kind)] += spent[i]
    secs = sum(logged.get(key, g) for key, g in gap_secs.items())
    timed_days = len({day for (day, k) in gap_secs if (day, k) in logged})
    away = sum(n for key, n in away_by.items() if key in gap_secs)
    # A review of a card seen before. The first-ever sitting of a card is learning it, not recalling it.
    old = [r for _, r in rows if r.kind_of_review == REVIEW]
    def rate(rs):
        return sum(r.ease >= GOOD for r in rs) / len(rs) if rs else None
    clean = rate(old)
    settled = [r for r in old if r.last_ivl >= SETTLED_DAYS]
    young = [r for r in old if r.last_ivl < SETTLED_DAYS]
    # What kind of miss: of the logged cards missed at least once, how many were typing slips only.
    missed = slipped = typos = 0
    for t in times:
        try:
            day = (datetime.fromisoformat(t["at"]) - timedelta(hours=ROLLOVER_H)).date()
        except (KeyError, TypeError, ValueError):
            continue
        if start <= day < today and (kind is None or LOG_KIND.get(t.get("kind")) == kind):
            typos += bool(t.get("typos"))
            if t.get("misses"):
                missed += 1
                slipped += card_times.only_slips(t)
    return Activity(drill_days=drill_days, new_per_day=len(introduced) / drill_days,
                    answers_per_day=len(rows) / drill_days, min_per_day=secs / 60 / drill_days,
                    sec_per_answer=secs / len(rows), reviews=len(old), learning_share=1 - len(old) / len(rows),
                    clean=clean, slip_share=slipped / missed if missed else None, missed_logged=missed,
                    typos=typos, timed_days=timed_days, away=away, settled=len(settled),
                    clean_settled=rate(settled), clean_young=rate(young))


def suggest(counts: Counts, act: Activity, budget: float | None) -> tuple[str, int, str]:
    """(verdict, suggested new cards today, why) for all kinds together. No budget: time isn't judged."""
    forecast_min = (sum(counts.next7) / 7) * act.sec_per_answer / 60
    today_min = counts.due * act.sec_per_answer / 60
    pace = round(act.new_per_day)
    clean = act.clean_settled
    said = f"{clean:.0%} of settled cards right first try" if clean is not None else ""
    if act.slip_share is None:
        kind_of_miss = "settled cards are slipping, or you're rushing"
    elif act.slip_share >= 0.5:
        kind_of_miss = f"{act.slip_share:.0%} of the misses were typing slips, so it's care more than recall"
    else:
        kind_of_miss = f"only {act.slip_share:.0%} of the misses were typing slips, so settled cards are slipping"
    used = f"about {act.min_per_day:.0f} of {budget:.0f} minutes used" if budget else f"about {act.min_per_day:.0f} minutes a day (no budget set)"
    if counts.overdue:
        return ("Catch up", 0, f"{counts.overdue} cards are overdue. Clear them before adding any.")
    if clean is None or act.settled < MIN_SETTLED:
        young = f" The {act.clean_young:.0%} on young cards is a learning curve, not a verdict." if act.clean_young is not None else ""
        return ("Too early to say", pace,
                f"Fewer than {MIN_SETTLED} reviews of settled cards (last interval {SETTLED_DAYS} days or more) in the window.{young} Keep your current pace.")
    if clean < CLEAN_SLOW:
        return ("Slow down", pace // 2,
                f"Only {said} (under {CLEAN_SLOW:.0%}); {kind_of_miss}. Halve the intake.")
    if budget and today_min > budget:
        return ("Slow down", 0, f"Today's reviews alone are about {today_min:.0f} min, over the {budget:.0f}-minute budget.")
    if budget and (act.min_per_day > budget or forecast_min > budget * 0.8):
        return ("Hold", max(pace - max(pace // 4, 1), 0),
                f"About {act.min_per_day:.0f} min a day lately and {forecast_min:.0f} min a day of reviews already scheduled, against a {budget:.0f}-minute budget. Ease off by a quarter.")
    if clean >= CLEAN_ADD:
        return ("Room to add", pace + max(pace // 4, 2), f"{said} and {used}. Add a quarter more.")
    return ("Steady", pace, f"{said} (between {CLEAN_SLOW:.0%} and {CLEAN_ADD:.0%}) and {used}. Keep this pace.")


def split(n: int, weights: dict[str, float], caps: dict[str, int]) -> dict[str, int]:
    """Share n new cards between kinds in proportion to weights, never more than a kind's cap (its new cards left)."""
    live = {k: w for k, w in weights.items() if w > 0 and caps.get(k, 0) > 0}
    out = {k: 0 for k in weights}
    if not live or n <= 0:
        return out
    total = sum(live.values())
    for k, w in live.items():
        out[k] = min(int(n * w / total), caps[k])
    for k in sorted(live, key=live.get, reverse=True) * n:   # top up what rounding and caps left over
        if sum(out.values()) >= n:
            break
        if out[k] < caps[k]:
            out[k] += 1
    return out


RAISE = ("Steady", "Room to add", "Too early to say")   # verdicts the backlog may raise to NEW_PER_DAY_TARGET


def backlog_shares(verdict: str, n: int, left: dict[str, int], room: dict[str, int | None]) -> dict[str, int] | None:
    """New cards per kind while the backlog is over the shared limit: at least NEW_PER_DAY_TARGET in all,
    shared by what each kind has waiting, never past a kind's room under its WIP limit (a kind with no
    WIP count is capped by what it has waiting). None when the verdict is a brake (overdue, slipping,
    over budget): then the usual suggestion stands."""
    import schedule
    if verdict not in RAISE:
        return None
    caps = {k: left[k] if room.get(k) is None else min(left[k], room[k]) for k in left}
    return split(max(n, schedule.NEW_PER_DAY_TARGET), left, caps)


def waiting_line(waiting: int) -> str:
    """The shared limit's count (tools/schedule.py, rule 6), the number standup and the unlock view use."""
    import schedule
    limit = schedule.WAITING_LIMIT
    if waiting > limit:
        return (f"Waiting from finished notebooks: {waiting} cards, over the limit of {limit}: no new notebook opens, "
                f"and new cards aim for {schedule.NEW_PER_DAY_TARGET} a day where a kind has room.")
    return f"Waiting from finished notebooks: {waiting} cards, within the limit of {limit}."


def render(counts: dict[str, Counts], acts: dict[str, Activity], total_act: Activity, budget: float | None,
           waiting: int | None = None) -> str:
    """The report. `waiting` is schedule.waiting (cards not yet shown from finished notebooks), or None
    when it couldn't be read."""
    import schedule
    total = Counts()
    for c in counts.values():
        total = total + c
    head = f"{'':10} {'seen/total':>10} {'new left':>8} {'due':>9} {'next 7d':>8} {'new/day':>8} {'answers':>8} {'min/day':>8} {'young':>6} {'settled':>8} {'slips':>6} {'wip':>7}"
    lines = [head]

    def row(label, c, a):
        due = f"{c.due}" + (f" ({c.overdue}!)" if c.overdue else "")
        young = f"{a.clean_young:.0%}" if a.clean_young is not None else "-"
        # Too few settled reviews to mean anything: show the count, not a rate.
        settled = "-" if a.clean_settled is None else f"{a.clean_settled:.0%}" if a.settled >= MIN_SETTLED else f"n={a.settled}"
        fair = f"{a.slip_share:.0%}" if a.slip_share is not None else "-"
        # Unsettled cards against the kind's work-in-progress limit (tools/wip.py).
        wip_ = "-" if c.unsettled is None else f"{c.unsettled}/{wip.limit(label)}" if label != "All" else f"{c.unsettled}"
        return (f"{label:10} {f'{c.total - c.new}/{c.total}':>10} {c.new:>8} {due:>9} {sum(c.next7) / 7:>8.0f} "
                f"{a.new_per_day:>8.1f} {a.answers_per_day:>8.0f} {a.min_per_day:>8.0f} {young:>6} {settled:>8} {fair:>6} {wip_:>7}")

    for label, _, _ in KINDS:
        if counts[label].total:
            lines.append(row(label, counts[label], acts[label]))
    lines.append(row("All", total, total_act))
    verdict, n, why = suggest(total, total_act, budget)
    lines += ["", f"{verdict}: {why}"]
    if waiting is not None:
        lines.append(waiting_line(waiting))
    if total.new == 0:
        lines.append("No new cards are waiting.")
    else:
        n = min(n, total.new)
        left = {label: counts[label].new for label, _, _ in KINDS}
        pace = {label: acts[label].new_per_day for label, _, _ in KINDS}
        room = {k: None if counts[k].unsettled is None else wip.room(k, counts[k].unsettled) for k in left}
        shares = (backlog_shares(verdict, n, left, room)
                  if waiting is not None and waiting > schedule.WAITING_LIMIT else None)
        if shares is None:
            # In the proportions you have been adding them; by what is waiting if there is no history yet.
            shares = split(n, pace if any(pace[k] and left[k] for k in pace) else left, left)
            # Then each kind is cut to its room under the WIP limit (tools/wip.py). What a full kind
            # can't take is not handed to another: a kind's number never passes its own share.
            shares = {k: v if room[k] is None else min(v, room[k]) for k, v in shares.items()}
        n = sum(shares.values())
        parts = ", ".join(f"{k} {v}" for k, v in shares.items() if v)
        lines.append(f"Suggested new today: {n}" + (f" ({parts})" if parts else ""))
        full = [f"{label} ({counts[label].unsettled} unsettled of {wip.limit(label)})" for label, _, _ in KINDS
                if counts[label].new and counts[label].unsettled is not None and not wip.room(label, counts[label].unsettled)]
        if full:
            lines.append("No new cards while at the WIP limit: " + ", ".join(full) + ".")
    rooms = [f"{label} {wip.room(label, counts[label].unsettled)}" for label, _, _ in KINDS
             if counts[label].total and counts[label].unsettled is not None]
    if rooms:   # standup_prep caps each kind's new number with this line
        lines.append("Room under the WIP limit: " + " · ".join(rooms))
        if n:
            lines.append(f"At {n} a day the {total.new} new cards in Anki (held ones too) last about {total.new / n:.0f} days.")
    if total_act.answers_per_day:
        lines.append(f"Of about {total_act.answers_per_day:.0f} answers a day, {total_act.learning_share:.0%} were learning steps "
                     f"(new cards and misses repeated the same day) and {1 - total_act.learning_share:.0%} were reviews.")
    if total_act.missed_logged:
        lines.append(f"Of {total_act.missed_logged} cards missed at least once (logged), {total_act.slip_share:.0%} were typing slips only.")
    if total_act.typos:
        lines.append(f"{total_act.typos} reviews had a typo fixed on the way (not counted as misses).")
    if total_act.drill_days:
        how = (f"measured by the drills on {total_act.timed_days} of {total_act.drill_days} drill days" if total_act.timed_days
               else "estimated from the gaps between answers; the drills log real times from now on")
        lines.append(f"Minutes are {how}." + (f" {total_act.away} cards sat open over {AWAY_S // 60} minutes and were counted at the median." if total_act.away else ""))
    lines.append(f"Next 7 days of scheduled reviews: {' '.join(str(x) for x in total.next7)}")
    return "\n".join(lines)


# --- Cards not yet seen: in and out ---

def first_seen(reviews: list[Review]) -> dict[str, dict[int, object]]:
    """For each kind, the day each card was first answered."""
    out: dict[str, dict] = {}
    for r in reviews:
        days = out.setdefault(r.kind, {})
        if r.card not in days or r.day < days[r.card]:
            days[r.card] = r.day
    return out


def flow(made: dict[str, dict], first: dict[str, dict], today, weeks: int = 4, new_now=None) -> dict[str, tuple[list, int]]:
    """For each kind: (cards added, cards first shown) for each of the last `weeks` weeks, Monday
    to Sunday with this week last, then how many are waiting now. `made` and `first` map a card
    to the day it was added and the day it was first answered. `new_now`, the cards Anki holds as
    new, decides what is waiting when given: a card reset to new (forgetCards) waits again."""
    monday = today - timedelta(days=today.weekday())
    starts = [monday - timedelta(weeks=w) for w in range(weeks - 1, -1, -1)]

    def per_week(days):
        return [sum(1 for d in days if s <= d < s + timedelta(days=7)) for s in starts]
    out = {}
    for kind, cards in made.items():
        seen = first.get(kind, {})
        waiting = len(cards) - len(seen) if new_now is None else len(set(cards) & new_now)
        out[kind] = (list(zip(per_week(cards.values()), per_week(seen.values()))), waiting)
    return out


def flow_lines(made: dict[str, dict], first: dict[str, dict], today, weeks: int = 4, new_now=None) -> list[str]:
    """The table of cards in and out by week, for kinds that have cards. A card comes in when it is
    added to Anki and goes out the first time it is answered."""
    rows = {k: v for k, v in flow(made, first, today, weeks, new_now).items() if made[k]}
    if not rows:
        return []
    monday = today - timedelta(days=today.weekday())
    heads = [f"{(monday - timedelta(weeks=w)):%b} {(monday - timedelta(weeks=w)).day}" for w in range(weeks - 1, -1, -1)]
    lines = ["Cards not yet seen: added (+) and first shown (−), by week starting",
             f"{'':10} " + " ".join(f"{h:>10}" for h in heads) + f" {'waiting':>9}"]
    for kind, (per, waiting) in rows.items():
        cells = " ".join(f"{f'+{a} −{s}':>10}" for a, s in per)
        lines.append(f"{kind:10} {cells} {waiting:>9}")
    return lines


def waiting_by_notebook(source: dict[int, str], seen, held=lambda nn: False) -> str:
    """One line: for each DSA notebook with cards not yet seen, how many of its cards are waiting.
    `source` maps a card to its Source field (dsa/arrays/09-rotate); `seen` holds the cards answered;
    `held(nn)` says the drill holds that notebook's new cards until it is finished (tools/card_hold.py)."""
    total: dict[str, int] = {}
    waiting: dict[str, int] = {}
    for card, src in source.items():
        m = re.search(r"/(\d\d)-[^/]*$", src or "")
        nb = m.group(1) if m else "other"
        total[nb] = total.get(nb, 0) + 1
        if card not in seen:
            waiting[nb] = waiting.get(nb, 0) + 1
    if not waiting:
        return ""
    order = sorted(waiting, key=lambda nb: (nb == "other", nb))
    free = [nb for nb in order if nb == "other" or not held(nb)]
    wait = [nb for nb in order if nb not in free]
    line = "DSA cards not yet seen, by notebook: " + " · ".join(f"{nb} {waiting[nb]} of {total[nb]}" for nb in free)
    if wait:
        line = (line + " · " if free else line) + "held until the notebook is finished: " + \
            " · ".join(f"{nb} {waiting[nb]} of {total[nb]}" for nb in wait)
    return line


def unlock_view(root, today, anki_=None, found=None) -> list[str]:
    """What unlocks the next notebook in each series (tools/schedule.py, rule 5; it replaced the LATE
    alarm on Dec 18, 2026), opening with the shared limit's line when it applies (rule 6)."""
    import schedule
    if found is None:
        found = schedule.plan(Path(root), today, schedule.read_counts(anki_ or anki))
    return ["Notebooks, by series (the next one unlocks when the ones before it settle):"] + [f"  {line}" for line in schedule.view(found)]


# --- AnkiConnect ---

def anki(action: str, **params):
    reply = anki_connect.request(action, params, timeout=10)
    if reply["error"]:
        raise RuntimeError(f"{action}: {reply['error']}")
    return reply["result"]


def fetch_counts(note_type: str, deck: str = DECK) -> Counts:
    def n(extra):
        return len(anki("findCards", query=f'deck:"{deck}" note:{note_type} -is:suspended {extra}'))
    return Counts(n(""), n("is:new"), n("is:due"), n("prop:due<0 -is:learn"), [n(f"prop:due={d}") for d in range(1, 8)],
                  n(f"-is:new prop:ivl<{SETTLED_DAYS}"))


def fetch_reviews() -> list[Review]:
    kind_of = {}
    for label, note_type, _ in KINDS:
        for card in anki("findCards", query=f'deck:"{KIND_DECK.get(label, DECK)}" note:{note_type}'):
            kind_of[card] = label
    out = []
    for deck in anki("deckNames"):
        if deck == DECK or deck.startswith(DECK + "::"):
            for at, card, _usn, ease, _ivl, last_ivl, _factor, _dur, kind_of_review in anki("cardReviews", deck=deck, startID=0):
                if card in kind_of:
                    out.append(Review(datetime.fromtimestamp(at / 1000), card, ease, kind_of_review, kind_of[card], last_ivl))
    return out


def fetch_made() -> dict[str, dict]:
    """For each kind, the day each of its cards was added (a card's id is the time it was made).
    Suspended cards are left out: the drill never shows them, so they aren't waiting."""
    out = {}
    for label, note_type, _ in KINDS:
        ids = anki("findCards", query=f'deck:"{KIND_DECK.get(label, DECK)}" note:{note_type} -is:suspended')   # never shown: not waiting
        out[label] = {c: (datetime.fromtimestamp(c / 1000) - timedelta(hours=ROLLOVER_H)).date() for c in ids}
    return out


def fetch_sources(cards: list) -> dict[int, str]:
    return {c["cardId"]: re.sub(r"<[^>]+>", "", c["fields"].get("Source", {}).get("value", ""))
            for c in (anki("cardsInfo", cards=cards) if cards else [])}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--days", type=int, default=7, help="days of history to average over (default 7)")
    p.add_argument("--budget", type=float, default=BUDGET_MIN, help="minutes a day for cards (default: BUDGET_MIN, unset)")
    args = p.parse_args(argv)
    try:
        counts = {label: fetch_counts(note_type, KIND_DECK.get(label, DECK)) for label, note_type, _ in KINDS}
        reviews = fetch_reviews()
        ml_cards = set(anki("findCards", query=f'deck:"{KIND_DECK["ML"]}" note:exec-cell-v1'))
    except (OSError, RuntimeError) as e:
        print(f"Card load: Anki isn't reachable ({e}). Open Anki and run again.")
        return 0
    today = (datetime.now() - timedelta(hours=ROLLOVER_H)).date()
    times = relabel(card_times.read(), ml_cards)
    acts = {label: activity(reviews, today, args.days, label, times) for label, _, _ in KINDS}
    budget = f"budget {args.budget:.0f} min a day" if args.budget else "no budget set"
    print(f"Card load, last {args.days} days before today ({budget})")
    import schedule
    try:   # the shared limit (tools/schedule.py, rule 6) needs the notebooks' card counts
        found = schedule.plan(Path(__file__).resolve().parent.parent, today, schedule.read_counts(anki))
    except (OSError, RuntimeError, KeyError):
        found = None
    print(render(counts, acts, activity(reviews, today, args.days, None, times), args.budget,
                 schedule.waiting(found) if found is not None else None))
    try:
        made, first = fetch_made(), first_seen(reviews)
        # Waiting goes by the card's state in Anki, not its history: a card reset to new waits again.
        new_now = set(anki("findCards", query=f'deck:"{DECK}" is:new -is:suspended'))
        extra = flow_lines(made, first, today, new_now=new_now)
        dsa_ids = set(made.get("DSA", {}))
        sources = fetch_sources(sorted({c for cards in made.values() for c in cards}))
        shown = set(sources) - new_now
        import card_hold
        import cell_cards
        done = functools.cache(card_hold.released)
        by_nb = waiting_by_notebook({c: s for c, s in sources.items() if c in dsa_ids}, shown,
                                    held=lambda nn: not done(f"arrays/{nn}"))
        unlock = unlock_view(Path(__file__).resolve().parent.parent, today, found=found)
        groups, _ = cell_cards.released_by_notebook()
        released = f"DSA new cards the drill can show now: {sum(len(cs) for _, cs in groups)}"
    except (OSError, RuntimeError, KeyError):      # the report above stands without this part
        return 0
    if extra:
        print("\n" + "\n".join(extra + ([by_nb] if by_nb else []) + [released]))
    print("\n" + "\n".join(unlock))
    return 0


if __name__ == "__main__":
    sys.exit(main())
