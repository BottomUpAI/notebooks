"""Checks for the exercises in 03-groups-and-search.

    import checks03 as check
    check.ex1(with_defaults)

Each check works the answer out afresh, with torch's own optimizer where there is one, on inputs
it makes itself. A check prints one line and never raises.
"""
import dataclasses
import math
import types

import torch
import torch.nn as nn

from checks01 import FROZEN, GRAD_CHANGED, exercise, _follow, _gen, _number


# --- 1. Filling in the defaults ---

@exercise(1, "with-defaults")
def ex1(with_defaults=...):
    """with_defaults(groups, defaults): each group with the defaults filled in; the group's own settings win."""
    a, b, c = torch.zeros(2), torch.zeros(3), torch.zeros(1)
    groups = [{"params": [a], "lr": 0.5}, {"params": [b, c]}, {"params": [], "lr": 0.2, "weight_decay": 0.3}]
    defaults = {"lr": 0.01, "weight_decay": 0.1}
    out = with_defaults(groups, defaults)
    if out is None:
        return "It returned None. Put your code in place of the ..."
    if not isinstance(out, list) or len(out) != 3 or not all(isinstance(g, dict) for g in out):
        return "It should return a list with one dictionary for each group."
    if defaults != {"lr": 0.01, "weight_decay": 0.1}:
        return "It changed the defaults. Build a new dictionary for each group: {**defaults, **group}."
    want = [(0.5, 0.1), (0.01, 0.1), (0.2, 0.3)]
    for i, (g, (lr, wd)) in enumerate(zip(out, want)):
        if "params" not in g or len(g["params"]) != len(groups[i]["params"]) or any(
                x is not y for x, y in zip(g["params"], groups[i]["params"])):
            return "Each result should keep its group's params, the same tensors."
        if "lr" not in g or "weight_decay" not in g:
            return f"Group {i} is missing a setting. Every result needs every key of the defaults."
        if (g["lr"], g["weight_decay"]) != (lr, wd):
            if (g["lr"], g["weight_decay"]) == (0.01, 0.1):
                return (f"Group {i} came back with the defaults in place of its own settings. In {{**a, **b}} the later "
                        "one wins, so the group goes last: {**defaults, **group}.")
            return f"Group {i} should have lr {lr} and weight_decay {wd}; it has lr {g['lr']} and weight_decay {g['weight_decay']}."
    return None


# --- 2. An optimizer that steps group by group ---

def _split(params):
    params = list(params)
    return [{"params": [p for p in params if p.ndim >= 2], "lr": 0.1, "weight_decay": 0.2},
            {"params": [p for p in params if p.ndim < 2]}]


@exercise(2, "group-sgd")
def ex2(GroupSGD=...):
    """GroupSGD: the same numbers as torch.optim.SGD given the same groups."""
    for what, kw in (("With the same settings for every group", None), ("With a group that has its own lr and weight_decay", 1)):
        make = (lambda ps: [{"params": list(ps)}]) if kw is None else _split
        found = _follow(lambda ps: GroupSGD(make(ps), lr=0.02, weight_decay=0.05),
                        lambda ps: torch.optim.SGD(make(ps), lr=0.02, weight_decay=0.05))
        if found is None:
            continue
        kind, step = found
        if kind == "grad":
            return GRAD_CHANGED
        if kind == "frozen":
            return FROZEN
        if kw is None:
            return f"{what} it parts from torch.optim.SGD on step {step}. The step is p -= lr * (p.grad + wd * p)."
        return (f"{what} it parts from torch.optim.SGD on step {step}. Inside the loop, read the settings from the group: "
                "group[\"lr\"] and group[\"weight_decay\"].")
    net = nn.Linear(2, 2)
    opt = GroupSGD([{"params": list(net.parameters())}], lr=0.1)
    net(torch.ones(1, 2)).sum().backward()
    opt.zero_grad()
    if any(p.grad is not None and p.grad.abs().sum() != 0 for p in net.parameters()):
        return "After zero_grad() a parameter still has its gradient. Go through every group's params."
    return None


# --- 3. Decay for the weights only ---

@exercise(3, "decay-groups")
def ex3(decay_groups=...):
    """decay_groups(model, weight_decay): the parameters with 2 or more axes, with the decay; then the rest, with 0."""
    model = nn.Sequential(nn.Linear(3, 4), nn.BatchNorm1d(4), nn.Linear(4, 2))
    out = decay_groups(model, 0.3)
    if out is None:
        return "It returned None. Put your code in place of the ..."
    if not isinstance(out, (list, tuple)) or len(out) != 2 or not all(isinstance(g, dict) for g in out):
        return "It should return a list of two groups, each a dictionary."
    for g in out:
        if "params" not in g or "weight_decay" not in g:
            return 'Each group needs "params" and "weight_decay".'
    first, second = (list(g["params"]) for g in out)
    if not first and not second:
        return "Both groups are empty. Go through model.parameters() and sort each by p.ndim."
    wide = [p for p in model.parameters() if p.ndim >= 2]
    thin = [p for p in model.parameters() if p.ndim < 2]
    same = lambda xs, ys: len(xs) == len(ys) and all(any(x is y for y in ys) for x in xs)
    if same(first, thin) and same(second, wide):
        return "The groups are in the other order. The group that decays comes first."
    if len(first) + len(second) != len(wide) + len(thin):
        return f"The two groups hold {len(first) + len(second)} parameters between them; the model has {len(wide) + len(thin)}. Each belongs to exactly one group."
    if not same(first, wide):
        if any(p is model[1].weight for p in first):
            return ("The batch norm's weight is in the group that decays. It has one axis, like a bias. Sort by "
                    "p.ndim >= 2, not by the parameter's name.")
        return "The first group should hold exactly the parameters with 2 or more axes: the two linear layers' weights."
    if not same(second, thin):
        return "The second group should hold every parameter with one axis: the biases and the batch norm's two."
    if out[0]["weight_decay"] != 0.3:
        return "The first group's weight_decay should be the number passed in."
    if out[1]["weight_decay"] != 0:
        return "The second group's weight_decay should be 0.0."
    try:
        torch.optim.AdamW(out, lr=0.1)
    except Exception as e:
        return f"torch would not take these groups: {' '.join(str(e).split())[:120]}"
    return None


# --- 4. A run's settings ---

@dataclasses.dataclass
class _Args:
    lr: float = 0.001
    weight_decay: float = 0.0
    batch_size: int = 64
    epochs: int = 1
    seed: int = 0


@exercise(4, "update-args")
def ex4(update_args=...):
    """update_args(args, sampled): a new Args with the sampled settings in place, and args left alone."""
    base = _Args()
    out = update_args(base, {"lr": 0.5, "batch_size": 8})
    if base != _Args():
        return ("It changed the args it was given. Every run of a search starts from the same base, so return a new one: "
                "dataclasses.replace(args, **sampled).")
    if out is None:
        return "It returned None. Return the new args."
    if not isinstance(out, _Args):
        return f"It should return the same kind of object it was given, and returned a {type(out).__name__}."
    if out is base:
        return "It returned the args it was given. Return a new one with the sampled settings in place."
    if (out.lr, out.batch_size) != (0.5, 8):
        return "The sampled settings did not arrive: lr should be 0.5 and batch_size 8."
    if (out.weight_decay, out.epochs, out.seed) != (0.0, 1, 0):
        return "A setting that was not sampled changed. Only the names in the dictionary should."
    if update_args(base, {}) != base:
        return "With nothing sampled it should return args equal to the ones it was given."
    return None


# --- 5. One run ---

def _reference(args):
    from digits import load_digits
    from loop import evaluate, fit, make_mlp
    x_train, y_train, x_test, y_test = load_digits()
    torch.manual_seed(args.seed)
    model = make_mlp()
    groups = [{"params": [p for p in model.parameters() if p.ndim >= 2], "weight_decay": args.weight_decay},
              {"params": [p for p in model.parameters() if p.ndim < 2], "weight_decay": 0.0}]
    optimizer = torch.optim.AdamW(groups, lr=args.lr)
    fit(model, x_train, y_train, optimizer, epochs=args.epochs, batch_size=args.batch_size)
    return evaluate(model, x_test, y_test)


@exercise(5, "run")
def ex5(run=...):
    """run(args): seed, build the network and AdamW from decay_groups, fit, and return the test accuracy."""
    base = dict(lr=0.001, weight_decay=0.0, batch_size=64, epochs=1, seed=0)
    said = {"lr": "args.lr is not reaching the optimizer.",
            "batch_size": "args.batch_size is not reaching fit.",
            "epochs": "args.epochs is not reaching fit.",
            "weight_decay": "args.weight_decay is not reaching decay_groups.",
            "seed": "Call torch.manual_seed(args.seed) before the network is built."}
    state = torch.random.get_rng_state()
    try:
        first = None
        for name, value in ((None, None), ("lr", 0.00002), ("batch_size", 1000), ("epochs", 2), ("weight_decay", 30.0),
                            ("seed", 3)):
            args = types.SimpleNamespace(**{**base, **({name: value} if name else {})})
            acc, hint = _number(run(args))
            if hint:
                return hint
            if not 0 <= acc <= 1:
                return f"It returned {acc:g}. It should return the test accuracy, a fraction between 0 and 1."
            want = _reference(args)
            if name is None:
                first = acc
                torch.manual_seed(977)          # move the global generator, as any cell run in between would
                again, _ = _number(run(args))
                if again != acc:
                    return (f"Two runs with the same settings gave {acc:.3f} and {again:.3f}. "
                            "Call torch.manual_seed(args.seed) before the network is built.")
                if abs(acc - want) > 0.01:
                    if acc < 0.3:
                        return f"With lr=0.001 it returns {acc:.3f}, which is a network that has not learned. Is fit being called on the training digits?"
                    return (f"With the settings lr=0.001, batch_size=64, epochs=1, seed=0 it returns {acc:.3f}; the same recipe "
                            f"here gives {want:.3f}. Check the order: seed, make_mlp(), AdamW over decay_groups, fit, evaluate on the test digits.")
            elif abs(acc - want) > 0.01:
                if name == "seed" and acc == first:
                    return said[name]
                if acc == first:
                    return f"Changing {name} to {value} changed nothing. {said[name]}"
                return f"With {name}={value} it returns {acc:.3f}; the same recipe here gives {want:.3f}. {said[name]}"
            elif name == "seed" and acc == first and want != first:
                return said[name]
    finally:
        torch.random.set_rng_state(state)
    return None


# --- 6. Log-uniform ---

@exercise(6, "log-uniform")
def ex6(log_uniform=...):
    """log_uniform(low, high, g): a number between low and high, with every tenfold stretch equally likely."""
    for low, high, seed in ((1e-4, 1e-1, 1), (2.0, 200.0, 2)):
        g = _gen(seed)
        values = []
        for _ in range(600):
            v, hint = _number(log_uniform(low, high, g))
            if hint:
                return hint
            values.append(v)
        if len(set(values)) < 300:
            return "It keeps returning the same numbers. Draw a fresh one each call: torch.rand((), generator=g)."
        if min(values) < low * (1 - 1e-6) or max(values) > high * (1 + 1e-6):
            if max(values) <= math.log(high) + 1e-6 and min(values) >= math.log(low) - 1e-6:
                return "Those are the logs. Take math.exp of the result to come back to a learning rate."
            return f"With low={low:g} and high={high:g} it returned {min(values):.4g} and {max(values):.4g}, outside the range."
        middle = math.sqrt(low * high)
        below = sum(v < middle for v in values) / len(values)
        if below < 0.42 or below > 0.58:
            if below < 0.2:
                return (f"Only {below:.0%} of its numbers fall below {middle:.3g}, the middle of the range in logs. That is a "
                        "uniform draw between low and high. Draw uniformly between log(low) and log(high), then take exp.")
            return f"{below:.0%} of its numbers fall below {middle:.3g}; about half should."
        third = sum(v < low * (high / low) ** (1 / 3) for v in values) / len(values)
        if third < 0.26 or third > 0.41:
            return "The numbers are in range and not spread evenly in logs. Draw u uniformly, then exp(log(low) + u * (log(high) - log(low)))."
    probe = torch.Generator().manual_seed(5)
    log_uniform(1e-3, 1.0, probe)
    if torch.equal(probe.get_state(), torch.Generator().manual_seed(5).get_state()):
        return "It did not draw from g. Pass generator=g to torch.rand, so a seeded search repeats."
    return None


# --- 7. Sampling a configuration ---

@exercise(7, "sample-config")
def ex7(sample_config=...):
    """sample_config(space, g): one value for each name, a pick from "values" or a log-uniform draw from min to max."""
    log = "log_uniform_values"
    space = {"lr": {"distribution": log, "min": 1e-4, "max": 1e-1}, "batch_size": {"values": [32, 64, 128]},
             "decay": {"distribution": log, "min": 0.5, "max": 50.0}}
    kept = {k: dict(v) for k, v in space.items()}
    g = _gen(3)
    seen = []
    for _ in range(300):
        config = sample_config(space, g)
        if config is None:
            return "It returned None. Put your code in place of the ..."
        if not isinstance(config, dict):
            return f"It should return a dictionary, and returned a {type(config).__name__}."
        if set(config) != set(space):
            return f"The result should have exactly the names in the space: {sorted(space)}. It has {sorted(config)}."
        if config["batch_size"] not in (32, 64, 128):
            return f'batch_size came back as {config["batch_size"]!r}. A spec with "values" gives one of its values, as it is.'
        if isinstance(config["batch_size"], torch.Tensor):
            return "batch_size came back as a tensor. Use .item() on the index and return the value from the list."
        for name in ("lr", "decay"):
            v, hint = _number(config[name], f"The {name} it returns")
            if hint:
                return hint
            if not space[name]["min"] <= v <= space[name]["max"]:
                return f'{name} came back as {v:.4g}, outside {space[name]["min"]:g} to {space[name]["max"]:g}.'
        seen.append(config)
    if space != kept:
        return "It changed the space it was given."
    if {c["batch_size"] for c in seen} != {32, 64, 128}:
        return "In 300 draws some batch size never came up. Pick the index with torch.randint(len(values), (), generator=g)."
    for name in ("lr", "decay"):
        low, high = space[name]["min"], space[name]["max"]
        below = sum(c[name] < math.sqrt(low * high) for c in seen) / len(seen)
        if below < 0.4 or below > 0.6:
            return f"{name} is not spread evenly in logs: {below:.0%} of the draws fall in the lower half. A 'log_uniform_values' setting is drawn with your log_uniform, not uniformly between min and max."
    if len({c["lr"] for c in seen}) < 150:
        return "The draws repeat. Pass g on to every draw."
    return None
