"""Point 5: finished cure and finished mix against the single sharp shot through the same finish, at the cells that the mask touches; full size and the two export sizes. And new faults."""
from fin import *
from see import shot, P
def small(c, k):
    v = c.astype(np.float32) / 65535; v = np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); v = cv2.resize(v, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); return (curve(v) * 255).astype(np.float32)
for name in NAMES:
    w = inner(name); x0, y0 = w.where(0, 0); h, wd = w.shape; mk = np.load(R / f'out/mask-{name}.npy'); cv = cut(MASTER['cure'], y0, x0, h, wd); mx = np.load(R / f'out/mix-{name}.npy'); d = P[name]; rows, seen = [], []
    ok = (d['best'] > .5) & (d['alike'] > .85); by = {}
    for k in np.flatnonzero(ok):
        X, Y = int(d['X'][k]), int(d['Y'][k]); q = mk[Y - y0 - 20:Y - y0 + 20, X - x0 - 20:X - x0 + 20]
        if q.size == 1600 and q.mean() > .02: by.setdefault(int(d['pair'][k]), []).append((X, Y))
    for k, some in by.items():
        S = shot(name, w, k)
        for X, Y in some:
            a = [owner(v, x0, y0, X - 48, Y - 48, 96, 96) for v in (S, cv, mx)]; m = mk[Y - y0 - 48:Y - y0 + 48, X - x0 - 48:X - x0 + 48]; row = [X, Y, k]
            for f in (1, 2546 / 9143, 2400 / 9143):
                t = [small(v, f) if f != 1 else v.astype(np.float32) / 257 for v in a]; mm = cv2.resize((m > .5).astype(np.float32), t[0].shape[1::-1], interpolation=cv2.INTER_AREA) > .5
                if mm.sum() < 4: row += [np.nan] * 2; continue
                row += [float(np.sqrt(((t[i] - t[0])[mm] ** 2).mean())) for i in (1, 2)]
            L = [v.astype(np.float32).mean(-1) / 257 for v in a]; bl = lambda v: blur(v, 1.); mm = m > .5; row += [float(((bl(L[i]) < bl(L[0]) - 25) & mm).sum()) for i in (1, 2)] + [float(((bl(L[i]) > bl(L[0]) + 25) & mm).sum()) for i in (1, 2)] + [float((a[i][mm].min(-1) > 60000).mean()) for i in range(3)]; rows.append(row)
    r = np.array(rows); np.save(R / f'out/fin-cells-{name}.npy', r); med = lambda j: np.nanmedian(r[:, j]); print(f'## {name}: {len(r)} cells, {len(by)} planes')
    for t, j in (('full size', 3), ('2546', 5), ('2400', 7)): print(f'  {t}: codes off the shot, root mean square, middle of cells: cure {med(j):.1f} mix {med(j + 1):.1f}; mix nearer in {int((r[:, j + 1] < r[:, j]).sum())}, farther in {int((r[:, j + 1] > r[:, j]).sum())}')
    print(f'  px darker than the shot by over 25: cure {r[:, 9].sum():.0f} mix {r[:, 10].sum():.0f}; lighter: cure {r[:, 11].sum():.0f} mix {r[:, 12].sum():.0f}; near white, share: shot {r[:, 13].mean():.2%} cure {r[:, 14].mean():.2%} mix {r[:, 15].mean():.2%}')
    g = r[:, 4] / r[:, 3]; o = np.argsort(-g)[:5]; print('  worst against the cure:', [(int(r[i, 0]), int(r[i, 1]), int(r[i, 2]), round(r[i, 3], 1), round(r[i, 4], 1)) for i in o])
    dark = np.argsort(-(r[:, 10] - r[:, 9]))[:4]; print('  most new dark:', [(int(r[i, 0]), int(r[i, 1]), int(r[i, 9]), int(r[i, 10])) for i in dark])
c, s = picture('cure'), picture('stand'); at = []
for y in range(0, len(c), 512):
    a, b = c[y:y + 512].max(-1) == 0, s[y:y + 512].max(-1) == 0; q = np.argwhere(a ^ b); at += [(int(j + FRAME[0]), int(i + y + FRAME[1]), bool(b[i, j])) for i, j in q]
q = np.array(at); print('px black in one alone:', len(q), 'round', np.median(q[:, :2], 0), q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max())
