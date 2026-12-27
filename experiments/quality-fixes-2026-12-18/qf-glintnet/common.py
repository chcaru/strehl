"""What the scripts of this lane share: the kept windows, the hunt's measure of the net, and a cut-out of a window that the bench's numpy merge takes.

The measure is the second hunt's (../qf-hunt2/verify/net.py, `net` and `score`), unchanged: 2 codes each way at 2 stops up, the same phase in two boxes of 8 x 8 px that lie 12 px
apart, less what chance gives (the same with opposite phases). `near` splits it by the distance to light over the long exposure's white (15360 DN) in any plane.
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5) if 'net' in sys.argv[0] else memguard.limit(6)
memguard.limit, _kept = (lambda *a, **k: None), memguard.limit          # net.py sets 2.5 GB of its own on import; this lane's limit stands
import copy
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
HUNT = HERE.parent / 'qf-hunt2'
sys.path[:0] = [str(HUNT / 'verify'), str(HUNT / 'scripts')]
import numpy as np
import cv2
import net                                                                  # noqa: E402  (the hunt's measure)
from bench import Window                                                    # noqa: E402

G = pathlib.Path('G:/strehl-work')
STORE = G / 'tb3-window/store3'
OUT = G / 'qf-glintnet'
KEPT = {'a': '0d51e8906c6fe35784abf9c0', 'b': 'scarab', 'c': '300be2a2eb35247acef07706', 'beetle': 'beetle', 'dragonfly': 'dragonfly'}
WHITE, FULL = 14848., 15360.
MATRIX = np.array(net.mat.MATRIX['scarab'], 'f4').T                         # camera colours to the master's; to look with
LOOK = {'beetle': 'beetle', 'dragonfly': 'dragonfly'}


def opened(name):
    """A kept window with all that was kept round it, upright."""
    w = Window(STORE / KEPT[name], store=OUT / 'store', turn=1).wide
    return w


def linear(a, name='a'):
    return a / WHITE @ np.array(net.mat.MATRIX[LOOK.get(name, 'scarab')], 'f4').T


def nets(light, name='a', T=2, stops=2.):
    """same, opposite, lit: boolean [i, j] over a merge or a plane in DN."""
    return net.score(net.codes(linear(light, name), stops), T)


def said(n, s, o, lit, mask=None):
    if mask is not None:
        s, o, lit = s & mask, o & mask, lit & mask
    a, b, q = int(s.sum()), int(o.sum()), int(lit.sum())
    return '%-34s net %6d px, by chance %6d, so %7.3f %% of %8d lit px' % (n, a, b, 100 * (a - b) / max(q, 1), q)


class Cut:
    """A window over a part of the merge's grid of another: x, y, w, h in quads, lying, from the kept rectangle's corner. The corner must lie on 128 so that every size keeps its
    samples. It answers what the bench's numpy merge (replay.Merge) asks of a window."""

    def __init__(self, w, x, y, wide, high):
        assert x % 128 == 0 and y % 128 == 0, 'the corner of a cut lies on 128 quads'
        self._of, self._at = w, (x, y, wide, high)
        X, Y, _, _ = w.about['rect']
        self.about = w.about | {'rect': [X + x, Y + y, wide, high]}
        self.frames, self.numbers, self.sizes, self.turn, self._size = w.frames, w.numbers, w.sizes, w.turn, w._size
        self._rect = [2 * v for v in self.about['rect']]
        self._place = self._rect
        self.recipe, self.folder = w.recipe, w.folder

    wide = property(lambda self: self)
    shape = Window.shape
    where = Window.where
    _stand = Window._stand

    def _read(self, q):
        x, y, w, h = self._at
        return self._of._read(q)[:, y:y + h, x:x + w].copy()

    @classmethod
    def round(cls, w, x, y, r, margin=256):
        """The cut whose middle holds the upright px x, y with r quads each way, and `margin` more where the window has them."""
        W, H = w._size
        lx, ly = W - 1 - y, x                                               # turn 1: upright x is the file's y, upright y runs against its x
        X, Y, wide, high = w.about['rect']
        qx, qy = lx // 2 - X, ly // 2 - Y
        a, b = (max(v - r - margin, 0) // 128 * 128 for v in (qx, qy))
        return cls(w, a, b, min(qx + r + margin, wide) - a, min(qy + r + margin, high) - b)
