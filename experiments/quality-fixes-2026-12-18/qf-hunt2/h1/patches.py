"""The hand fills of the chosen beetle: how many lie there as cut-out pieces of a wrong colour?
    python -B patches.py
The fill mask of the finishing agent (read only) in its four fields of loose grains. For each filled piece of 12 px or more: the step in OKLab (L x 100, a, b)
across its outline, middle over the outline px, as chosen. Control: the same outline laid at 8 places of the same field where nothing is filled.
A piece is seen as cut out if its step is over the control's 95th part in a hundred. And: how far its colour lies from that of the skin 3 to 8 px round it."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *

FIELDS = {'right edge': [(5790, 4850), (6030, 4850), (6030, 5000), (6005, 5160), (5790, 5160)], 'right flank': [(5330, 4900), (5800, 4900), (5820, 5950), (5330, 5950)],
          'low right': [(4230, 7900), (4640, 7900), (4640, 8650), (4300, 8650)], 'left flank': [(600, 4850), (1100, 4850), (1100, 5500), (560, 5500)]}

if __name__ == '__main__':
    mat.guard(1.6)
    for which in ('ring', 'hits', 'both'):
        f = pathlib.Path(f'G:/strehl-work/agent-develop-sternocera/m/{which}/fill.png')
        fill = cv2.imread(str(f), 0)
        c = mat.final('beetle', 5330, 4900, 490, 1050).astype('f4') / 65535
        c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055)**2.4)
        m = mat.linear('beetle', 5330, 4900, 490, 1050)
        q = fill[4900:5950, 5330:5820] > 0
        a, b = np.log2(light(c) + 1e-4), np.log2(light(m) * .165 + 1e-4)
        a, b = a - cv2.GaussianBlur(a, (0, 0), 6), b - cv2.GaussianBlur(b, (0, 0), 6)
        print(which, fill.shape, 'share filled %.3f; likeness of chosen and merge in the fill %.2f, outside %.2f' % (q.mean(), np.corrcoef(a[q], b[q])[0, 1], np.corrcoef(a[~q], b[~q])[0, 1]), flush=True)
    which = sys.argv[1] if len(sys.argv) > 1 else 'ring'
    fill = (cv2.imread(f'G:/strehl-work/agent-develop-sternocera/m/{which}/fill.png', 0) > 0).astype(np.uint8)
    rng = np.random.default_rng(1)
    rows = []
    for name, p in FIELDS.items():
        p = np.array(p)
        (x0, y0), (x1, y1) = p.min(0) - 20, p.max(0) + 20
        v = lab(DEC[mat.final('beetle', x0, y0, x1 - x0, y1 - y0) >> 8])
        v[..., 0] *= 100
        q = fill[y0:y1, x0:x1]
        inside = cv2.fillPoly(np.zeros_like(q), [p.astype(np.int32) - [x0, y0]], 1)
        n, tag, st, _ = cv2.connectedComponentsWithStats(q * inside, connectivity=8)
        H, W = q.shape

        def step(M, y, x):
            """middle step across the outline of the mask M laid at y, x; its colour against the skin round it"""
            h, w = M.shape
            u = v[y:y + h, x:x + w]
            e = cv2.erode(M, np.ones((3, 3), np.uint8))
            i, j = np.nonzero(M - e)
            d = []
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                k = M[i + di, j + dj] == 0
                d.append(np.linalg.norm(u[i[k], j[k]] - u[i[k] + di, j[k] + dj], axis=1))
            r = (cv2.dilate(M, np.ones((17, 17), np.uint8)) - cv2.dilate(M, np.ones((7, 7), np.uint8))) > 0
            return np.median(np.concatenate(d)), np.hypot(*(np.median(u[M > 0], 0) - np.median(u[r], 0))[1:]), u[M > 0][:, 0].max()
        for k in range(1, n):
            a, b, w, h, size = st[k]
            if size < 12 or a < 12 or b < 12 or a + w > W - 12 or b + h > H - 12:
                continue
            M = np.pad((tag[b:b + h, a:a + w] == k).astype(np.uint8), 10)
            real = step(M, b - 10, a - 10)
            ctl = []
            for _ in range(60):
                y, x = rng.integers(0, H - M.shape[0]), rng.integers(0, W - M.shape[1])
                if inside[y:y + M.shape[0], x:x + M.shape[1]].all() and not (q[y:y + M.shape[0], x:x + M.shape[1]] & cv2.dilate(M, np.ones((5, 5), np.uint8))).any():
                    ctl.append(step(M, y, x))
                    if len(ctl) == 8:
                        break
            rows.append((list(FIELDS).index(name), a + x0 + w // 2, b + y0 + h // 2, size, *real, *(np.median(ctl, 0) if ctl else (np.nan,) * 3), *(np.max(ctl, 0)[:1] if ctl else (np.nan,))))
        r = np.array([z for z in rows if z[0] == list(FIELDS).index(name)])
        print('%-12s pieces %4d, px %6d of %6d; step across the outline %.1f, control %.1f; colour off the skin round it %.1f, control %.1f' % (name, len(r), r[:, 3].sum(), inside.sum(), np.nanmedian(r[:, 4]), np.nanmedian(r[:, 7]), np.nanmedian(r[:, 5]), np.nanmedian(r[:, 8])))
    r = np.array(rows)
    lim, off = np.nanquantile(r[:, 7], .95), np.nanquantile(r[:, 8], .95)
    bad = (r[:, 4] > lim) & (r[:, 5] > off) & (r[:, 6] > 35)
    print('cut out and of another colour (over the control\'s 95 %%: step %.1f, colour %.1f; and light enough to see): %d of %d pieces, %d px; by the same limits the control %d' % (lim, off, bad.sum(), len(r), r[bad, 3].sum(), ((r[:, 7] > lim) & (r[:, 8] > off)).sum()))
    b = r[bad][np.argsort(-(r[bad][:, 5] * np.sqrt(r[bad][:, 3])))]
    np.save(OUT / 'whole-beetle-patch.npy', np.c_[b[:, 5], b[:, 1:4], b[:, 4]])
    for z in b[:24]:
        print('%d,%d  %d px, step %.1f, colour off %.1f, light %.0f' % (z[1], z[2], z[3], z[4], z[5], z[6]))
