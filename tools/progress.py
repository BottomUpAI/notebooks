"""The progress section of the today page: a few charts under the lists, built from the logs.

tools/today.py calls `section(...)` and puts what it returns at the bottom of today.ipynb,
below the to-do lists, so the lists stay short and at the top.

    Cards answered     the drill's own log, per day and per kind, with the minutes
    Cards shown        Anki's count of each kind's cards, shown and waiting, and the day the
                       waiting ones run out at today's `start(new=...)` numbers
    Notebooks          exercises done in each family (tools/tracker.py)
    MathAcademy        XP per day from the day files, and where the courses after this one
                       would end at the measured pace

Everything read here is private (tools/paths.py) and so is the page it lands on.

MathAcademy's site gives each course's topics and no XP totals, so a course is measured in
topics. The pace comes from two readings of the course's percent in the day files, written as
an indented line under the MathAcademy given:

      - Course: Mathematical Foundations III, 61%
      - Course: Mathematical Foundations III, 61%, 11.1 topics a week (156 lessons, Sep 1 to Dec 7), MathAcademy's estimate: April 2027

The pace is taken from two readings a week apart when there are two; before that, from the
pace the line states (lessons counted in MathAcademy's activity log); failing both, from the
one MathAcademy's own estimate implies. That estimate also gives a slower lane when it is
slower. Several orders of courses are drawn (PATHS). Topics already known from an earlier
course are not credited, so the dates run late rather than early.
"""

from __future__ import annotations

import io
import json
import math
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import paths

# One color per kind of card, in a fixed order (a kind keeps its color wherever it appears).
KINDS = ("Tensors", "DSA", "Lean", "ML", "Shaders", "Rust", "Math")
COLOR = {"Tensors": "#257de0", "DSA": "#f47230", "Lean": "#00b894", "ML": "#f2a600", "Shaders": "#ee7fac", "Rust": "#8e6bd8", "Math": "#d6453d"}
LOG_KIND = {"code": "Tensors", "cell": "DSA", "ml-cell": "ML", "lean": "Lean", "shader": "Shaders", "rust": "Rust", "math": "Math"}
START_KEY = {"Tensors": "tensors", "DSA": "dsa", "Lean": "lean", "ML": "ml", "Shaders": "shader", "Rust": "rust", "Math": "math"}
INK, QUIET, GRID, TRACK = "#191919", "#666666", "#e6e6e6", "#e3e3e3"
ROLLOVER_H = 4      # Anki's day starts at 4am
AWAY_S = 300        # longer than this on one card means he was elsewhere; counted at the median

# Topics in each course, summed from the sections on mathacademy.com/courses/<course> (Dec 2026).
TOPICS = {
    "Mathematical Foundations III": 323,
    "Linear Algebra": 181,
    "Multivariable Calculus": 187,
    "Probability & Statistics": 181,
    "Mathematics for Machine Learning": 301,
    "Methods of Proof": 135,
    "Discrete Mathematics": 143,
    "Differential Equations": 159,
}
# Orders of courses after the current one. In each, a course comes after its prerequisites
# (mathacademy.com/courses). The first is the one the slow and every-day lanes use.
PATHS = {
    "Full chain": ("Linear Algebra", "Multivariable Calculus", "Probability & Statistics", "Methods of Proof", "Discrete Mathematics"),
    "Proofs early": ("Linear Algebra", "Methods of Proof", "Multivariable Calculus", "Probability & Statistics", "Discrete Mathematics"),
    "ML course first": ("Mathematics for Machine Learning", "Methods of Proof", "Discrete Mathematics"),
}
PATH = PATHS["Full chain"]
# A course keeps its color in every lane. The current course takes the first.
COURSE_COLOR = {"Linear Algebra": "#f47230", "Multivariable Calculus": "#00b894", "Probability & Statistics": "#f2a600",
                "Methods of Proof": "#ee7fac", "Discrete Mathematics": "#008a17", "Mathematics for Machine Learning": "#6a4ce2",
                "Differential Equations": "#ec4647"}
NOW_COLOR = "#257de0"
XP_LINE = re.compile(r"^- \[[xX]\] MathAcademy:.*?(\d+) XP", re.M)
DONE_LINE = re.compile(r"^- \[[xX]\] MathAcademy:", re.M)
COURSE_LINE = re.compile(r"^\s+- Course: (.+?), (\d+(?:\.\d+)?)%(?:, (\d+(?:\.\d+)?) topics a week(?: \(([^)]*)\))?)?"
                         r"(?:, MathAcademy's estimate: (\w+) (\d{4}))?\s*$", re.M)
MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"), 1)}
MARKS = ((date(2028, 6, 21), "summer 2028"), (date(2028, 9, 22), "fall 2028"))


# --- the drill's log ---

def answers(rows: list[dict], today: date, days: int = 14) -> tuple[list[date], dict[str, list[int]], list[float]]:
    """(the days, cards answered on each by kind, minutes on each) for the `days` up to today."""
    span = [today - timedelta(days=days - 1 - i) for i in range(days)]
    count = {k: [0] * days for k in KINDS}
    seconds = [[] for _ in span]
    for row in rows:
        try:
            day = (datetime.fromisoformat(row["at"]) - timedelta(hours=ROLLOVER_H)).date()
            kind = LOG_KIND[row["kind"]]
        except (KeyError, ValueError, TypeError):
            continue
        if span[0] <= day <= today:
            i = (day - span[0]).days
            count[kind][i] += 1
            seconds[i].append(float(row.get("seconds") or 0))
    minutes = []
    for day_seconds in seconds:
        short = sorted(s for s in day_seconds if s <= AWAY_S)
        typical = short[len(short) // 2] if short else 0
        minutes.append(sum(s if s <= AWAY_S else typical for s in day_seconds) / 60)
    return span, count, minutes


def new_today(start: str) -> dict[str, int]:
    """The `new=` numbers in the day file's start(...) call, by kind."""
    found = re.search(r"new=(\{[^}]*\})", start or "")
    try:
        numbers = json.loads(found.group(1)) if found else {}
    except ValueError:
        numbers = {}
    if "code" in numbers:      # the older name for the one-line cards
        numbers.setdefault("tensors", numbers["code"])
    return {kind: int(numbers.get(key, 0) or 0) for kind, key in START_KEY.items()}


def runs_out(waiting: int, a_day: int, today: date) -> date | None:
    """The day the waiting cards have all been shown at `a_day` new ones a day."""
    if waiting <= 0 or a_day <= 0:
        return None
    return today + timedelta(days=math.ceil(waiting / a_day) - 1)


# --- Anki's counts, kept so the page can be rebuilt with Anki closed ---

def counts_file() -> Path:
    return paths.PRIVATE / "drill" / "card-counts.json"


def card_counts(today: date, fetch=None) -> tuple[dict[str, tuple[int, int]], date | None]:
    """({kind: (shown, total)}, the day they were read). From Anki when it is open, else the last ones kept."""
    file = counts_file()
    try:
        counts = (fetch or _fetch)()
        if file.parent.exists():
            file.write_text(json.dumps({"on": today.isoformat(), "counts": counts}) + "\n")
        return {k: tuple(v) for k, v in counts.items()}, today
    except (OSError, RuntimeError, ValueError):
        pass
    try:
        kept = json.loads(file.read_text())
        return {k: tuple(v) for k, v in kept["counts"].items()}, date.fromisoformat(kept["on"])
    except (OSError, ValueError, KeyError, TypeError):
        return {}, None


def _fetch() -> dict[str, list[int]]:
    import card_load

    out = {}
    for name, note_type, _ in card_load.KINDS:
        deck = card_load.KIND_DECK.get(name, card_load.DECK)
        query = f'deck:"{deck}" note:{note_type} -is:suspended'
        total = len(card_load.anki("findCards", query=query))
        new = len(card_load.anki("findCards", query=query + " is:new"))
        out[name] = [total - new, total]
    return out


# --- the day files ---

def day_files(root: Path, today: date) -> list[tuple[date, str]]:
    out = []
    for path in sorted(root.glob("20[0-9][0-9]/[01][0-9]/[0-3][0-9].md")):
        try:
            day = date(int(path.parts[-3]), int(path.parts[-2]), int(path.stem))
        except ValueError:
            continue
        if day <= today:
            out.append((day, path.read_text()))
    return out


def xp_by_day(files: list[tuple[date, str]], today: date, days: int = 28) -> tuple[list[date], list[int], int]:
    """(the days, XP logged on each, how many of them have MathAcademy ticked)."""
    span = [today - timedelta(days=days - 1 - i) for i in range(days)]
    by_day = dict(files)
    xp, done = [], 0
    for day in span:
        text = by_day.get(day, "")
        found = XP_LINE.search(text)
        xp.append(int(found.group(1)) if found else 0)
        done += bool(DONE_LINE.search(text))
    return span, xp, done


def readings(files: list[tuple[date, str]]) -> list[tuple]:
    """Every `Course:` line: (day, course, percent, MathAcademy's own estimate if the line gives one,
    (topics a week, where that was counted) if the line states a pace)."""
    out = []
    for day, text in files:
        for course, percent, weekly, counted, month, year in COURSE_LINE.findall(text):
            estimate = date(int(year), MONTHS[month], 15) if month in MONTHS else None
            out.append((day, course, float(percent), estimate, (float(weekly), counted) if weekly else None))
    return out


def estimate_pace(seen: list[tuple]) -> tuple[float, date] | None:
    """(topics a day, the date) that MathAcademy's own estimate for the current course implies."""
    if not seen:
        return None
    day, course, percent = seen[-1][:3]
    estimate = next((r[3] for r in reversed(seen) if r[1] == course and r[3]), None)
    if not estimate or estimate <= day or course not in TOPICS:
        return None
    return (100 - percent) / 100 * TOPICS[course] / (estimate - day).days, estimate


def pace(seen: list[tuple]) -> tuple[str, float, float, str] | None:
    """(course, percent now, topics a day, where the pace came from), from the latest readings."""
    if not seen:
        return None
    day, course, percent = seen[-1][:3]
    topics = TOPICS.get(course)
    if not topics:
        return None
    same = [r for r in seen if r[1] == course]
    first = next((r for r in same if (day - r[0]).days >= 7 and percent > r[2]), None)
    if first:
        rate = (percent - first[2]) / 100 * topics / (day - first[0]).days
        return course, percent, rate, f"your readings of {first[0]:%b} {first[0].day} and {day:%b} {day.day}"
    stated = next((r[4] for r in reversed(same) if len(r) > 4 and r[4]), None)
    if stated:
        return course, percent, stated[0] / 7, stated[1] or "the pace in the day file"
    implied = estimate_pace(seen)
    if implied:
        return course, percent, implied[0], f"MathAcademy's own estimate ({implied[1]:%B %Y})"
    return None


def timeline(course: str, percent: float, rate: float, today: date, path=PATH) -> list[tuple[str, date, date]]:
    """(course, starts, ends) for the rest of this course and each one after it, at `rate` topics a day."""
    out, at = [], today
    for name, left in [(course, (100 - percent) / 100 * TOPICS[course])] + [(c, TOPICS[c]) for c in path if c != course]:
        end = at + timedelta(days=math.ceil(left / rate))
        out.append((name, at, end))
        at = end
    return out


# --- the charts ---

def _figure(width: float, height: float, rows: int = 1, ratios=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "font.family": "sans-serif", "text.color": INK, "axes.labelcolor": QUIET,
                         "xtick.color": QUIET, "ytick.color": QUIET, "axes.edgecolor": GRID})
    fig, axes = plt.subplots(rows, 1, figsize=(width, height), gridspec_kw={"height_ratios": ratios} if ratios else None)
    for ax in ([axes] if rows == 1 else axes):
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
        ax.set_axisbelow(True)
    return fig, axes


def _png(fig) -> bytes:
    import matplotlib.pyplot as plt

    out = io.BytesIO()
    fig.savefig(out, format="png", dpi=160, facecolor="white", bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return out.getvalue()


def chart_answers(span, count, minutes) -> bytes:
    fig, (top, low) = _figure(8, 4.2, rows=2, ratios=(3, 1.3))
    xs = range(len(span))
    base = [0] * len(span)
    for kind in KINDS:
        if any(count[kind]):
            top.bar(xs, count[kind], bottom=base, width=0.62, color=COLOR[kind], label=kind, edgecolor="white", linewidth=1.2)
            base = [b + n for b, n in zip(base, count[kind])]
    for x, total in zip(xs, base):
        if total:
            top.text(x, total + max(base) * 0.02, str(total), ha="center", va="bottom", fontsize=8, color=INK)
    top.set_title("Cards answered each day, by kind", loc="left", fontsize=10, fontweight="bold")
    top.yaxis.grid(True, color=GRID, linewidth=0.8)
    top.set_xticks([])
    top.set_ylim(0, max(base + [1]) * 1.15)
    top.legend(frameon=False, ncols=len(KINDS), loc="upper left", bbox_to_anchor=(0, 1.0), fontsize=8, handlelength=1, columnspacing=1.2)
    low.bar(xs, minutes, width=0.62, color=QUIET)
    for x, m in zip(xs, minutes):
        if m >= 1:
            low.text(x, m + max(minutes) * 0.04, f"{m:.0f}", ha="center", va="bottom", fontsize=8, color=INK)
    low.set_title("Minutes on cards", loc="left", fontsize=9, color=QUIET)
    low.yaxis.grid(True, color=GRID, linewidth=0.8)
    low.set_ylim(0, max(minutes + [1]) * 1.3)
    low.set_xticks(list(xs))
    low.set_xticklabels([f"{d:%a}\n{d.day}" for d in span], fontsize=8)
    fig.subplots_adjust(hspace=0.35)
    return _png(fig)


def chart_cards(counts: dict, new: dict, today: date) -> bytes:
    kinds = [k for k in KINDS if counts.get(k, (0, 0))[1]]
    fig, ax = _figure(8, 0.5 + 0.46 * len(kinds))
    most = max(counts[k][1] for k in kinds)
    for y, kind in enumerate(kinds):
        shown, total = counts[kind]
        ax.barh(y, total, height=0.5, color=TRACK)
        ax.barh(y, shown, height=0.5, color=COLOR[kind])
        ax.text(total + most * 0.015, y, card_words(kind, shown, total, new.get(kind, 0), today), va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(len(kinds)))
    ax.set_yticklabels(kinds, fontsize=9, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, most * 1.75)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Cards shown so far (color) and still waiting (gray)", loc="left", fontsize=10, fontweight="bold")
    return _png(fig)


def card_words(kind: str, shown: int, total: int, a_day: int, today: date) -> str:
    waiting = total - shown
    if not waiting:
        return f"{shown} of {total}: all shown"
    end = runs_out(waiting, a_day, today)
    when = f"all shown by {end:%b} {end.day} at {a_day} a day" if end else "none new today"
    return f"{shown} of {total}, {waiting} waiting: {when}"


def families(rows) -> list[tuple[str, int, int, int, int]]:
    """(family, exercises done, exercises in all, notebooks finished, notebooks) from the tracker's rows."""
    by = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        if not r.total:
            continue
        f = by[r.family]
        f[0] += r.done or 0
        f[1] += r.total
        f[2] += (r.done or 0) >= r.total
        f[3] += 1
    return [(name, *v) for name, v in by.items()]


def chart_notebooks(fams) -> bytes:
    fig, ax = _figure(8, 0.5 + 0.46 * len(fams))
    most = max(f[2] for f in fams)
    for y, (name, done, total, finished, books) in enumerate(fams):
        ax.barh(y, total, height=0.5, color=TRACK)
        ax.barh(y, done, height=0.5, color=NOW_COLOR)
        ax.text(total + most * 0.015, y, f"{done} of {total} exercises, {finished} of {books} notebooks finished", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(len(fams)))
    ax.set_yticklabels([f[0] for f in fams], fontsize=9, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, most * 1.7)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Notebook exercises done (blue) of those built so far (gray)", loc="left", fontsize=10, fontweight="bold")
    return _png(fig)


def chart_xp(span, xp) -> bytes:
    fig, ax = _figure(8, 2.3)
    xs = range(len(span))
    ax.bar(xs, xp, width=0.62, color=NOW_COLOR)
    for x, n in zip(xs, xp):
        if n:
            ax.text(x, n + 1.5, str(n), ha="center", va="bottom", fontsize=7, color=INK)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_ylim(0, max(xp + [1]) * 1.2)
    ax.set_xticks([x for x in xs if span[x].weekday() == 0])
    ax.set_xticklabels([f"Mon {d:%b} {d.day}" for d in span if d.weekday() == 0], fontsize=8)
    ax.set_title("MathAcademy XP logged each day", loc="left", fontsize=10, fontweight="bold")
    return _png(fig)


def chart_timeline(lanes: list[tuple[str, list]], today: date) -> bytes:
    import matplotlib.dates as mdates

    fig, ax = _figure(8, 0.9 + 0.62 * len(lanes))
    now = lanes[0][1][0][0]
    drawn = set()
    last = max(max(end for _, _, end in spans) for _, spans in lanes)
    right = min(max(last, date(2028, 12, 31)), date(2030, 12, 31))
    for y, (_, spans) in enumerate(lanes):
        for i, (name, start, end) in enumerate(spans):
            if start >= right:
                continue
            a, b = mdates.date2num(start), mdates.date2num(min(end, right))
            ax.barh(y, b - a - 4, left=a + 2, height=0.5, color=NOW_COLOR if name == now else COURSE_COLOR.get(name, QUIET),
                    label=None if name in drawn else name)
            drawn.add(name)
            if end <= right and b - a > 0.085 * (mdates.date2num(right) - mdates.date2num(today)):   # room for the words
                ax.text(b - 6, y + 0.36, f"{end:%b} {end.year}", ha="right", va="top", fontsize=7, color=QUIET)
    for n, (day, words) in enumerate(MARKS):
        if today < day < right:      # the first label sits left of its line and the next right, so they never meet
            ax.axvline(mdates.date2num(day), color=INK, linewidth=0.8, linestyle=(0, (3, 3)))
            ax.text(mdates.date2num(day) + (10 if n % 2 else -10), -0.52, words, ha="left" if n % 2 else "right",
                    va="bottom", fontsize=8, color=INK)
    ax.set_yticks(range(len(lanes)))
    ax.set_yticklabels([name for name, _ in lanes], fontsize=9, color=INK)
    ax.set_ylim(len(lanes) - 0.35, -0.95)
    ax.set_xlim(mdates.date2num(today), mdates.date2num(right))
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_title("MathAcademy: when each course would end", loc="left", fontsize=10, fontweight="bold", pad=22)
    ax.legend(frameon=False, ncols=3, loc="upper left", bbox_to_anchor=(0, -0.55 / (0.3 + 0.62 * len(lanes))), fontsize=8, handlelength=1, columnspacing=1.2)
    return _png(fig)


# --- the section ---

def math_part(files, today: date) -> tuple[list[str], dict[str, bytes]]:
    span, xp, done = xp_by_day(files, today)
    if not any(xp) and not done:
        return [], {}
    logged = [n for n in xp if n]
    out = ["### MathAcademy", "", "![MathAcademy XP logged each day, last four weeks](attachment:xp.png)", "",
           f"Done on {done} of the last {len(span)} days"
           + (f", about {sum(logged) / len(logged):.0f} XP on a day with a number logged." if logged else "."), ""]
    images = {"xp.png": chart_xp(span, xp)}
    found = pace(readings(files))
    if not found:
        out += ["No end dates yet: they need the course and its percent in a day file, as "
                "`  - Course: Mathematical Foundations III, 61%` under the MathAcademy given.", ""]
        return out, images
    course, percent, rate, source = found
    lanes = lanes_for(course, percent, rate, today, estimate_pace(readings(files)), done / len(span))
    images["courses.png"] = chart_timeline(lanes, today)
    out += ["![When each MathAcademy course would end, for several orders of courses](attachment:courses.png)", "",
            "| Order and pace | Each course and the month it would end |", "|---|---|"]
    for name, spans in lanes:
        out.append(f"| {name} | " + " · ".join(f"{c} {end:%b} {end.year}" for c, _, end in spans) + " |")
    out += ["", f"The measured pace is {rate * 7:.1f} topics a week, from {source}. A course is counted in topics, and topics "
            "you already know from an earlier course are not credited, so these run late rather than early.", ""]
    return out, images


def lanes_for(course: str, percent: float, rate: float, today: date, implied=None, done_share: float = 0) -> list[tuple[str, list]]:
    """The lanes of the timeline: each order of courses at the measured pace, then the first order
    at the slower pace MathAcademy's estimate implies, and at the pace of doing it every day."""
    first = next(iter(PATHS))
    lanes = [(name, timeline(course, percent, rate, today, path)) for name, path in PATHS.items()]
    if implied and implied[0] < rate * 0.95:
        lanes.append((f"{first}, at MathAcademy's estimate", timeline(course, percent, implied[0], today)))
    if 0 < done_share < 1:
        lanes.append((f"{first}, done every day", timeline(course, percent, rate / done_share, today)))
    return lanes


def section(root: Path, today: date, start: str = "", rows=(), fetch=None) -> tuple[str, dict[str, bytes]]:
    """(Markdown, {attachment name: PNG}) for the bottom of the today page. Empty when there is nothing to show."""
    import card_times

    out, images = [], {}
    span, count, minutes = answers(card_times.read(paths.drill_log()), today)
    if any(any(v) for v in count.values()):
        images["answers.png"] = chart_answers(span, count, minutes)
        totals = [sum(count[k][i] for k in KINDS) for i in range(len(span))]
        active = [m for m, n in zip(minutes, totals) if n]      # a day with a drill, however short
        out += ["### Cards", "", "![Cards answered each day by kind, and minutes, last two weeks](attachment:answers.png)", "",
                f"{sum(sum(v) for v in count.values())} answers on {len(active)} of the last {len(span)} days, "
                f"about {sum(active) / len(active):.0f} minutes on a day with a drill.", ""]
    counts, read_on = card_counts(today, fetch)
    if any(total for _, total in counts.values()):
        new = new_today(start)
        images["cards.png"] = chart_cards(counts, new, today)
        out += ([] if out else ["### Cards", ""]) + ["![Cards shown and waiting, by kind](attachment:cards.png)", ""]
        if read_on and read_on != today:
            out += [f"Counts are from {read_on:%b} {read_on.day}, the last time Anki was open when this page was built.", ""]
    fams = families(rows)
    if fams:
        images["notebooks.png"] = chart_notebooks(fams)
        out += ["### Notebooks", "", "![Notebook exercises done, by family](attachment:notebooks.png)", ""]
    words, more = math_part(day_files(paths.day_file_root(), today), today)
    out += words
    images.update(more)
    return ("\n".join(["## Progress", ""] + out) if out else ""), images
