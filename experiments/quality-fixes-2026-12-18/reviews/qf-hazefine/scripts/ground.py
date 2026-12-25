"""The scarab's ground, which the lane could not read.    python -B ground.py [look]      (light, under 3 GB)
Outline of my own, from the planes and not from any fold: ground is where NO plane of the stack ever shows common grain (two neighbouring planes alike in the fine band over the noise,
smoothed over 9 px) and where the least light of all planes stays low. So neither fold can move it. Then the figures of the pass line: the mean, and squares of 8 px."""
import json
import pathlib
import sys
import cv2
import numpy as np
E = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E / 'qf-pitfloor/scripts'), str(E.parents[2] / 'scripts')]
import bench      # noqa: E402
import own      # noqa: E402
G0, OUT = 'G:/strehl-work/', 'G:/strehl-work/qf-review-hazefine/'
W = bench.Window(pathlib.Path(G0 + 'tb3-window/store2/scarab'))
x, y, w, h = W.about['rect']
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE)      # noqa: E731
f = pathlib.Path(OUT + 'out/scarab-grain.npz')
if not f.exists():
    most, least, bright, last = np.full((2 * h, 2 * w), -9, np.float32), np.full((2 * h, 2 * w), 1e9, np.float32), np.zeros((2 * h, 2 * w), np.float32), None
    for j in range(len(W.frames)):
        v = own.pic(W._read(j)[:12])
        d = G(v, .8) - G(v, 3)
        s = G(v, 3)
        least, bright = np.minimum(least, s), np.maximum(bright, s)
        if last is not None:
            most = np.maximum(most, G(d * last, 9))
        last = d
    np.savez(f, most=most, least=least, bright=bright)
z = np.load(f)
most, least, bright = z['most'], z['least'], z['bright']
L = lambda a: own.pic(np.fromfile(G0 + 'qf-hazefine/folds/mine-scarab-%s/light-card.f32' % a, '<f4').reshape(12, h, w))      # noqa: E731
today, old, new = L('off'), L('old'), L('new')
print('window', 2 * w, 'x', 2 * h, '| least light, 1, 10, 50 %:', np.percentile(least, (1, 10, 50)).round(1), '| most common grain, 1, 10, 50 %:', np.percentile(most, (1, 10, 50)).round(3), '| today, 1, 10, 50 %:', np.percentile(today, (1, 10, 50)).round(1))
if 'look' in sys.argv:
    up = lambda v: np.rot90(v)      # noqa: E731
    k = lambda v, s: (np.clip(up(cv2.resize(v, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)) / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)      # noqa: E731
    cv2.imwrite(OUT + 'look/scarab-over.png', np.hstack([k(today, 400), k(least, 60), k(np.maximum(most, 0), 20)]))
    sys.exit()
for lim in (.3, 1., 5.):
    m = (most <= lim).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    m = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 20000])
    far = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    edge = np.zeros_like(m)
    edge[48:-48, 48:-48] = True          # the cut edge of the window says nothing
    print('outline at common grain %.1f: %d px of ground (%.1f %% of the window)' % (lim, (m & edge).sum(), 100 * (m & edge).mean()))
    arms = {'rule of today': old, 'NEW: from size 1': new, 'plant: + 0.5 DN': old + np.float32(.5), 'plant: 0.5 % haze': old + np.float32(.005) * G(today, 15)}
    for a, b in ((0, 20), (20, 60), (60, 150), (150, 900)):
        r = m & edge & (far > a) & (far <= b)
        print('   %3d to %3d px in, %6d px | today %.3f' % (a, b, r.sum(), today[r].mean()) + ''.join(' | %s %+.4f, up over 1 DN %.2f %%, down %.2f %%' % (k, (v - old)[r].mean(), 100 * ((v - old)[r] > 1).mean(), 100 * ((v - old)[r] < -1).mean()) for k, v in arms.items() if v is not old))
    H, X = (v // 8 for v in m.shape)
    sq = lambda v: v[:H * 8, :X * 8].reshape(H, 8, X, 8).mean((1, 3), dtype=np.float64)      # noqa: E731
    g = sq((m & edge).astype(np.float32)) == 1
    q = sq(old - G(old, 20))
    s = 1.4826 * np.median(np.abs(q[g] - np.median(q[g])))
    for k, v in arms.items():
        d = sq(v - old)[g]
        print('   squares of 8 px, %d; own noise %.3f DN | %s: rise over 3 x that at %d, most %+.3f DN; fall %d, most %+.3f' % (g.sum(), s, k, (d > 3 * s).sum(), d.max(), (d < -3 * s).sum(), d.min()))
    up = sq(new - old)
    i = np.argmax(np.where(g, up, -9))
    print('   the square that rises most: upright (%d, %d)' % (2 * y + (i // X) * 8, 9503 - 2 * x - (i % X) * 8))
