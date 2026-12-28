"""The doubtful places of s1 from near, twelve times as large; rises are the point's own height over the ring round it."""
from base import *
import contextlib, io
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-stripes/experiments/quality-fixes-2026-12-18/qf-stripes'); import shots as SH
P = [(3220, 4947), (2550, 4635), (1773, 2443), (2536, 4318), (4466, 3149), (3698, 2403), (2650, 2615), (2623, 2782), (2976, 2843), (2987, 2849), (2842, 4525), (2823, 4531), (3166, 5402), (3403, 5546), (3150, 5408), (2163, 4502), (3968, 5161), (4237, 4042), (2785, 5075), (1960, 4181), (2412, 4326), (3389, 5520)]
P = (P + [(2623, 2782)])[6:11] + [(2623, 2786)]; S = [SH.Shots(k) for k in ('scarab-1', 'scarab-2', 'scarab-3')]; F = [pic(NEW), pic(CAND)]; B = 'G:/strehl-work/qf-stripes/final/green-scarab-a2-no-grid-CANDIDATE-before-specks.tif'
on = T._Read(ON); T_ = []; hs = 12
def rise(v):
    m = np.asarray(v, np.float32).max(2); c = m[hs - 2:hs + 3, hs - 2:hs + 3].max(); yy, xx = np.mgrid[-hs:hs, -hs:hs]; r = np.hypot(yy, xx); return round(float(c - np.median(m[(r > 4) & (r < 7)])))
for x, y in P:
    r = [np.float32(v[y - hs:y + hs, x - hs:x + hs]) / 257 for v in F]; o = np.sqrt(np.maximum(np.float32(on.cut(x - 44 - hs, y + 181 - hs, 2 * hs, 2 * hs)), 0)); sh = None
    for s in S:
        if s.holds(x - 44, y + 181, 24):
            with contextlib.redirect_stdout(io.StringIO()): k = s.sharp([(x - 44, y + 181)])[0]
            if k is not None: sh = np.sqrt(np.maximum(s.cut(int(k), x - 44 - hs, y + 181 - hs, 2 * hs, 2 * hs), 0)); break
    g = lambda v: np.zeros((2 * hs, 2 * hs, 3), np.float32) if v is None else np.stack([v[..., c] * (r[0][..., c].mean() / max(v[..., c].mean(), 1e-9)) for c in range(3)], -1)
    r += [g(o), g(sh)]; q = [rise(v) for v in r]; print((x, y), 'newer, candidate, second render, shot (last two drawn to the mean of the newer):', q, '' if sh is not None else 'no shot')
    t = np.hstack([np.pad(np.uint8(np.clip(v, 0, 255)).repeat(8, 0).repeat(8, 1), ((16, 2), (1, 1), (0, 0))) for v in r]); cv2.putText(t, f'{x},{y} {q}', (3, 12), 0, .42, (255,) * 3, 1); T_.append(t)
cv2.imwrite(str(R / 'out/n2d.png'), np.vstack([np.hstack(T_[i:i + 2]) for i in range(0, len(T_), 2)])[..., ::-1])
