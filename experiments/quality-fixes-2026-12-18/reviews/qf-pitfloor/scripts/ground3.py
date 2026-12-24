"""The last px beside the outline, and the picture's blacks.    python -B ground3.py      (light, under 3 GB; after ground2.py)
Signed distance from the 'grain' outline of ground2.py, inside is minus. That outline reads no light level; it lies 10 to 20 px outside the animal, since it is smoothed over 9 px. Then where the light
rises most beside it, in 32 px squares, and crops of those places. Last: the engine's finished picture (result.tiff): share of px that are exactly 0 in all colours, and those that stop being so."""
import cv2
import numpy as np
import tifffile
import own
O = own.OUT + 'gr/'
R = ((-60, -40), (-40, -30), (-30, -20), (-20, -10), (-10, 0), (0, 10), (10, 20), (20, 30), (30, 60), (60, 150), (150, 400), (400, 60000))
C = ('off', 'relative', 'contrast')
D = {k: np.load(O + k + '.npy') for k in C}
far = np.load(O + 'far-grain.npy').astype(np.float32)
inn = cv2.distanceTransform((far == 0).astype(np.uint8), cv2.DIST_L2, 5)
sd = np.where(far > 0, far, -inn)
del far, inn
off = D['off']
print('ring: px | today: median, mean | for relative, contrast: mean change, change at 99 % and 1 % of px, share up / down by over 1 DN, %, by over 5 DN, % | share over 8 DN today, relative, contrast, %')
for a, b in R:
    z = (sd > a) & (sd <= b)
    o = off[z]
    t = '%4d to %5d %9d | %6.2f %6.2f' % (a, b, z.sum(), np.median(o), o.mean())
    for k in C[1:]:
        e = D[k][z] - o
        t += ' | %+.3f %+.2f %+.2f; %.2f/%.2f %.2f/%.2f' % (e.mean(), *np.percentile(e, (99, 1)), *(100 * (s * e > lim).mean() for lim in (1, 5) for s in (1, -1)))
    print(t + ' | ' + ' '.join('%.2f' % (100 * (D[k][z] > 8).mean()) for k in C), flush=True)
sq = lambda v: v[:6336 // 32 * 32, :9504 // 32 * 32].reshape(198, 32, 297, 32).mean((1, 3), dtype=np.float64)      # noqa: E731
g = sq((sd > 0).astype(np.float32))
rows = []
for k in C[1:]:
    e = np.where(sd > 0, D[k] - off, 0)
    s = np.where(g > .2, sq(e) / np.maximum(g, .01), 0)
    print('%s: 32 px squares with ground %d; mean change over 0.5 DN at %d, over 1 at %d, over 2 at %d; under -0.5 at %d, -1 at %d, -2 at %d' % (k, (g > .2).sum(), *((s > v).sum() for v in (.5, 1, 2)), *((s < -v).sum() for v in (.5, 1, 2))))
    for i in np.argsort(-s, axis=None)[:6]:
        y, x = np.unravel_index(i, s.shape)
        r, c = min(max(y * 32 + 16, 100), 6236), min(max(x * 32 + 16, 100), 9404)
        print('   upright (%d, %d): %+.2f DN on %.2f, distance %d' % (r, 9503 - c, s[y, x], off[y * 32:y * 32 + 32, x * 32:x * 32 + 32].mean(), sd[r, c]))
        if k == 'relative':
            cut = np.s_[r - 100:r + 100, c - 100:c + 100]
            q = [(np.clip(D[n][cut] / 20, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8) for n in C]
            q = [cv2.cvtColor(np.ascontiguousarray(own.upright(v)), cv2.COLOR_GRAY2BGR) for v in q]
            m = own.upright((sd[cut] > 0).astype(np.uint8))
            for v in q:
                v[(m > 0) & (cv2.erode(np.ascontiguousarray(m), np.ones((3, 3))) == 0)] = (0, 200, 0)
            rows.append(np.hstack([np.pad(v, ((2, 2), (2, 2), (0, 0)), constant_values=255) for v in q]))
cv2.imwrite('../crops/ground-most.png', np.vstack(rows))
print('crops/ground-most.png: 200 px, today, relative, relative-contrast; white at 20 DN; green line = the outline; rows as listed for relative')
del D, off
Z = {}
for k in C:
    t = tifffile.imread('G:/strehl-work/qf-pitfloor/masters/be-%s/result.tiff' % k)
    Z[k] = t.max(2)
    del t
for a, b in R:
    z = (sd > a) & (sd <= b)
    o = Z['off'][z]
    t = '%4d to %5d black, %%: %.3f' % (a, b, 100 * (o == 0).mean())
    for k in C[1:]:
        v = Z[k][z]
        t += ' | %s %.3f, no longer black %.3f, newly black %.3f, black before and now over 257 of 65535: %.4f' % (k, 100 * (v == 0).mean(), 100 * ((o == 0) & (v > 0)).mean(), 100 * ((o > 0) & (v == 0)).mean(), 100 * ((o == 0) & (v > 257)).mean())
    print(t, flush=True)
