"""peek on real shots: the plants of checks.md, section A, on the two animals it was built on, and one run on any other.

    python experiments/agent-toolbox-build/m1/peek_runs.py plants CUT WHOLE [OUT.png]    names in stacks.json
    python experiments/agent-toolbox-build/m1/peek_runs.py run NAME ...

BENCH_HOME, BENCH_STORE and BENCH_PROGRAM as always; the shots are read under this PC's lock. The plants are laid into the
small copies that peek works on, cells of 16 pixels, not into the RAW files: light over the ground is brought down to a
share, and fine detail with it, down to the noise. A part is painted out with ground from elsewhere in the same shots.
"""
import copy
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import peek, photograph, render, shots                       # noqa: E402
P = sys.modules['bench.peek']


def read(name):
    label, folder, turn = P._which(name)
    with render.held(f'peek {label}', need=20):
        return shots.read(folder, 7, os.environ['BENCH_PROGRAM'], turn=turn)


def copied(s):
    t = copy.copy(s)
    t.light, t.detail, t.burnt = s.light.copy(), s.detail.copy(), s.burnt.copy()
    return t


def darkened(s, box, f):
    t, (x0, y0, x1, y1) = copied(s), box
    if isinstance(f, tuple):                                    # from f[0] at the top of the box to f[1] at its foot
        f = np.linspace(*f, y1 - y0)[:, None]
    m = P.outline(s.detail.max(0), np.median((s.light * s.wb).mean(-1), 0))
    ground = np.median(s.light[:, ~m], 1)[:, None, None]
    at = np.s_[:, y0:y1, x0:x1]
    t.light[at] = ground + (s.light[at] - ground) * (f if np.isscalar(f) else f[..., None])
    t.detail[at] = np.sqrt(np.maximum(s.detail[at] ** 2 - .32 ** 2, 0) * f ** 2 + np.minimum(s.detail[at], .32) ** 2)
    return t


def gone(s, boxes, ground):
    t, (gx, gy, gw, gh) = copied(s), ground
    for x0, y0, x1, y1 in boxes:
        i, j = np.mgrid[y0:y1, x0:x1]
        for a, b in ((t.light, s.light), (t.detail, s.detail), (t.burnt, s.burnt)):
            a[:, y0:y1, x0:x1] = b[:, gy + i % gh, gx + j % gw]
    return t


def cropped(s, cells):
    t = copied(s)
    t.light, t.detail, t.burnt = (a[:, :, cells:] for a in (t.light, t.detail, t.burnt))
    t.size = (t.light.shape[2] * s.cell, s.size[1])
    return t


def plants(cut, whole, out=None):
    B, G = read(cut), read(whole)
    foot, tip, antenna = (350, 215, 396, 320), (105, 30, 140, 95), (245, 0, 300, 100)
    cases = [(f'{cut}, as it is', B), (f'{whole}, as it is', G), (f'{whole}, cropped at the left', cropped(G, 30)),
             *((f'{whole}, right middle foot at {f}', darkened(G, foot, f)) for f in (.3, .12, .06, .03)),
             *((f'{whole}, left front leg at {f}', darkened(G, tip, f)) for f in (.3, .12, .06, .03)),
             (f'{whole}, right middle foot fading to nothing', darkened(G, foot, (1, 0))),
             (f'{whole}, left front leg fading to nothing', darkened(G, (105, 30, 142, 125), (0, 1))),
             (f'{whole}, right hind leg fading to nothing', darkened(G, (325, 300, 396, 540), (1, 0))),
             (f'{cut}, right antenna painted out', gone(B, [antenna], (170, 5, 65, 80))),
             (f'{whole}, left front leg painted out', gone(G, [(110, 30, 142, 125), (110, 125, 133, 132)], (10, 10, 80, 80))),
             (f'{whole}, right middle leg painted out', gone(G, [(345, 200, 396, 330), (350, 0, 396, 200)], (10, 10, 80, 80))),
             (f'{whole}, bare ground alone', gone(G, [(0, 0, 396, 594)], (5, 480, 80, 110)))]
    pictures = []
    for name, s in cases:
        p = P.Peek(name, s)
        pictures.append(p.picture)
        print(p, '\n', flush=True)
    if out:
        import cv2
        h = max(a.shape[0] for a in pictures)
        row = np.hstack([np.pad(a[::2, ::2], ((0, (h - a.shape[0]) // 2), (0, 8), (0, 0))) for a in pictures])
        cv2.imencode('.png', row[..., ::-1])[1].tofile(out)


if __name__ == '__main__':
    if sys.argv[1] == 'plants':
        plants(*sys.argv[2:])
    else:
        for name in sys.argv[2:]:
            print(P.Peek(name, read(name)), '\n', flush=True)
