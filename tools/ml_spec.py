"""The given block on an ML card: what goes in, in what shape, and what comes back.

The DSA block (tools/dsa_spec.py) with tensor shapes in place of value ranges, and room for
a class: its `__init__`, the parameters and layers it stores, and its methods. One card:

    class Shift(nn.Module):
        def __init__(self, n: int)
            self.bias: learnable (n,), all 0
        def forward(self, x: (batch, n)) -> (batch, n)

A card holds it as `spec`:

    {"given": ["uniform(shape, k) -> (*shape)"],
     "class": {"name": "Shift", "init": "n: int",
               "attrs": ["bias: learnable (n,)", ...],
               "methods": ["forward(self, x: (batch, n)) -> (batch, n)"]},
     "sig": "...", "where": [...], "in_place": [...], "leaves": [...]}

- `given`: what the card hands over, one line each, shown after "given".
- `class`: a class to write. Shown bare, `class Shift(...):` and one `def name(...)` per method to
  write; the attributes and shapes are checked but not shown, so the prose must name them. `methods` lists only what the card asks for: an `__init__`-only
  card lists none, and the solution must define exactly `__init__` and the listed methods.
  An attribute is `name: learnable (shape)` (an nn.Parameter; the block says "learnable" so
  as not to name the class the card is asking for), `name: learnable` (when the shape is the
  point of the card), or `name: Linear(...)` for a layer; {"text", "check"} adds a fact about it
  (`check` sees `self` and the `__init__` arguments).
- `sig`: a function to write instead, or one method when `class` is given (then `class`
  is shown as given and its `__init__` comes from the setup).
- A shape is `(a, b)`, `(batch, *rest)`, `()` for a scalar tensor, optionally followed by
  `long` or `bool` (float otherwise). A name is one size, the same everywhere in a call;
  a name that is also an argument (`n`, `shape`) takes that argument's value. Any other
  annotation is a Python type (`int`, `float`, `nn.Module`, `list[Parameter]`).
- `where`: facts over the arguments and the sizes, as in the DSA block (`labels[i]` means
  every item).
- `in_place`: arguments the function changes. Every other tensor or module argument is
  held unchanged.
- `leaves`: for a card that is a few lines rather than a function, the names it must leave
  behind, `bias_grad: (2,)`.

`problems(spec, setup, solution, tests)` runs the tests against the reference and lists
what disagrees with the block, and also any size the tests only ever try at 1 (a broadcast
bug hides there). tests/test_ml_spec.py runs it over every ML card.
"""

from __future__ import annotations

import ast
import copy
import math
import re
import sys
import typing
from dataclasses import dataclass, field

import torch
import torch.nn as nn

import code_checks
import dsa_spec

FENCE = dsa_spec.FENCE
GEN = 0x20 | 0x200   # CO_GENERATOR | CO_ASYNC_GENERATOR


# ---------- reading the block ----------


@dataclass
class Shape:
    dims: list[str]      # "3", "batch", "*rest"
    dtype: str = "float"
    param: bool = False  # nn.Parameter
    any_shape: bool = False

    def text(self) -> str:
        inner = ", ".join(self.dims) + ("," if len(self.dims) == 1 and not self.dims[0].startswith("*") else "")
        out = "" if self.any_shape else f"({inner})"
        if self.dtype != "float":
            out += f" {self.dtype}"
        return f"Parameter {out}".strip() if self.param else out


def parse_ann(src: str):
    """A Shape, or a Python type, or the text itself when it is neither (shown, not checked)."""
    s = src.strip()
    param = _is_param(s)
    if param:
        s = s.split(None, 1)[1].strip() if " " in s else ""
        if not s:
            return Shape([], param=True, any_shape=True)
    if s.startswith("("):
        depth, dims, cur = 0, [], ""
        for close, ch in enumerate(s):
            depth += {"(": 1, ")": -1}.get(ch, 0)
            if depth == 0:
                break
            if ch == "," and depth == 1:
                dims.append(cur.strip())
                cur = ""
            elif close > 0:
                cur += ch
        dims = [d for d in dims + [cur.strip()] if d]
        word = (s[close + 1:].split() or ["float"])[0].strip(",")
        return Shape(dims, word if word in ("long", "bool", "any") else "float", param)
    try:
        return eval(s, {"__builtins__": {}}, {**dsa_spec._TYPES, "nn": nn, "Parameter": nn.Parameter,
                                              "Tensor": torch.Tensor, "Iterator": typing.Iterator})
    except Exception:
        return s


@dataclass
class Sig:
    name: str
    params: list[str]
    anns: dict           # param -> annotation source
    ret: str | None


def parse_sig(sig: str) -> Sig:
    sig = sig.strip()
    open_ = sig.index("(")
    name, depth = sig[:open_], 0
    for close in range(open_, len(sig)):
        depth += {"(": 1, ")": -1}.get(sig[close], 0)
        if depth == 0:
            break
    inside, tail = sig[open_ + 1:close], sig[close + 1:].strip()
    ret = tail[2:] if tail.startswith("->") else None
    params, anns, depth, cur = [], {}, 0, ""
    for ch in inside + ",":
        if ch == "," and depth == 0:
            if cur.strip():
                p, _, a = cur.partition(":")
                params.append(p.strip())
                if a.strip():
                    anns[p.strip()] = a.strip()
            cur = ""
            continue
        depth += ch in "([" and 1 or (ch in ")]" and -1 or 0)
        cur += ch
    return Sig(name, params, anns, ret.strip() if ret else None)


def _text(line) -> str:
    return line["text"] if isinstance(line, dict) else line


def _check(line) -> str:
    return dsa_spec._expand(line["check"] if isinstance(line, dict) else line)


def _is_param(ann: str) -> bool:
    """`learnable (n,)` is an nn.Parameter of that shape. The block says "learnable", as the
    prose does, so that knowing it takes nn.Parameter stays part of the card."""
    return ann.startswith("learnable") or ann.startswith("Parameter (") or ann == "Parameter"


def _ann_part(ann: str) -> str:
    """The checked part of an attribute's annotation: `Parameter (n,)` of `Parameter (n,), all 0`."""
    m = re.match(r"(?:learnable|Parameter)(\s*\([^)]*\)(\s+(long|bool))?)?", ann)
    return m.group(0) if m else ann


def _attr(line) -> tuple[str, str]:
    name, _, ann = _text(line).partition(":")
    return name.strip(), ann.strip()


def lines(spec: dict) -> list[str]:
    out = [f"given {g}" for g in spec.get("given", [])]
    c = spec.get("class")
    if c:
        head = f"class {c['name']}({c.get('base', 'nn.Module')}):"
        body = [f"    def __init__(self, {c['init']})" if c.get("init") else "    def __init__(self)"]
        body += [f"        self.{_text(a)}" for a in c.get("attrs", [])]
        if spec.get("sig"):          # the class is given; the card writes one method
            out += [f"given {head}", *body]
        else:
            # A class to write shows only which methods to write (his call, Dec 16, 2026): no base,
            # arguments, attributes or shapes, which handed over the answer. The prose names them.
            out += [f"class {c['name']}(...):", "    def __init__(...)",
                    *(f"    def {m.split('(', 1)[0]}(...)" for m in c.get("methods", []))]
    if spec.get("sig"):
        out.append(f"def {spec['sig']}" if c else spec["sig"])
    if not (c and not spec.get("sig")):     # a bare class skeleton has no names for these to refer to
        out += [_text(w) for w in spec.get("where", [])]
    out += [f"{p} is changed in place" for p in spec.get("in_place", [])]
    out += [f"leave {_text(l)}" for l in spec.get("leaves", [])]
    return out


def block(spec: dict) -> str:
    return "\n".join([FENCE, *lines(spec), FENCE])


def front(card: dict) -> str:
    spec = card.get("spec")
    return f"{block(spec)}\n\n{card['front']}" if spec else card["front"]


def variant_front(card: dict, v: dict) -> str:
    return front({"front": v["front"], "spec": v.get("spec", card.get("spec"))})


def variants_with_fronts(card: dict) -> list[dict]:
    return [{**{k: x for k, x in v.items() if k != "spec"}, "front": variant_front(card, v)}
            for v in card.get("variants", [])]


# ---------- matching a value ----------


def _bind(env: dict, name: str, value) -> bool:
    if name in env:
        return env[name] == value
    env[name] = value
    return True


def _fmt(dims: list[str]) -> str:
    return f"({dims[0]},)" if len(dims) == 1 and not dims[0].startswith("*") else f"({', '.join(dims)})"


def match_shape(t, shape: Shape, env: dict) -> str | None:
    """Why `t` doesn't fit `shape` (binding the names in env), or None."""
    if not isinstance(t, torch.Tensor):
        return f"is {type(t).__name__}, not a tensor"
    if shape.param and not isinstance(t, nn.Parameter):
        return "is a plain tensor, not an nn.Parameter"
    want = {"float": t.is_floating_point(), "long": t.dtype in (torch.int64, torch.int32),
            "bool": t.dtype == torch.bool}.get(shape.dtype, True)
    if not want:
        return f"has dtype {t.dtype}, not {shape.dtype}"
    if shape.any_shape:
        return None
    actual = tuple(t.shape)
    stars = [i for i, d in enumerate(shape.dims) if d.startswith("*")]
    if not stars:
        if len(actual) != len(shape.dims):
            return f"has shape {actual}, not {_fmt(shape.dims)}"
        pairs = list(zip(shape.dims, actual))
    else:
        s = stars[0]
        before, after = shape.dims[:s], shape.dims[s + 1:]
        if len(actual) < len(before) + len(after):
            return f"has shape {actual}, too few axes for {_fmt(shape.dims)}"
        mid = actual[len(before): len(actual) - len(after)]
        if not _bind(env, shape.dims[s][1:], tuple(mid)):
            return f"has shape {actual}, but {shape.dims[s][1:]} is {env[shape.dims[s][1:]]}"
        pairs = list(zip(before, actual)) + list(zip(after, actual[len(actual) - len(after):]))
    for d, n in pairs:
        if d.isdigit():
            if int(d) != n:
                return f"has shape {actual}, not {_fmt(shape.dims)}"
        elif d.isidentifier():
            if not _bind(env, d, n):
                return f"has shape {actual}, but {d} is {env[d]}"
        else:                       # a size worked out from others: prod(rest), n - 1
            try:
                want = eval(d, {"__builtins__": {}, "prod": math.prod, **env})
            except Exception:
                continue
            if want != n:
                return f"has shape {actual}, not {_fmt(shape.dims)}"
    return None


def why_not(value, ann: str, env: dict) -> str | None:
    a = parse_ann(ann)
    if isinstance(a, Shape):
        return match_shape(value, a, env)
    if isinstance(a, str):
        return None          # shown only
    if typing.get_origin(a) is typing.get_origin(typing.Iterator[int]) or a is typing.Iterator:
        return None
    if a is nn.Parameter or (isinstance(a, type) and issubclass(a, torch.Tensor)):
        return None if isinstance(value, a) else f"is {type(value).__name__}, not {ann}"
    return None if dsa_spec.fits(value, a) else f"is {code_checks.short(value)}, not {ann}"


def _sizes(args: dict) -> dict:
    """Arguments that are sizes: an int names one, a tuple of ints names several."""
    env = {}
    for k, v in args.items():
        if isinstance(v, int) and not isinstance(v, bool):
            env[k] = v
        elif isinstance(v, (tuple, list, torch.Size)) and v and all(isinstance(x, int) for x in v):
            env[k] = tuple(v)
    return env


# ---------- running the tests ----------


def _snap(v):
    if isinstance(v, torch.Tensor):
        return v.detach().clone()
    if isinstance(v, nn.Module):
        return {k: t.detach().clone() for k, t in v.state_dict().items()}
    if isinstance(v, (list, tuple)) and any(isinstance(x, torch.Tensor) for x in v):
        return [_snap(x) for x in v]
    try:
        return copy.deepcopy(v)
    except Exception:
        return v


def _same(a, b) -> bool:
    if isinstance(a, torch.Tensor) and isinstance(b, torch.Tensor):
        return a.shape == b.shape and torch.equal(a, b)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    try:
        return bool(a == b)
    except Exception:
        return True


@dataclass
class Call:
    kind: str            # "init" or "call"
    name: str            # the function's name
    args: dict           # the arguments themselves (self too)
    before: dict         # snapshots before
    after: dict = field(default_factory=dict)
    result: object = None
    generator: bool = False


@dataclass
class Record:
    calls: list[Call] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    namespaces: list[dict] = field(default_factory=list)


def _codes(spec: dict, ns: dict) -> tuple[object, object, list[str]]:
    """The code of the class's __init__, the code(s) of what is written, and what's missing."""
    c, missing = spec.get("class"), []
    init = None
    if c:
        cls = ns.get(c["name"])
        if not isinstance(cls, type):
            return None, [], [f"the reference defines no class {c['name']}"]
        init = cls.__init__.__code__ if hasattr(cls.__init__, "__code__") else None
    if spec.get("sig"):
        name = parse_sig(spec["sig"]).name
        fn = ns.get(name) or (getattr(ns.get(c["name"]), name, None) if c else None)
        if not callable(fn):
            return init, [], [f"the reference defines no {name}"]
        return init, [fn.__code__], missing
    if c:
        cls = ns[c["name"]]
        codes = []
        for m in c.get("methods", []):
            name = parse_sig(m).name
            fn = cls.__dict__.get(name)
            if fn is None:
                missing.append(f"{c['name']} has no {name}")
            else:
                codes.append(fn.__code__)
        return init, codes, missing
    return None, [], missing


def record(spec: dict, setup: str, solution: str, tests, timeout: float = 10.0) -> Record:
    rec = Record()
    for case in code_checks.cases(tests):
        ns: dict = {}
        exec(setup, ns)
        exec(solution, ns)
        rec.namespaces.append(ns)
        init, codes, missing = _codes(spec, ns)
        if missing:
            rec.failures += missing
            return rec
        watched = set(codes) | ({init} if init else set())
        stack: list = []
        seen_gen: set = set()

        def prof(frame, event, arg):
            code = frame.f_code
            if code not in watched:
                return
            gen = bool(code.co_flags & GEN)
            names = code.co_varnames[: code.co_argcount]
            if event == "call":
                if gen and id(frame) in seen_gen:
                    return
                args = {p: frame.f_locals[p] for p in names}
                c = Call("init" if code is init else "call", code.co_name, args,
                         {p: _snap(v) for p, v in args.items() if p != "self"}, generator=gen)
                if gen:
                    seen_gen.add(id(frame))
                    rec.calls.append(c)
                else:
                    stack.append(c)
            elif event == "return" and not gen and stack:
                c = stack.pop()
                c.after = {p: _snap(frame.f_locals.get(p)) for p in names if p != "self"}
                if c.kind == "init":
                    try:     # the module as __init__ left it: the tests may change it afterwards
                        c.after["self"] = copy.deepcopy(frame.f_locals["self"])
                    except Exception:
                        c.after["self"] = frame.f_locals["self"]
                c.result = arg
                rec.calls.append(c)

        sys.setprofile(prof)
        try:
            fail = code_checks.run_case(ns, case, timeout)
        finally:
            sys.setprofile(None)
        if fail:
            rec.failures.append(fail)
    return rec


# ---------- what the tests and the block disagree on ----------


def _defined(solution: str) -> tuple[set, dict]:
    tree = ast.parse(solution)
    funcs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    classes = {n.name: [m.name for m in n.body if isinstance(m, ast.FunctionDef)]
               for n in tree.body if isinstance(n, ast.ClassDef)}
    return funcs, classes


def _short(args: dict) -> str:
    def one(v):
        if isinstance(v, torch.Tensor):
            return f"tensor{tuple(v.shape)}"
        if isinstance(v, nn.Module):
            return type(v).__name__
        return code_checks.short(v)
    return ", ".join(f"{k}={one(v)}" for k, v in args.items() if k != "self")


def _where_ok(line, env: dict) -> bool:
    try:
        return bool(eval(_check(line), {"__builtins__": __builtins__, "torch": torch, "math": math,
                                         "prod": math.prod, **env}))
    except Exception:
        return False


def problems(spec: dict, setup: str, solution: str, tests) -> list[str]:
    out: list[str] = []
    c = spec.get("class")
    sig = parse_sig(spec["sig"]) if spec.get("sig") else None
    funcs, classes = _defined(solution)

    # What the solution defines is what the block asks for.
    if c and not sig:
        want = ["__init__"] + [parse_sig(m).name for m in c.get("methods", [])]
        got = classes.get(c["name"])
        if got is None:
            out.append(f"the reference defines no class {c['name']}")
        elif sorted(got) != sorted(want):
            out.append(f"{c['name']} defines {', '.join(got)}; the block asks for {', '.join(want)}")
    if sig and sig.name not in funcs:
        out.append(f"the reference defines no function {sig.name}")
    if sig:
        for p in sig.params:
            if p != "self" and p not in sig.anns:
                out.append(f"{p} has no type in the block")

    if spec.get("leaves"):
        return out + _leaves(spec, setup, solution, tests)

    rec = record(spec, setup, solution, tests)
    out += [f"the reference fails a test: {f}" for f in rec.failures]
    if rec.failures:
        return out

    init_args: dict[int, dict] = {}
    for call in rec.calls:
        if call.kind == "init":
            init_args[id(call.args["self"])] = {k: v for k, v in call.args.items() if k != "self"}
    sized: dict[str, set] = {}

    def note(env, fixed):
        for k, v in env.items():
            if k not in fixed:
                sized.setdefault(k, set()).add(v)

    # Every __init__: what it stores, in order, and in what shape.
    if c:
        attrs = [(*_attr(a), a) for a in c.get("attrs", [])]
        inits = [call for call in rec.calls if call.kind == "init"]
        if not inits:
            out.append(f"no test constructs {c['name']}")
        for call in inits:
            self = call.after.get("self", call.args["self"])
            args = {k: v for k, v in call.args.items() if k != "self"}
            if not isinstance(self, nn.Module):
                continue
            stored = list(self._parameters) + list(self._modules)
            params = [n for n, ann, _ in attrs if _is_param(ann)]
            layers = [n for n, ann, _ in attrs if not _is_param(ann)]
            if params != list(self._parameters) or layers != list(self._modules):
                out.append(f"{c['name']}({_short(args)}) stores {', '.join(stored) or 'nothing'}; "
                           f"the block says {', '.join(n for n, _, _ in attrs) or 'nothing'}")
                continue
            env = _sizes(args)
            fixed = set(env)
            for name, ann, line in attrs:
                v = getattr(self, name, None)
                layer = re.match(r"(\w+)\(", ann)
                if _is_param(ann):
                    why = match_shape(v, parse_ann(_ann_part(ann)), env)
                elif layer:
                    # each test case defines its own classes, so a layer is known by its class's name
                    names = {k.__name__ for k in type(v).__mro__}
                    why = None if layer.group(1) in names else f"is {type(v).__name__}, not {layer.group(1)}"
                else:
                    why = why_not(v, ann, env)
                if why:
                    out.append(f"{c['name']}({_short(args)}): self.{name} {why}")
                if isinstance(line, dict) and not _where_ok(line, {"self": self, **args}):
                    out.append(f"{c['name']}({_short(args)}): not {line['text']}")
            note(env, fixed)

    # Every call of what's written: its arguments, its result, what it changed.
    sigs = [sig] if sig else [parse_sig(m) for m in (c or {}).get("methods", [])]
    by_code = {s.name: s for s in sigs}
    calls = [call for call in rec.calls if call.kind == "call"]
    if sigs and not calls:
        out.append(f"no test calls {', '.join(by_code)}")
    in_place = set(spec.get("in_place", []))
    for call in calls:
        s = by_code.get(call.name)
        if s is None:
            continue
        args = {k: v for k, v in call.args.items() if k != "self"}
        env = _sizes(args)
        if "self" in call.args:
            env.update(_sizes(init_args.get(id(call.args["self"]), {})))
        fixed = set(env)
        for p, ann in s.anns.items():
            if p in args:
                why = why_not(args[p], ann, env)
                if why:
                    out.append(f"{s.name}({_short(args)}): {p} {why}")
        if s.ret and not call.generator:
            why = why_not(call.result, s.ret, env)
            if why:
                out.append(f"{s.name}({_short(args)}) returns a value that {why}")
        for w in spec.get("where", []):
            if not _where_ok(w, {**env, **args, "result": call.result}):
                out.append(f"{s.name}({_short(args)}): not {_text(w)}")
        for p in args:
            if p in in_place or p not in call.after:
                continue
            held = isinstance(args[p], (torch.Tensor, nn.Module)) or (
                isinstance(args[p], (list, tuple)) and any(isinstance(x, torch.Tensor) for x in args[p]))
            if held and not _same(call.before[p], call.after[p]):
                out.append(f"{s.name}({_short(args)}) changes {p}; the block says nothing about that")
        note(env, fixed)

    for name, values in sized.items():
        if all(v == 1 or v == () for v in values):
            out.append(f"every test has {name} = 1: try a size above 1")
    return out


def _leaves(spec: dict, setup: str, solution: str, tests) -> list[str]:
    out = []
    ns: dict = {}
    exec(setup, ns)
    try:
        exec(solution, ns)
    except Exception as e:
        return [f"the reference raises {type(e).__name__}: {e}"]
    for line in spec["leaves"]:
        name, ann = _attr(line)
        if name not in ns:
            out.append(f"the reference leaves no {name}")
            continue
        why = why_not(ns[name], ann, {})
        if why:
            out.append(f"{name} {why}")
        if isinstance(line, dict) and not _where_ok(line, ns):
            out.append(f"not {line['text']}")
    for case in code_checks.cases(tests):
        fail = code_checks.run_case(dict(ns), case, 10.0)
        if fail:
            out.append(f"the reference fails a test: {fail}")
    return out


def all_problems(card: dict) -> list[str]:
    if not card.get("spec"):
        return ["no spec"]
    out = list(problems(card["spec"], card["setup"], card["solution"], card["tests"]))
    for j, v in enumerate(card.get("variants", [])):
        spec = v.get("spec", card["spec"])
        out += [f"variant {j}: {p}" for p in problems(spec, v["setup"], v.get("solution", card["solution"]), v["tests"])]
    return out


def main(argv: list[str]) -> int:
    import json
    bad = 0
    for path in argv:
        for i, card in enumerate(json.load(open(path))):
            ps = all_problems(card)
            if ps:
                bad += 1
                print(f"{path} #{i}: {card['front'][:70]}")
                for p in ps:
                    print(f"  - {p}")
    if not bad:
        print("Every block agrees with its tests.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
