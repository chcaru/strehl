"""Item 3: the noise of one frame at 2.5 s and at 10 s, from the exposure test's own frames.

    python light.py T1 T2 T3 OUT.json      T1, T3: the 2.5 s arms; T2: the 10 s arm; capture folders with the same ten planes

Member 1 of every plane's base group, green sites of the Bayer mosaic (no demosaic), DN over black. d13 = T1 - T3 gives twice the 2.5 s
variance; d12 = T2 / 4 - T1 gives the 2.5 s variance plus a sixteenth of the 10 s one. A slow difference (17-site mean) is taken off, so a
small change of light does not count. Bins by the mean level; the median absolute deviation, so a glint or a hot site does not count.
Movement: the same figures with T3 rolled by two sites (a planted slip) must rise.
"""
import importlib.util
import json
import os
import pathlib
import sys

import numpy as np
from scipy.ndimage import uniform_filter

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from groups import groups

os.environ.setdefault('JAV_BASE', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/tmp')
s = importlib.util.spec_from_file_location('look', str(pathlib.Path(__file__).with_name('peek-look.py')))
look = importlib.util.module_from_spec(s)
s.loader.exec_module(look)


def green(raw):
    v = raw.raw_image_visible.copy().astype(np.float32)
    p = raw.raw_colors_visible[:2, :2]
    k = [(y, x) for y in (0, 1) for x in (0, 1) if raw.color_desc[p[y, x]] == ord('G')][0]
    return v[k[0]::2, k[1]::2] - raw.black_level_per_channel[1]


def first(cap, o):
    g = [q for q in groups(cap.name) if q['o'] == o and q['tier'] == 'base'][0]
    return look.opened(cap / ('frame-%06d.ARW.straw' % g['first']), green)


def var(d):
    return (1.4826 * np.median(np.abs(d - np.median(d)))) ** 2


T1, T2, T3 = map(pathlib.Path, sys.argv[1:4])
edges = np.array([-3, 3, 6, 10, 16, 25, 40, 70, 120, 250, 600, 1500])
acc = {k: [[] for _ in edges[1:]] for k in ('v1', 'v12', 'slip', 'level', 'level2', 'n')}
for o in (1, 4, 6, 8):
    a, b, c = first(T1, o), first(T2, o), first(T3, o)
    hp = lambda d: d - uniform_filter(d, 17)      # noqa: E731
    d13, d12, ds = hp(a - c), hp(b / 4 - a), hp(a - np.roll(c, 2, 1))
    m = uniform_filter((a + c) / 2, 9)
    rough = np.sqrt(np.maximum(uniform_filter(((a + c) / 2) ** 2, 9) - m ** 2, 0))
    for i in range(len(edges) - 1):
        k = (m >= edges[i]) & (m < edges[i + 1]) & (rough < 2.5 * np.sqrt(np.maximum(m, 1) * .402 / 2 + 6)) & (b < 14000)
        if k.sum() < 3000:
            continue
        for name, v in (('v1', var(d13[k]) / 2), ('v12', var(d12[k])), ('slip', var(ds[k]) / 2), ('level', np.median(m[k])), ('level2', np.median(uniform_filter(b, 9)[k])), ('n', k.sum())):
            acc[name][i].append(float(v))
rows = []
print('level 2.5 s | level 10 s | ratio | sigma 2.5 s | sigma 10 s | relative noise 2.5 over 10 | shot noise alone | slip control | sites')
for i in range(len(edges) - 1):
    if not acc['n'][i]:
        continue
    q = {k: np.mean(v[i]) for k, v in acc.items()}
    s1, s2 = np.sqrt(q['v1']), np.sqrt(max(q['v12'] - q['v1'], 0) * 16)
    g = (s1 / q['level']) / (s2 / q['level2']) if s2 else np.nan
    rows.append(dict(level=q['level'], level10=q['level2'], sigma=s1, sigma10=s2, gain=g, slip=np.sqrt(q['slip']), sites=sum(acc['n'][i])))
    print('%8.1f %8.1f %6.2f %7.2f %7.2f %6.2f   2.00  %7.2f %9d' % (q['level'], q['level2'], q['level2'] / q['level'], s1, s2, g, np.sqrt(q['slip']), sum(acc['n'][i])))
A = np.array([[r['level'], 1] for r in rows if r['level'] < 600] + [[r['level10'], 1] for r in rows if r['level10'] < 600])
y = np.array([r['sigma'] ** 2 for r in rows if r['level'] < 600] + [r['sigma10'] ** 2 for r in rows if r['level10'] < 600])
print('variance = %.3f x level + %.2f' % tuple(np.linalg.lstsq(A / y[:, None], y / y, rcond=None)[0]))
json.dump(rows, open(sys.argv[4], 'w'), indent=1)
