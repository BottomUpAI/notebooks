"""The `??` command: an extended, plain-language explanation of a card and its answer.

One Claude call per request; the key comes from the environment or the private folder's .env
(tools/claude_client.py).
The drill decides the grade (`??` before answering is Again); this only explains.

After a pre-answer `??`, `relearn` keeps going: the screen clears, he answers from
memory, and each miss gets a follow-up explanation, until he gets it right once
or types :skip.
"""

from __future__ import annotations

import os
import textwrap

from drill_core import block
from claude_client import GraderError, has_key

DEFAULT_MODEL = "claude-sonnet-5-5"

SYSTEM = """You explain one spaced-repetition card to the learner who just drilled it. He is an experienced systems and infrastructure engineer (fourteen years: C and pointers, SQL, web services, deploys, incident work) who is newer to linear algebra, calculus and PyTorch. Explain with the tools he has: when an idea has a close relative in what he already knows (a tensor as one flat block of memory walked with strides, an index as arithmetic on offsets, a join followed by a group-and-sum, a function you can pass around), use that, and say where the comparison stops holding. Don't use childlike analogies (wagons, puppies, cookies); he then has to translate them back before he can use them. Plain words and short sentences all the same. Write to him as "you". About 150-250 words of plain text, no Markdown headings or bullet lists; short paragraphs are fine, and code identifiers may appear inline.

When he asks for this, the usual trouble is the card itself: the question is terse, leans on jargon, or assumes something he was never shown. So start there. Say in full what the question is asking, unpacking each compressed phrase and each term of art. If the answer uses a function, method or argument he may not have met (`chunk`, `gather`, `unfold`, a `dim=` he has to choose), say what it does in one or two sentences with its smallest possible example, as the documentation would, before using it.

Then cover, in order: why the card's answer is right, building it up from the pieces; and, if he made an attempt, what his attempt does instead and the one idea that separates the two. End with one sentence he can hold onto.

Explain only this card. Don't add new exercises, and don't pad with encouragement.

If he tries again and misses, you'll get his new attempt and what the check found. Then explain only what's still off, in about 60-150 words, building on what you already said rather than repeating it. Don't give him the answer verbatim; he's about to type it from memory."""

FOLLOWUP = "His new attempt, from memory:\n{attempt}\n\nWhat the check found: {result}"

KIND_RULES = {
    "code": "This is a code card: he types one Python expression (einops, torch, numpy). Name what each axis or index means; say shapes in words as well as symbols.",
    "lean": "This is a Lean card from the Natural Number Game: he types one tactic (a step) or a short proof. The question shows the goal as Lean prints it; `⊢` marks what is to be proved. Say what the goal means in plain words, what each tactic does to the goal, and what each lemma says. Use only the game's tactics (rfl, rw, nth_rewrite, repeat, induction) and its lemma names.",
    "ml": "This is an ML component card: he writes a small piece of a network (a function, a method or a module). Say what the piece is for, what goes in and what comes out, and name what each axis of each tensor means, with shapes in words as well as symbols. Never trace the code step by step or walk through an example's values.",
    "shader": "This is a shader card: he writes a WGSL fragment shader, `fn shade(pos: vec2f) -> vec3f`, which is run once for every pixel and returns that pixel's color; `pos` is the pixel's center in pixels from the top-left, `size` is the picture's (width, height) and `time` is seconds. His answer is checked by rendering it and comparing the picture with the card's. Say what each line works out for one pixel and what the whole picture then looks like; where NumPy has the same function on a whole grid (step, mix, maximum), say so. Never trace it pixel by pixel.",
    "dsa": "This is a DSA card: he writes a whole function. Explain the contract and what each index or pointer means (its meaning line), and why the loop's start, step and exit make that meaning hold. Never trace the code step by step or walk through an example's values iteration by iteration.",
}


def _content(kind: str, front: str, answer: str, notes: str, attempt: str, setup: str) -> str:
    parts = [f"Kind: {kind}", f"Question: {front}"]
    if setup:
        parts.append(f"Setup:\n{setup}")
    parts.append(f"Card's answer:\n{answer}")
    if notes:
        parts.append(f"Card notes: {notes}")
    parts.append(f"His attempt:\n{attempt}" if attempt else "He didn't attempt it.")
    return "\n\n".join(parts)


def _messages(kind, front, answer, notes, attempt, setup, followups) -> list[dict]:
    msgs = [{"role": "user", "content": _content(kind, front, answer, notes, attempt, setup)}]
    for said, new_attempt, result in followups:
        msgs += [{"role": "assistant", "content": said},
                 {"role": "user", "content": FOLLOWUP.format(attempt=new_attempt, result=result)}]
    return msgs


def explain(kind: str, front: str, answer: str, notes: str = "", attempt: str = "", setup: str = "",
            followups: tuple = (), *, client=None, model: str | None = None) -> str:
    """followups: (earlier explanation, new attempt, what the check found) per miss since the first."""
    try:
        import anthropic
    except ImportError:
        raise GraderError("the anthropic package isn't installed in this Python (or Jupyter kernel)") from None

    model = model or os.environ.get("EXPLAIN_MODEL", DEFAULT_MODEL)
    system = SYSTEM + "\n\n" + KIND_RULES.get(kind, "")
    try:
        if client is None:
            if not has_key():
                raise GraderError("no ANTHROPIC_API_KEY (set it in the shell or the private folder's .env)")
            client = anthropic.Anthropic()
        r = client.messages.create(
            model=model, max_tokens=2048, system=system,
            messages=_messages(kind, front, answer, notes, attempt, setup, followups),
            output_config={"effort": "low"},
        )
    except anthropic.APIError as e:
        raise GraderError(f"{type(e).__name__}: {e}") from e
    except (anthropic.AnthropicError, TypeError) as e:
        raise GraderError(str(e)) from e
    text = "".join(b.text for b in r.content if b.type == "text").strip()
    if not text:
        raise GraderError(f"empty reply ({r.stop_reason})")
    return text


READY = "  Enter when you're ready to answer from memory: "


def show(kind: str, front: str, answer: str, notes: str = "", attempt: str = "", setup: str = "",
         followups: tuple = (), *, explainer=None) -> str | None:
    """Print the explanation, indented and wrapped, and return it; on failure say so and return None."""
    print("  Explaining…", flush=True)
    try:
        text = (explainer or explain)(kind, front, answer, notes, attempt, setup, followups)
    except GraderError as e:
        print(f"  Couldn't explain ({e}).")
        return None
    for para in text.split("\n\n"):
        print(textwrap.fill(" ".join(para.split()), width=88, initial_indent="  ", subsequent_indent="  "))
        print()
    return text


def clear() -> None:
    """Wipe the screen so the answer can't be copied off it."""
    try:
        from IPython import get_ipython
        if get_ipython() is not None and "IPKernelApp" in get_ipython().config:
            from IPython.display import clear_output
            clear_output()
            return
    except ImportError:
        pass
    print("\033[2J\033[H", end="", flush=True)


def relearn(kind: str, front: str, answer: str, notes: str, attempt: str, setup: str,
            *, read, check, show_front) -> str:
    """Explain, then loop: clear, answer from memory, check; a miss gets a follow-up.

    read() returns his typed answer ("q" quits, ":skip" leaves the loop).
    check(typed) returns (right, what the check found), or raises GraderError.
    Returns "right", "skip" or "quit". The grade (Again) is the caller's.
    """
    said = show(kind, front, answer, notes, attempt, setup)
    if said is None:
        return "skip"
    followups = []
    while True:
        input(READY)
        clear()
        show_front()
        print("  From memory now (:skip to move on).")
        typed = read()
        if typed is None or typed == "q":
            return "quit"
        if typed == ":skip":
            print()
            return "skip"
        try:
            right, result = check(typed)
        except GraderError as e:
            print(f"  Couldn't check it ({e}); moving on.\n")
            return "skip"
        if right:
            print("  Right. That one's back in your head.\n")
            return "right"
        print(block("Not yet", result))
        followups.append((said, typed, result))
        said = show(kind, front, answer, notes, attempt, setup, tuple(followups))
        if said is None:
            return "skip"
