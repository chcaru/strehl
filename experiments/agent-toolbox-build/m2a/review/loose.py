"""Are the tools loose? The card's figures again, then three tools on a subject that is not on their cards.

    python -B loose.py MASTERS OUT        (MASTERS: the folder of the masters, read only; OUT: pictures, left | before, right | after)

A tool gets a place with 416 px round it, as the lane's stock.py does, and the whole at an eighth. No graphics card.
"""
import importlib.util
import pathlib
import sys

import cv2
import numpy as np
import psutil
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
from bench import shelf as S                                                                     # noqa: E402

spec = importlib.util.spec_from_file_location('stock', HERE.parent / 'stock.py')
stock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stock)
MASTERS, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def job(tool, subject, x, y, size, **numbers):
    return dict(tool=tool, master=str(MASTERS / subject / 'unset/master.tiff'), x=x, y=y, size=size, numbers=numbers)


def places(subject, n=600):
    """Of the squares of `n`: the brightest that is strongly coloured, and one half ground, half animal. Chosen before a tool runs."""
    a = np.array(stock.upright(str(MASTERS / subject / 'unset/master.tiff'))[::8, ::8], np.float32)
    k = n // 8
    h, w = a.shape[0] // k, a.shape[1] // k
    q = a[:h * k, :w * k].reshape(h, k, w, k, 3).mean((1, 3))
    top, low = q.max(-1), q.min(-1)
    metal = np.where((top - low) / np.maximum(top, 1e-9) > .5, top, 0)
    metal[[0, -1]] = 0
    metal[:, [0, -1]] = 0
    dark = (a[:h * k, :w * k].max(-1) < np.percentile(a.max(-1), 20)).reshape(h, k, w, k).mean((1, 3))
    edge = np.abs(dark - .5) + (top < np.median(top))
    edge[[0, -1]] = 9
    edge[:, [0, -1]] = 9
    at = lambda m: tuple(int(v) * n for v in np.unravel_index(m, top.shape))[::-1]
    return at(metal.argmax()), at(edge.argmin()), float(np.percentile(a.max(-1), 99.5))


print('== the card\'s figures again, on the subject of the card')
for tool, x, y, n, k in (('pure', 2500, 3000, 600, dict(white=.5)), ('pure', 2500, 3000, 600, dict(white=13.44)), ('soft-floor', 350, 3300, 800, {})):
    before, after = stock.run(job(tool, 'dragonfly', x, y, n, **k))
    now = S.did(before, after)
    rows = [r for r in S.cards()[tool].card['ran'] if r['subject'] == 'dragonfly' and r.get('did')]
    print(f'  {tool} {k}: the same words as on the card: {now in [r["did"] for r in rows]}\n    {now}')

print('== a subject that is not on the card')
(mx, my), (ex, ey), white = places('green-scarab')
(dx, dy), (fx, fy), _ = places('dragonfly')
for name, j in {'pure on the green scarab, its brightest coloured square': job('pure', 'green-scarab', mx, my, 600, white=white),
                'soft-floor on the green scarab, half ground': job('soft-floor', 'green-scarab', ex, ey, 600),
                'split as a lift on the dragonfly, its brightest coloured square': job('split', 'dragonfly', dx, dy, 600),
                'split as a lift on the dragonfly, half ground': job('split', 'dragonfly', fx, fy, 600)}.items():
    before, after = stock.run(j)
    print(f"  {name} ({j['x']}, {j['y']}, {j['numbers']}): {S.did(before, after)}")
    if j['tool'] == 'soft-floor':
        exact = (after == 0).all(-1)
        lit = before.max(-1) > np.percentile(before.max(-1), 80)
        print(f'    exact black {100 * exact.mean():.1f} %; light of the brightest fifth kept: {after[lit].sum() / before[lit].sum():.3f}')
    if j['tool'] == 'split':
        t = S.use('split', quiet=True)
        level, shapes, grain = t(before)
        print(f'    level x shapes x grain is the light again, largest error {np.abs(t.join(level, shapes, grain) - before).max():.2e}')
    if j['tool'] == 'pure':
        a, b = (v / np.maximum(v.max(-1, keepdims=True), 1e-9) for v in (before, after))
        print(f'    hue kept, largest change of a ratio {np.abs(a - b)[before.max(-1) > 1e-4].max():.2e}')
    stock.pair(before, after, OUT / (name.split(',')[0].replace(' ', '-') + f"-{j['y']}.png"), 1.)
print(f'peak working set {psutil.Process().memory_info().peak_wset / 2 ** 30:.2f} GB')
