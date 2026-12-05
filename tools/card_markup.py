"""Card text is written in a little Markdown and stored in Anki as HTML.

    `code`   **bold**   *italic*   $math$ (LaTeX)   a newline is a line break

`to_html` makes the HTML an Anki field holds: Anki shows it as it is (its MathJax reads
\\( \\)), the notebook drill shows the same HTML (tools/exec_cards.py), and the terminal
drill strips the tags. Code and math are left alone inside: a `*` in `784 * 100` or in
$a * b$ is never emphasis.
"""

from __future__ import annotations

import html
import re

_SPANS = re.compile(r"(`[^`\n]+`|\$[^$\n]+\$)")
_BOLD = re.compile(r"\*\*(\S(?:.*?\S)?)\*\*")
_ITALIC = re.compile(r"(?<![*\w])\*(\S(?:[^*\n]*?\S)?)\*(?![*\w])")


def to_html(text: str) -> str:
    out = []
    for part in _SPANS.split(text):
        if len(part) > 2 and part[0] == part[-1] == "`":
            out.append(f"<code>{html.escape(part[1:-1], quote=False)}</code>")
        elif len(part) > 2 and part[0] == part[-1] == "$":
            out.append(f"\\({html.escape(part[1:-1], quote=False)}\\)")
        else:
            part = html.escape(part, quote=False)
            part = _BOLD.sub(r"<b>\1</b>", part)
            part = _ITALIC.sub(r"<i>\1</i>", part)
            out.append(part.replace("\n", "<br>"))
    return "".join(out)
