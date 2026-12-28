"""Short look: every small light or thin bright line of the newer final that is dimmer in the candidate, over every px that moved by over 1 of 255. The grid is taken off first. A sharp shot where one is kept."""
from base import *
import contextlib, io, sys
L = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-stripes/experiments/quality-fixes-2026-12-18/qf-stripes'); sys.path.insert(0, str(L))
N, C = pic(NEW), pic(CAND); H, W = N.shape[:2]; mv = np.zeros((H, W), np.uint8)
for y in range(0, H, 512): mv[y:y + 512] = (np.abs(np.asarray(N[y:y + 512], np.float32) - C[y:y + 512]).max(2) > 257)
n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(mv, np.ones((9, 9), np.uint8)), connectivity=8); print('px moved by over 1 of 255:', int(mv.sum()), 'in', n - 1, 'patches'); E = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
hat = lambda a: cv2.morphologyEx(cv2.GaussianBlur(a.max(2), (0, 0), .6), cv2.MORPH_TOPHAT, E)
lum = lambda q: (np.asarray(q, np.float32) / 65535) ** 1.1; back = lambda r: np.clip(r, 0, 1) ** (1 / 1.1) * 255; got = []
for i in range(1, n):
    x, y, w, h = (int(q) for q in st[i, :4]); x0, y0, x1, y1 = max(x - 12, 0), max(y - 12, 0), min(x + w + 12, W), min(y + h + 12, H); s = np.s_[y0:y1, x0:x1]
    a, b = (back(T.without(lum(v[s]))) for v in (N, C)); m = (lab[s] == i) & (cv2.dilate(mv[s], np.ones((3, 3), np.uint8)) > 0); p, q = hat(a), hat(b); near = cv2.dilate(q, np.ones((3, 3)))
    c, l, sc, mc = cv2.connectedComponentsWithStats(((p > 10) & (near < .75 * p) & m).astype(np.uint8), connectivity=8)
    for j in range(1, c):
        if sc[j, 4] < 2: continue
        g = np.where(l == j, p, 0); jy, jx = np.unravel_index(g.argmax(), g.shape); got.append((int(jx) + x0, int(jy) + y0, int(sc[j, 4]), round(float(p[jy, jx])), round(float(near[jy, jx])), round(float(a.max(2)[jy, jx] - b.max(2)[jy, jx]))))
got.sort(key=lambda g: g[4] - g[3]); print(len(got), 'places (x, y, px, above the ground in newer, in candidate, whole step down):'); [print(g) for g in got]
if __name__ == '__main__':
    import shots as SH
    S = [SH.Shots(k) for k in ('scarab-1', 'scarab-2', 'scarab-3')]; sh = {}; P = [(g[0], g[1]) for g in got] + [(2821, 4525)]
    for s in S:
        here = [p for p in P if p not in sh and s.holds(p[0] - 44, p[1] + 181, 24)]
        if here:
            with contextlib.redirect_stdout(io.StringIO()): ks = s.sharp([(x - 44, y + 181) for x, y in here])
            for (x, y), k in zip(here, ks):
                if k is not None: v = np.sqrt(np.maximum(s.cut(int(k), x - 44 - 18, y + 181 - 18, 36, 36), 0)); sh[(x, y)] = v / np.quantile(v, .97) * 230
    O_, M1, M2 = T._Read(CH), T._Read(ON), None; tiles = []
    for (x, y), g in zip(P, got + [(0, 0, 0, 0, 0, 0)]):
        on = np.sqrt(np.maximum(np.asarray(M1.cut(x - 44 - 18, y + 181 - 18, 36, 36), np.float32), 0)); on = on / np.quantile(on, .97) * 230
        r = [np.float32(v[y - 18:y + 18, x - 18:x + 18]) / 257 for v in (N, C)] + [on, sh.get((x, y), np.zeros((36, 36, 3)))]
        t = np.hstack([np.pad(np.uint8(np.clip(v, 0, 255)).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for v in r]); cv2.putText(t, f'{x},{y} {g[3]}>{g[4]} newer|cand|second render|shot', (3, 12), 0, .42, (255,) * 3, 1); tiles.append(t)
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 2)
    for k in range(0, len(tiles), 16): cv2.imwrite(str(R / f'out/s1-{k // 16}.png'), np.vstack([np.hstack(tiles[i:i + 2]) for i in range(k, min(k + 16, len(tiles)), 2)])[..., ::-1])
