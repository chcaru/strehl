"""peek on real shots: the plants of checks.md, section A, on the two animals it was built on, and one run on any other.

    python experiments/agent-toolbox-build/m1/peek_runs.py plants CUT WHOLE [OUT.png]    names in stacks.json
    python experiments/agent-toolbox-build/m1/peek_runs.py run NAME ...
    python experiments/agent-toolbox-build/m1/peek_runs.py named SCARAB BLACK CYPHOGASTRA DRAGONFLY     round two: section F
    python experiments/agent-toolbox-build/m1/peek_runs.py limbs NAME ...       every limb faded, and every limb darkened

The first three take small copies kept in PEEK_CELLS, a folder, if it is named: then the engine reads each stack once.

BENCH_HOME, BENCH_STORE and BENCH_PROGRAM as always; the shots are read under this PC's lock. The plants are laid into the
small copies that peek works on, cells of 16 pixels, not into the RAW files: light over the ground is brought down to a
share, and fine detail with it, down to the noise. A part is painted out with ground from elsewhere in the same shots.
"""
import copy
import os
import pathlib
import pickle
import sys

import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import peek, photograph, render, shots                       # noqa: E402
P = sys.modules['bench.peek']


def read(name):
    label, folder, turn = P._which(name)
    kept = pathlib.Path(os.environ.get('PEEK_CELLS', 'none')) / f'{name}.pkl'
    if kept.is_file():
        return pickle.loads(kept.read_bytes())
    with render.held(f'peek {label}', need=20):
        s = shots.read(folder, 7, os.environ['BENCH_PROGRAM'], turn=turn)
    if kept.parent.is_dir():
        kept.write_bytes(pickle.dumps(s))
    return s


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


def dimmed(s, f):
    """The light over the ground beside it, and the fine detail over the noise, times `f` [i, j]."""
    t = copied(s)
    away = ~nd.binary_dilation(P.outline(s.detail.max(0), np.median((s.light * s.wb).mean(-1), 0)), np.ones((3, 3)), 6)
    part = nd.gaussian_filter(away.astype(np.float32), 25) + 1e-6
    ground = np.stack([np.stack([nd.gaussian_filter(np.where(away, a[..., c], 0), 25) / part for c in range(3)], -1) for a in s.light])
    t.light = (ground + (s.light - ground) * f[..., None]).astype(np.float32)
    t.detail = np.sqrt(np.maximum(s.detail ** 2 - .32 ** 2, 0) * f ** 2 + np.minimum(s.detail, .32) ** 2).astype(np.float32)
    return t


def along(s, knots, wide):
    """Dimmed along a line of (x, y, share), and `wide` cells to both sides of it."""
    i, j = np.indices(s.detail.shape[1:]).astype(float)
    near, f = np.full(i.shape, np.inf), np.ones(i.shape)
    for (x0, y0, f0), (x1, y1, f1) in zip(knots, knots[1:]):
        t = np.clip(((j - x0) * (x1 - x0) + (i - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        d = np.hypot(j - x0 - t * (x1 - x0), i - y0 - t * (y1 - y0))
        f, near = np.where(d < near, f0 + t * (f1 - f0), f), np.minimum(near, d)
    return dimmed(s, np.where(near < wide, f, 1))


def flipped(s):
    t = copied(s)
    t.light, t.detail, t.burnt = (a[:, :, ::-1].copy() for a in (t.light, t.detail, t.burnt))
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


def told(p, at, before, reach=45):
    """The questions within `reach` cells of a place, that the untouched animal does not raise."""
    near = lambda q: np.hypot(q[1][0] / p.cell - at[0], q[1][1] / p.cell - at[1]) < reach
    return [q[0] for q in p.questions if near(q) and q[0] not in [b[0] for b in before.questions]]


def named(scarab, black, cypho, wings):
    """Section F of checks.md: six parts that fade away, three that are dark and whole, two that touch."""
    G, B, C, D = map(read, (scarab, black, cypho, wings))
    was = {id(s): P.Peek('', s) for s in (G, B, C, D)}
    f = np.ones(D.detail.shape[1:])
    f[235:335, 30:90] = np.clip(np.interp(np.arange(30, 90), (52, 88), (0, 1)), 0, 1)
    foot, hind = [(308, 205), (335, 235), (365, 257), (380, 285), (384, 312)], [(118, 328), (103, 335), (90, 385), (78, 425), (62, 490)]
    fades = [('F1 scarab, right middle foot', G, darkened(G, (350, 215, 396, 320), (1, 0)), (384, 290)),
             ('F2 scarab, left front leg', G, along(G, [(118, 130, 1), (122, 85, .55), (133, 52, .2), (158, 46, 0)], 16), (140, 48)),
             ('F3 scarab, right hind leg', G, along(G, [(310, 285, 1), (321, 350, .75), (300, 440, .45), (265, 500, .2), (235, 545, 0),
                                                        (205, 553, 0)], 20), (250, 510)),
             ('F4 Cyphogastra, left hind leg along its length', C, along(C, [(*q, v) for q, v in zip(hind, (1, 1, .65, .38, 0))], 18), (65, 470)),
             ('F5 black beetle, antenna, last third at the ground', B, along(B, [(150, 100, 1), (135, 80, 1), (122, 38, 0), (118, 0, 0)], 18), (122, 50)),
             ('F6 dragonfly, wing edge as clear glass', D, dimmed(D, f), (55, 285)),
             ('F5b the same antenna, gone within three cells', B, along(B, [(150, 100, 1), (124, 41, 1), (123, 38, 0), (118, 0, 0)], 18), (122, 40))]
    for name, s, t, at in fades:
        q = told(P.Peek('', t), at, was[id(s)])
        print(f'{name}:', f'FOUND: {q[0]}' if q else 'missed', flush=True)
    dark = [('F7 scarab, right middle leg whole, light x 0.4', G, along(G, [(*q, .4) for q in foot], 18), (380, 300)),
            ('F7 the same x 0.3', G, along(G, [(*q, .3) for q in foot], 18), (380, 300)),
            ('F7 Cyphogastra, left hind leg whole x 0.4', C, along(C, [(*q, .4) for q in hind], 18), (62, 480))]
    for name, s, t, at in dark:
        q = told(P.Peek('', t), at, was[id(s)], 999)
        print(f'{name}:', f'ASKS: {q}' if q else 'silent', flush=True)
    bare = gone(C, [(235, 60, 285, 122)], (300, 520, 80, 60))
    for name, s in (('F8 Cyphogastra, the right antenna curls back to the head', C), ('F8 its mirror', flipped(C)),
                    ('F8 the antenna painted out: must ask', bare), ('F8 its mirror: must ask', flipped(bare))):
        print(f'{name}:', [q for q, _ in P.Peek('', s).questions], flush=True)


def limbs(name):
    """Every limb of one animal: fading from its root, from half way, evenly dark, painted out. What is asked about it."""
    s = read(name)
    m, before = P.outline(s.detail.max(0), np.median((s.light * s.wb).mean(-1), 0)), P.Peek('', s)
    for k, part in enumerate(P._limbs(m)[0]):
        if part['cut'] or part['meets']:
            continue
        far, (ii, jj) = part['far'], nd.distance_transform_edt(part['far'] < 0, return_distances=False, return_indices=True)
        away = nd.distance_transform_edt(part['far'] < 0)
        t = far[ii, jj] / far.max()
        y, x = part['end']
        for how, f in (('fades from its root', 1 - t), ('fades from half way', np.clip(2 - 2 * t, 0, 1)), ('outer half gone', (t <= .5) * 1.), ('dark x 0.5', .5 + 0 * t), ('dark x 0.3', .3 + 0 * t)):
            p = P.Peek('', dimmed(s, np.where((far >= 0) | ~m & (away < 30), f, 1)))
            # Of a half that is gone the question lies at the stump, not where the tip was.
            q = [q for q, _ in p.questions if 'partner' in q] if 'gone' in how else told(p, (x, y), before, 60)
            print(f'{name}, limb ending at {x}, {y}, {how}:', q[0] if q else 'silent', flush=True)
        t, z, open_ground = copied(s), (far >= 0) | ~m & (away <= 6), np.argwhere(~nd.binary_dilation(m, np.ones((3, 3)), 6))
        from_ = open_ground[np.random.default_rng(1).integers(0, len(open_ground), z.sum())]
        for a, b in ((t.light, s.light), (t.detail, s.detail)):
            a[:, z] = b[:, from_[:, 0], from_[:, 1]]
        q = [q for q, _ in P.Peek('', t).questions if 'partner' in q]
        print(f'{name}, limb ending at {x}, {y}, painted out:', q[0] if q else 'silent', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'plants':
        plants(*sys.argv[2:])
    elif sys.argv[1] == 'named':
        named(*sys.argv[2:])
    elif sys.argv[1] == 'limbs':
        for name in sys.argv[2:]:
            limbs(name)
    else:
        for name in sys.argv[2:]:
            print(P.Peek(name, read(name)), '\n', flush=True)
