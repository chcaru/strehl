"""Each doubtful point, at its own px: its rise over the ring round it in newer (grid off), the candidate, the candidate before, the second render; and in the sharp shot and the two shots either side, in units of that shot's own spread in the ring. Placebo: 200 px by lot in the same shots."""
from base import *
import contextlib, io
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-stripes/experiments/quality-fixes-2026-12-18/qf-stripes'); import shots as SH
P = [(2821, 4525), (4117, 5092), (2993, 2866), (3952, 5331), (2961, 2030), (3984, 5134), (2168, 4494), (3166, 5402), (3942, 5321), (3143, 2451), (2780, 5079), (2144, 5302), (4465, 4640), (4485, 3132), (3216, 4960), (2152, 5309), (2813, 4530)]
S = [SH.Shots(k) for k in ('scarab-1', 'scarab-2', 'scarab-3')]; BEF = [p for p in pathlib.Path('G:/strehl-work/qf-stripes/final').glob('*before-specks*.tif')]; print([p.name for p in BEF]); hs = 24
F = [T._Read(f) for f in (NEW, CAND, BEF[0], ON)]; yy, xx = np.mgrid[-hs:hs, -hs:hs]; rr = np.hypot(yy, xx)
def rise(v, dy, dx, own=False):
    m = cv2.GaussianBlur(np.asarray(v, np.float32).max(2), (0, 0), .5); r = np.hypot(yy - dy, xx - dx); c = m[r < 1.6].max(); q = m[(r > 2.8) & (r < 5.5)]; z = c - np.median(q); return float(z / (1.4826 * np.median(np.abs(q - np.median(q))) + 1e-9)) if own else float(z)
lum = lambda q: (np.asarray(q, np.float32) / 65535) ** 1.1; back = lambda r: np.clip(r, 0, 1) ** (1 / 1.1) * 255
rng = np.random.default_rng(3)
for x, y in P:
    v = [np.float32(f.cut(x - hs, y - hs, 2 * hs, 2 * hs)) for f in F[:3]] + [np.sqrt(np.maximum(np.float32(F[3].cut(x - 44 - hs, y + 181 - hs, 2 * hs, 2 * hs)), 0))]
    a, b, c = back(T.without(lum(v[0]))), v[1] / 257, v[2] / 257; m = cv2.GaussianBlur(a.max(2), (0, 0), .5); w = np.where(rr < 3.2, m, 0); dy, dx = (int(q) - hs for q in np.unravel_index(w.argmax(), w.shape))
    o = v[3] * (a.mean() / v[3].mean()); sh = 'no shot'
    for s in S:
        if s.holds(x - 44, y + 181, 30):
            with contextlib.redirect_stdout(io.StringIO()): k = s.sharp([(x - 44, y + 181)])[0]
            if k is None: continue
            z = []; pl = []
            for j in (-2, -1, 0, 1, 2):
                try: q = np.sqrt(np.maximum(s.cut(int(k) + j, x - 44 - hs, y + 181 - hs, 2 * hs, 2 * hs), 0))
                except Exception: z.append(None); continue
                z.append(round(rise(q, dy, dx, True), 1))
                if j == 0: pl = [rise(q, *rng.integers(-16, 17, 2), True) for _ in range(200)]
            sh = f'shots -2..+2: {z}, by lot half under {np.median(pl):.1f}, nine tenths under {np.quantile(pl, .9):.1f}'; break
    print(f'{x + dx},{y + dy}: newer {rise(a, dy, dx):.0f}, candidate {rise(b, dy, dx):.0f}, before {rise(c, dy, dx):.0f}, second render {rise(o, dy, dx):.0f}; {sh}')
