"""Tensors as database tables. Plumbing: nothing here is part of the lesson.

    table("amounts", amounts, ["dish", "ingredient"])   # one row for each entry: (dish, ingredient, val)
    rows = q("SELECT * FROM amounts")                   # runs the query, prints the result, returns the rows
    values(rows)                                        # the val column back as a tensor

The database is sqlite, in memory, and is gone when the kernel stops.
"""
import itertools
import sqlite3

import torch

_db = sqlite3.connect(":memory:")


def table(name, t, cols, labels=None):
    """Create (or replace) table `name` with one row for each entry of `t`: its indices, then `val`."""
    t = torch.as_tensor(t)
    if len(cols) != t.ndim:
        raise ValueError(f"{name} has {t.ndim} axes and was given {len(cols)} column names")
    labels = labels or {}
    _db.execute(f"DROP TABLE IF EXISTS {name}")
    _db.execute(f"CREATE TABLE {name} ({', '.join(cols + ['val'])})")
    marks = ", ".join("?" * (len(cols) + 1))
    for index in itertools.product(*(range(n) for n in t.shape)):
        named = [labels[c][i] if c in labels else i for c, i in zip(cols, index)]
        _db.execute(f"INSERT INTO {name} VALUES ({marks})", named + [_number(t[index].item())])
    _db.commit()


def q(sql, show=True):
    """Run a query. Print the result as a table when `show`, and return the rows."""
    cursor = _db.execute(sql)
    rows = [tuple(_number(x) for x in row) for row in cursor.fetchall()]
    if show:
        head = [d[0] for d in cursor.description]
        text = [[_text(x) for x in row] for row in rows]
        widths = [max(len(h), *(len(r[i]) for r in text)) if text else len(h) for i, h in enumerate(head)]
        print("  ".join(h.ljust(w) for h, w in zip(head, widths)))
        for row, r in zip(rows, text):
            print("  ".join(s.ljust(w) if isinstance(x, str) else s.rjust(w) for x, s, w in zip(row, r, widths)))
    return rows


def values(rows):
    """The last column as a tensor, with one axis for each column before it, in the order the rows arrive."""
    if not rows:
        return torch.zeros(0)
    keys = [list(dict.fromkeys(row[i] for row in rows)) for i in range(len(rows[0]) - 1)]
    out = torch.zeros([len(k) for k in keys])
    for row in rows:
        out[tuple(k.index(x) for k, x in zip(keys, row[:-1]))] = float(row[-1])
    return out


def _number(x):
    return float(x) if isinstance(x, float) else x


def _text(x):
    if isinstance(x, float):
        return str(int(x)) if x == int(x) else f"{x:g}"
    return str(x)
