"""The hole in a judge of one shot: a light of ANOTHER depth. The lights whose own level and height fell by over a fifth and that the shot lacks, the largest 24 apart by 12 px: does any of the 131 kept planes hold it as a small light as high as the kept window's own merge does, and which?
Drawn: that plane (camera light, square root) | shot | chosen | trial. In the plane and the merge the height is by the same kernel, in camera light."""
import sys; sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts'); sys.dont_write_bytecode = True
from base import *
from bench import window
w = window('G:/strehl-work/tb3-window/store3/beetle').wide; (x, y, a, b), (W, H) = w._rect, w._size; off = 256; l, t, r, d = off * bool(x), off * bool(y), off * (x + a < W), off * (y + b < H); w._place = [x + l, y + t, a - l - r, b - t - d]
C, T, S = (np.asarray(part(n), np.float32) / k for n, k in (('chosen', 257), ('trial', 257), ('shot', 1))); rows = [r for r in json.load(open(O / 'fell.json')) if r['shot'] < .8 * r['h'] and r['lv_now'] < .8 * r['lv']]; print('fell in height and in its own level, the shot lacks it:', len(rows)); pick = []
for r in sorted(rows, key=lambda r: r['now'] - r['h']):
    if len(pick) < 24 and 20 < r['x'] - X0 < WW - 20 and 20 < r['y'] - Y0 < HH - 20 and all(np.hypot(r['x'] - p['x'], r['y'] - p['y']) > 12 for p in pick): pick.append(r)
M = np.array(w.whole, np.float32); hm = [float(mx(ff(M[r['y'] - Y0 - 14:r['y'] - Y0 + 15, r['x'] - X0 - 14:r['x'] - X0 + 15, r['c']]))[14, 14]) for r in pick]; del M; best = [(0, None, None)] * len(pick)
for k, n in enumerate(w.numbers):
    v = np.array(w.planes[k], np.float32)
    for q, r in enumerate(pick):
        z = v[r['y'] - Y0 - 14:r['y'] - Y0 + 15, r['x'] - X0 - 14:r['x'] - X0 + 15]; h = float(mx(ff(z[..., r['c']]))[14, 14])
        if h > best[q][0]: best[q] = (h, n, z.copy())
tiles = []
for r, m, (h, n, z) in zip(pick, hm, best):
    near = MENDS[r['who']]; e = np.s_[r['y'] - Y0 - 14:r['y'] - Y0 + 15, r['x'] - X0 - 14:r['x'] - X0 + 15]; print((r['x'], r['y'], 'RGB'[r['c']]), 'height', r['h'], '>', r['now'], 'shot', r['shot'], 'level', r['lv'], '>', r['lv_now'], 'shot', r['lv_shot'], '| merge', round(m), 'best plane', n, round(h / max(m, 1e-3), 2), 'mend', near['planes'][0], near['planes'][-1])
    tiles.append(tile([np.sqrt(np.clip(z / max(np.percentile(z, 99.5), 1), 0, 1)) * 255, S[e], C[e], T[e]], f"{r['x']},{r['y']} {'RGB'[r['c']]} {r['h']:.0f}>{r['now']:.0f} pl {n} ({h / max(m, 1e-3):.1f}) mend {near['planes'][0]}-{near['planes'][-1]}", 6))
sheet('depth', tiles, 3)
