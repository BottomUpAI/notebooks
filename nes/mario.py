"""Plumbing for the NES notebooks: a random player, recorded sessions, pictures of any frame, and a viewer.

Moved out of notebook 01 so the notebook holds only the lesson. Nothing here needs reading to follow it.
"""
import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
import ipywidgets as widgets
from ipywidgets import IntSlider
from IPython.display import display
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image

import greenstone as gs

AIR, DEPTH, VSPEED, STATE, PAGE = 0x001D, 0x00CE, 0x009F, 0x000E, 0x00B5
DATA = Path(__file__).parent / "data"  # recordings are cached here (git ignores data/)


COMBOS = [  # (buttons, how often)
    (gs.RIGHT, 0.30),
    (gs.RIGHT | gs.A, 0.25),
    (gs.RIGHT | gs.B, 0.10),
    (gs.RIGHT | gs.A | gs.B, 0.10),
    (0, 0.10),
    (gs.LEFT, 0.05),
    (gs.A, 0.10),
]


def random_player(seed, frames):
    """A button for every frame: combinations held for 4 + a geometric number of frames (mean 16)."""
    rng = np.random.default_rng(seed)
    buttons, weights = zip(*COMBOS)
    weights = np.array(weights) / sum(weights)
    track = []
    while len(track) < frames:
        held = buttons[rng.choice(len(buttons), p=weights)]
        track += [held] * (4 + rng.geometric(1 / 17) - 1)
    return np.array(track[:frames], np.uint8)


def died(ram):
    """Each frame: has Mario just died (dying, or fallen below the screen)?"""
    return np.isin(ram[:, STATE], (0x06, 0x0B)) | (ram[:, PAGE] >= 2)


CHECK = 30


def record(seed, frames=18_000):
    # The cache's name says which player and how long, so a changed COMBOS records afresh.
    player = hashlib.sha1(repr(COMBOS).encode()).hexdigest()[:8]
    path = DATA / f"smb1-random-{player}-{seed}-{frames}-every{CHECK}.npz"
    if path.exists():
        z = np.load(path)
        return dict(ram=z["ram"], buttons=z["buttons"], restarts=list(z["restarts"]),
                    checkpoints=list(zip(z["check_frames"], z["check_states"])))
    nes = gs.boot("smb1")
    start = nes.save()
    buttons = random_player(seed, frames)
    rams, restarts, checkpoints = [], [], []
    f = 0
    while f < frames:
        checkpoints.append((f, np.frombuffer(nes.save(), np.uint8)))
        chunk = nes.play(buttons[f : f + CHECK], pictures=False)
        dead = np.flatnonzero(died(chunk))
        if len(dead):
            chunk = chunk[: dead[0] + 1]    # keep the frame he died on
            nes.load(start)
            restarts.append(f + dead[0])
        rams.append(chunk)
        f += len(chunk)
    ram = np.concatenate(rams)
    DATA.mkdir(exist_ok=True)
    frames_, states = zip(*checkpoints)
    np.savez_compressed(path, ram=ram, buttons=buttons, restarts=np.array(restarts, int),
                        check_frames=np.array(frames_), check_states=np.stack(states))
    return dict(ram=ram, buttons=buttons, restarts=restarts, checkpoints=checkpoints)


VIEWER = gs.boot("smb1")  # one console for making pictures again


def picture(session, f):
    """The screen showing frame f's memory. The picture runs one frame behind the memory
    (00's lag exercise), so this is the picture drawn on frame f + 1."""
    cf, state = [c for c in session["checkpoints"] if c[0] <= f][-1]
    VIEWER.load(state.tobytes())
    _, pics = VIEWER.play(session["buttons"][cf : f + 2], pictures=True)
    return pics[-1]


def png(a):
    b = BytesIO(); Image.fromarray(a).save(b, "png"); return b.getvalue()


class Scrubber:
    """Frames of a session: the picture beside graphs, with a line at the current frame.

    panels: (label, values for every frame of the session, flip the axis?, [(y, label) lines to draw]).
    caption(f): the text above the picture."""

    def __init__(self, session, panels, caption):
        self.session, self.panels, self.caption = session, panels, caption
        self.pic = widgets.Image(format="png", layout=widgets.Layout(width="384px"))
        self.graph = widgets.Image(format="png")
        self.text = widgets.HTML()
        self.slider = IntSlider(0, 0, 1, description="frame", continuous_update=True,
                                layout=widgets.Layout(width="500px"))
        self.play = widgets.Play(interval=120, step=1)
        widgets.jslink((self.play, "value"), (self.slider, "value"))
        self.moving = False
        self.slider.observe(lambda c: self.draw(c["new"]), names="value")
        self.box = widgets.VBox([widgets.HBox([self.play, self.slider]), self.text,
                                 widgets.HBox([self.pic, self.graph])])

    def window(self, lo, hi, f=None):
        """Show frames lo..hi-1, starting at f."""
        self.lo, self.hi = lo, hi
        fig = Figure(figsize=(6.5, 1.35 * len(self.panels)), dpi=100)
        axes = fig.subplots(len(self.panels), 1, sharex=True, squeeze=False)[:, 0]
        t = np.arange(lo, hi)
        for ax, (label, values, flip, lines) in zip(axes, self.panels):
            ax.plot(t, values[lo:hi], lw=1)
            ax.set_ylabel(label, fontsize=8)
            if flip:
                ax.invert_yaxis()
            for y, name in lines:
                ax.axhline(y, color="gray", ls="--", lw=0.8)
                ax.annotate(name, (hi, y), fontsize=7, color="gray", va="bottom", ha="right")
            for x in self.session["restarts"]:
                if lo <= x < hi:
                    ax.axvline(x, color="red", lw=0.8)
        axes[-1].set_xlabel("frame   (red: died, started over)", fontsize=8)
        canvas = FigureCanvasAgg(fig)
        fig.tight_layout()
        canvas.draw()
        self.background = np.asarray(canvas.buffer_rgba())[..., :3].copy()
        height = self.background.shape[0]
        self.x_of = lambda frame: int(round(axes[0].transData.transform((frame, 0))[0]))
        self.rows = (int(height - axes[0].get_window_extent().y1), int(height - axes[-1].get_window_extent().y0))
        self.moving = True  # don't draw while the bounds change
        for w in (self.slider, self.play):
            w.max = max(w.max, hi - 1); w.min = min(w.min, lo)  # widen, then narrow, so min never passes max
            w.min = lo; w.max = hi - 1
        self.slider.value = f = lo if f is None else f
        self.moving = False
        self.draw(f)
        return self

    def draw(self, f):
        if self.moving:
            return
        try:
            g = self.background.copy()
            x = self.x_of(f)
            g[self.rows[0] : self.rows[1], max(x - 1, 0) : x + 1] = 0
            self.graph.value = png(g)
            self.pic.value = png(picture(self.session, f).repeat(2, 0).repeat(2, 1))
            self.text.value = f"<code>{self.caption(f)}</code>"
        except BaseException as e:  # errors in a slider's callback are otherwise silent
            self.text.value = f"<code style='color:red'>frame {f}: {type(e).__name__}: {e}</code>"

    def _ipython_display_(self):
        display(self.box)
