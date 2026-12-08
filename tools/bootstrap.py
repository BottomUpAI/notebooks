# First cell of every DSA notebook:  %run ../tools/bootstrap.py  (or %run bootstrap.py in tools/)
# Puts tools/ and the repository root on the path (so `arrays.ex01_traversal` imports) and
# loads %%try (teach), %%submit (cell_cards) and ask() with %%ask (ask).
import sys
from pathlib import Path

_tools = Path(__file__).resolve().parent
if str(_tools.parent) not in sys.path:
    sys.path.insert(0, str(_tools.parent))
# Always insert tools/: %run puts this file's folder on sys.path while it runs and
# removes one copy when it finishes, so a membership check here would skip it
# and the path would vanish.
sys.path.insert(0, str(_tools))

_ip = get_ipython()  # noqa: F821 (defined by IPython's %run)
_ip.run_line_magic("load_ext", "teach")
_ip.run_line_magic("load_ext", "cell_cards")
_ip.run_line_magic("load_ext", "ask")
_ip.run_line_magic("matplotlib", "inline")
