"""Specks (up to 5 px) of the newer final that go in the candidate, and the other way, inside the changed px; where a shot is kept, does it have them? Draws the lost ones 8 times as large."""
from base import *
sys.path.insert(0, str(R / 'probes')); import contextlib, io
L = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-stripes/experiments/quality-fixes-2026-12-18/qf-stripes'); sys.path.insert(0, str(L)); import shots as SH
f = np.asarray(np.load(R / 'out/changed.npy', mmap_mode='r')); N, C = pic(NEW), pic(CAND); n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(f, np.ones((5, 5), np.uint8)), connectivity=8); W = [SH.Shots(k) for k in ('scarab-1', 'scarab-2', 'scarab-3')]; K = np.ones((7, 7), np.uint8); hat = lambda v: cv2.morphologyEx(cv2.GaussianBlur(v.max(2), (0, 0), .7), cv2.MORPH_TOPHAT, K); tot = {'lost': 0, 'new': 0}; tiles = []
for i in range(1, n):
    x, y, w, h = (int(q) for q in st[i, :4]); s = np.s_[y - 8:y + h + 8, x - 8:x + w + 8]; a, b = (np.float32(v[s]) / 257 for v in (N, C)); m = f[s] > 0; ta, tb = hat(a), hat(b)
    for l, p, q in (('lost', ta, tb), ('new', tb, ta)):
        c, lb, sc, mc = cv2.connectedComponentsWithStats(((p > 22) & (cv2.dilate(q, np.ones((3, 3))) < .5 * p) & m).astype(np.uint8), connectivity=8)
        for j in range(1, c):
            if sc[j, 4] < 2: continue
            tot[l] += 1; X, Y = int(mc[j][0] + x - 8), int(mc[j][1] + y - 8); g = lb == j; S = None; ts = None
            for z in ():
                if z.holds(X - 44, Y + 181, 30):
                    with contextlib.redirect_stdout(io.StringIO()): k = z.sharp([(X - 44, Y + 181)])[0]
                    if k is not None: S = np.sqrt(np.maximum(z.cut(int(k), X - 44 - 20, Y + 181 - 20, 40, 40), 0)); S = S / np.quantile(S, .97) * 230; t = hat(S); ts = float(t[17:24, 17:24].max()); break
            print(l, X, Y, 'px', int(sc[j, 4]), 'above its surround', round(float(p[g].max())), '->', round(float(q[g].max())), 'in the shot', None if ts is None else round(ts), flush=True)
            if l == 'lost' or 1: r = [np.float32(v[Y - 20:Y + 20, X - 20:X + 20]) / 257 for v in (N, C)] + [S if S is not None else np.zeros((40, 40, 3))]; t = np.hstack([np.pad(np.uint8(np.clip(v, 0, 255)).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for v in r]); cv2.putText(t, f'{l} {X},{Y} newer|candidate|shot', (3, 12), 0, .4, (255,) * 3, 1); tiles.append(t)
print(tot); tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 3); cv2.imwrite(str(R / 'out/specks.png'), np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, min(len(tiles), 24), 3)])[..., ::-1])
