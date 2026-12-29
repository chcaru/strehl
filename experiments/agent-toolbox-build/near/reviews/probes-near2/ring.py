"""What `fold` gives back is judged by a light's height over its ring. The beetle lane found that this height also falls when the ring gets brighter. How often here? python -B ring.py three | two | one
Of the lights that `fold` would give back: did the light itself get darker, or only what lies round it brighter? And is the old light there nearer to the light's own plane than the mended one?"""
import sys
from base import COL, IN, K, R, cv2, load, np, root
from bench import near
which = sys.argv[1]
w, v, _, _ = load(which)
with np.load(IN / f'mends-{which}-chosen.npz') as z:
    new, laid = z['light'], z['laid'] if 'laid' in z.files else None
if laid is None:
    laid = np.float32(np.abs(new - v).max(2) > 0)
sure, doubt, others = near._took(w, v, new, laid)
print(which, 'sure', len(sure), 'in doubt', len(doubt), 'others', others)
(x0, y0), core = w.where(0, 0), (R < 1.3)
rows = []
planes = sorted({s.plane for s in sure})
for k in planes:
    p = w.planes[w.numbers.index(k)]
    for s in sure:
        if s.plane == k:
            i, j, c = s.y - y0, s.x - x0, COL.index(s.colour)
            q = np.s_[i - 6:i + 7, j - 6:j + 7, c]
            a, b, t = (root(u[q]) for u in (v, new, p))
            in5 = R <= 5
            rows.append((a[core].mean(), b[core].mean(), t[core].mean(), np.sqrt(((a - t)[in5] ** 2).mean()), np.sqrt(((b - t)[in5] ** 2).mean()), s))
r = np.array([q[:5] for q in rows])
if len(r):
    print('the light itself is darker by over a tenth (of its root):', int((r[:, 1] < .9 * r[:, 0]).sum()), '; by over a twentieth:', int((r[:, 1] < .95 * r[:, 0]).sum()), '; no darker at all, only its ring is brighter:', int((r[:, 1] >= r[:, 0]).sum()), 'of', len(r))
    print('the mended light is nearer to the plane of that light than the old one within 5 px, so giving back does harm:', int((r[:, 4] < r[:, 3]).sum()), 'of', len(r))
    m = r[:, 4] < r[:, 3]
    print('there the distances to that plane are, old and mended, steps of the root:', np.round(np.median(r[m][:, 3:], 0), 2).tolist() if m.any() else None, '; at the others:', np.round(np.median(r[~m][:, 3:], 0), 2).tolist())
    print('three of them:', [(q[5].x, q[5].y, q[5].colour, round(float(q[3]), 2), round(float(q[4]), 2)) for q in sorted((q for q in rows if q[4] < q[3]), key=lambda q: q[4] - q[3])[:3]])
