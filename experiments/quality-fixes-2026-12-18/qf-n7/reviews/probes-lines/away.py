"""The planes at the 19 places of line 3e, reckoned by my own few lines from the kept windows. The larger box of 68 px is so wide that it can hear the middle of the square, so it is also asked by its half that looks AWAY from the middle.   python -B away.py DEPTH.json"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import contextlib
import io
import json
import cv2
import numpy as np
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-lines-E-read\scripts')
import bench

SQUARES = {0: (2828, 2663), 1: (2673, 1709), 2: (3888, 5054), 3: (4442, 5367), 4: (2199, 3045), 5: (2298, 2374), 7: (2405, 3117), 9: (2640, 1850), 10: (2092, 3547), 11: (4415, 4219)}
WINDOW = {0: 'two', 1: 'two', 2: 'one', 3: 'one', 4: 'two', 5: 'two', 7: 'two', 9: 'two', 10: 'two', 11: 'one'}
STORE = {'one': 'scarab', 'two': '300be2a2eb35247acef07706'}
some = [p for p in json.load(open(sys.argv[1])) if p[0] == 'named']
fine = lambda v: cv2.GaussianBlur(v, (0, 0), .5) - cv2.GaussianBlur(v, (0, 0), 1.)
R, i = 34, None
yy, xx = np.mgrid[-R:R, -R:R] + .5
rows = {}
for name in ('one', 'two'):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        w = bench.window('G:/strehl-work/tb3-window/store3/' + STORE[name]).wide
    x0, y0 = w.where(0, 0)
    mine = [(n, p) for n, p in enumerate(some) if WINDOW[p[1]] == name]
    masks = {}
    for n, p in mine:
        cx, cy = SQUARES[p[1]][0] - 44, SQUARES[p[1]][1] + 181
        ux, uy = p[2] - cx, p[3] - cy
        r = np.hypot(ux, uy)
        masks[n] = {'20': (abs(xx) < 10) & (abs(yy) < 10), '40': (abs(xx) < 20) & (abs(yy) < 20), '68': np.ones_like(xx, bool), 'away': (xx * ux + yy * uy) / max(r, 1) > 0, 'r': r}
        rows[n] = {q: [] for q in ('20', '40', '68', 'away')}
    for k in range(len(w.numbers)):
        light = w.planes[k]
        for n, p in mine:
            a, b = p[3] - y0, p[2] - x0
            v = np.array(light[a - R - 6:a + R + 6, b - R - 6:b + R + 6, 1], np.float32)
            f = fine(np.sqrt(np.maximum(v, 0) + 4.5))[6:-6, 6:-6] ** 2
            for q in rows[n]:
                rows[n][q].append(float(f[masks[n][q]].sum()))
    numbers = list(w.numbers)
    for n, p in mine:
        out = []
        for q in ('20', '40', '68', 'away'):
            h = np.array(rows[n][q]); m = np.array([np.median(h[max(k - 1, 0):k + 2]) for k in range(len(h))])
            own = m[[abs(v - p[7]) <= 8 for v in numbers]].max()
            out.append((numbers[int(m.argmax())], round(float(own / m.max()), 2), round(float(m.max() / np.median(m)), 1)))
        rows[n] = (p, round(float(masks[n]['r'])), out)
print('square, px from its middle, map, own pair | box: plane, share of its best that the own depth has, times over the median')
for n in sorted(rows):
    p, r, out = rows[n]
    print(p[1], r, p[4], p[7], '|', ' | '.join(f'{q}: {v[0]} {v[1]} {v[2]}' for q, v in zip(('20', '40', '68', 'away'), out)), '| record', p[5], p[6])
for q, name in enumerate(('20', '40', '68', 'away')):
    print(name, 'names the own depth, within 8 planes, at', sum(abs(rows[n][2][q][0] - rows[n][0][7]) <= 8 for n in rows), 'of 19')
