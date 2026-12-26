"""Folds of the two windows with the haze rule on, and finished crops at the owner's settings.
    python -B finish.py fold <scarab|scarab-long>        one fold on the card, under the lock
    python -B finish.py crops                            today and the mend, one framing: crops/finished-*.png, eye/3x-*.png
Three pictures of a place, all through the owner's Develop file: the chosen master as it is (haze rule, glint ring, strikes; after the merge a glint layer and a sharpening),
then today's fold and the mend's fold put into that master's light. A fold has neither the glint layer nor the sharpening, so the second and the third are to be held against each other; the first says what of today's
faults the later steps hide. (The difference of the folds added to the master is no way: the glint layer has already taken today's faults away there, and they are taken away twice. It drew black rings.)"""
import json
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
G = pathlib.Path('G:/strehl-work/qf-joinblack')
WINDOWS = {'scarab': 'G:/strehl-work/qf-pitfit/judge/store/scarab', 'scarab-long': str(G / 'judge/store/scarab-long')}
CORNER = (3584, 3916)                                                              # of the kept rectangle, upright, master px
PROGRAM = os.environ.setdefault('BENCH_PROGRAM', str(G / 'bin/strehl-m5.exe'))
os.environ.setdefault('BENCH_STORE', str(G / 'store'))
# x, y: the middle, upright; what is there
PLACES = {(4500, 4720): 'black pixels', (4140, 4500): 'black specks in the finished picture of today', (3860, 5318): 'the same', (4100, 4912): 'glints on the skin', (4628, 5200): 'a hair across the rim glint',
          (5100, 5480): 'a pit with a hair, in a broad glint', (4484, 5320): 'pits', (4290, 4640): 'pits'}


def fold(name):
    from bench import render
    import shutil
    out = G / 'folds' / name
    shutil.rmtree(out, ignore_errors=True)
    filled = json.loads((pathlib.Path(WINDOWS[name]) / 'window.json').read_text())['build']
    seen = render.run('fold-' + name, render.START_GB, [PROGRAM, 'window', WINDOWS[name], '--on', 'card', '--out', str(out), '--filled-by', filled,
                                                        '--set', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast'], env=dict(os.environ))
    print(name, 'exit', seen['exit'], 'peak commit', seen['peak_private_gb'])


def light(name):
    about = json.loads((G / 'folds' / name / 'fold.json').read_text())
    w, h = about['size']
    planes = np.fromfile(G / 'folds' / name / 'light-card.f32', '<f4').reshape(-1, h, w)
    out = np.empty((2 * h, 2 * w, 3), np.float32)
    for p, (dx, dy, c) in zip(planes, about['sites']):
        out[dy::2, dx::2, c] = p
    return np.rot90(out)


# The fold's light in the master's units; found by crops(), by means over 16 px.
UNITS = np.array([[18.3, -2.05, -.32], [-2.16, 11.12, -2.68], [-3.46, -8.2, 24.77]]) * 1e-5


def put(light, corner=CORNER, units=UNITS):
    """A function for `look`: the master with `light` in its place, from `corner` on."""
    def fold(p):
        (x, y), (x0, y0) = p.at, corner
        h, w = p.light.shape[:2]
        out = np.array(p.light)
        X, Y = np.clip([x - x0, x + w - x0], 0, light.shape[1]), np.clip([y - y0, y + h - y0], 0, light.shape[0])
        if X[1] > X[0] and Y[1] > Y[0]:
            out[Y[0] + y0 - y:Y[1] + y0 - y, X[0] + x0 - x:X[1] + x0 - x] = np.maximum(light[Y[0]:Y[1], X[0]:X[1]] @ units, 0)
        return out
    return fold


def crops(half=64):
    import cv2
    from bench import look, stack
    S = stack('green-scarab')
    today, mend = light('scarab'), light('scarab-long')
    # The master's units (white balance and colour matrix) against the fold's: means over 16 px, away from the glints; the master is sharpened, so single pixels are not the same.
    x0, y0 = CORNER
    n, k = 300, 16
    inner = today[n:-n, n:-n]
    mean = lambda v: v[:v.shape[0] // k * k, :v.shape[1] // k * k].reshape(v.shape[0] // k, k, v.shape[1] // k, k, 3).mean((1, 3)).reshape(-1, 3)
    a, b = mean(inner), mean(np.asarray(S.light[y0 + n:y0 + n + inner.shape[0], x0 + n:x0 + n + inner.shape[1]], np.float32))
    calm = mean((inner.max(2, keepdims=True) < 4000).repeat(3, 2).astype(np.float32))[:, 0] == 1
    m, *_ = np.linalg.lstsq(a[calm], b[calm], rcond=None)
    print('master against fold: matrix, 1e-5', np.round(m * 1e5, 2).tolist(), 'left over %.3f of the light, %d means' % (np.abs(b[calm] - a[calm] @ m).mean() / b[calm].mean(), calm.sum()))
    old, new = put(today, units=m), put(mend, units=m)
    old.__name__, new.__name__ = 'today_fold', 'mend_fold'
    places = [p for p in PLACES]
    sheet = look([S, old, new], at=places, size=2 * half)
    print(sheet.said, sheet.kinds)
    (HERE.parent / 'crops').mkdir(exist_ok=True)
    (G / 'eye').mkdir(exist_ok=True)
    for (x, y), pair in zip(places, sheet.arrays):
        pair = [np.asarray(v) for v in pair]
        print((x, y), [v.shape for v in pair], [v.dtype for v in pair])
        v = [np.asarray(a, np.uint8) if a.dtype == np.uint8 else (np.asarray(a) / 257).round().astype(np.uint8) for a in pair]
        gap = np.full((v[0].shape[0], 6, 3), 90, np.uint8)
        row = lambda k: np.hstack([q for a in v for q in (a.repeat(k, 0).repeat(k, 1), gap.repeat(k, 0))][:-1])
        for at, k in ((HERE.parent / 'crops' / ('finished-%d-%d.png' % (x, y)), 1), (G / 'eye' / ('3x-%d-%d.png' % (x, y)), 3)):
            cv2.imwrite(str(at), row(k)[..., ::-1])


fold(sys.argv[2]) if sys.argv[1] == 'fold' else crops()
