"""Truer? The finished files themselves (chosen, the cure through the same finish, the trial) against the single sharp shot through A2, at the touched cells of the three windows. Also violet or red px there: does the shot have them?"""
from fin8 import *
from see import shot, P
import shutil
for k in ('alpha', 'wide-90'):
    if not (R / f'out/{k}.npy').exists(): shutil.copyfile(R / f'out/{k}-new.npy', R / f'out/{k}.npy')
mm = np.load(R / 'out/mask-file.npy', mmap_mode='r'); V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('chosen', 'same', 'new')}
def ab(v): return cv2.GaussianBlur(cv2.cvtColor(v.astype(np.float32) / 65535, cv2.COLOR_RGB2LAB), (0, 0), 1.2)
def band(v): g = v.astype(np.float32)[..., 1] / 257; return cv2.GaussianBlur(g, (0, 0), .8) - cv2.GaussianBlur(g, (0, 0), 3.)
def red(v): i = (v / 257).round().astype(np.int16); o = np.maximum(np.maximum(i[..., 0], i[..., 2]) - i[..., 1], 0).astype(np.uint8); return (o > 40) & (o.astype(int) > cv2.medianBlur(o, 7).astype(int) + 40), i[..., 2] > i[..., 1] + 25
allr = []
for name in NAMES:
    w = inner(name); (x0, y0), (h, wd) = w.where(0, 0), w.shape; d = P[name]; by, rows = {}, []; cnt = np.zeros((5, 3), int)
    for k in np.flatnonzero((d['best'] > .5) & (d['alike'] > .85)):
        X, Y = int(d['X'][k]), int(d['Y'][k])
        if min(X - x0, Y - y0, x0 + wd - X, y0 + h - Y) > 90 and (np.asarray(mm[Y - 181 - 20:Y - 181 + 20, X + 44 - 20:X + 44 + 20]) > 0).mean() > .02: by.setdefault(int(d['pair'][k]), []).append((X, Y))
    for k, some in by.items():
        S = shot(name, w, k)
        for X, Y in some:
            s = np.s_[Y - 181 - 48:Y - 181 + 48, X + 44 - 48:X + 44 + 48]; a = {'S': owner(S, x0, y0, X - 48, Y - 48, 96, 96, 'new')} | {n: np.asarray(v[s]) for n, v in V.items()}; m = (np.asarray(mm[s]) >= 128); m[:28] = m[-28:] = False; m[:, :28] = m[:, -28:] = False
            if not m.any(): continue
            r = [X, Y, k, int(m.sum())]
            for n in V: r.append(float(np.sqrt((((a[n].astype(np.float32) - a['S']) / 257)[m] ** 2).mean())))
            b = {n: band(v) for n, v in a.items()}
            for n in V: r.append(float((b[n][m] * b['S'][m]).sum() / np.sqrt((b[n][m] ** 2).sum() * (b['S'][m] ** 2).sum())))
            rows.append(r)
            for i, n in enumerate(('S', 'chosen', 'same', 'new')): q, bl = red(a[n]); cnt[i, 0] += (q & m).sum(); cnt[i, 1] += (q & bl & m).sum(); near = cv2.dilate(red(a['S'])[0].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; cnt[i, 2] += (q & m & near).sum()
    r = np.array(rows); allr.append(r); md = np.median(r, 0)
    print(f'## {name}: {len(r)} cells; codes off the shot, middle: chosen {md[4]:.1f}, cure {md[5]:.1f}, trial {md[6]:.1f}; trial nearer than the cure at {(r[:, 6] < r[:, 5]).sum()}, than the chosen at {(r[:, 6] < r[:, 4]).sum()} | likeness of the drawing to the shot, middle: {md[7]:.3f} {md[8]:.3f} {md[9]:.3f}; trial over cure at {(r[:, 9] > r[:, 8]).sum()}, over chosen at {(r[:, 9] > r[:, 7]).sum()}')
    print('   violet or red px in these cells (all, violet, within 2 px of one in the shot): shot', *cnt[0], '| chosen', *cnt[1], '| cure', *cnt[2], '| trial', *cnt[3]); print('   farther than the cure:', [(int(v[0]), int(v[1]), int(v[2]), round(v[5], 1), round(v[6], 1)) for v in r if v[6] > r[0, 0] * 0 + v[5]], flush=True)
