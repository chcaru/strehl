"""New light on black ground, the reviewer's search. Not the lane's: no border, no disc, no blur decide what ground is.

    python -B ground.py <name> <default avif> <rule avif> <out folder>        about 5 GB: under locked.py

Ground here is any place where one export is exactly black (codes 0, 0, 0). Three counts, whole picture:
  1 px that are black in the default and lit in the rule, and the reverse, in connected shapes (8 neighbours) of 12 px or more, with the most
    light, and the distance of the shape's farthest px from the default's lit parts (parts of 2000 px or more): `far` over 12 px is a shape of its
    own or a bulge, not an edge that moved;
  2 the same after closing gaps of 3 px (a faint patch is dithered into dots by the code steps);
  3 made faults: a disc of 12 px at 0.02 nits, one at 0.005 nits, and one that touches the subject, put into the rule's export where both are black.
How it can miss one: light under the export's first code (about 0.0002 nits a colour) is not in the file; a patch where the default is
lit too is not new light on black, and is looked for by the third list (default under 0.05 nits, rule over it by 0.03 or more, 6 px blur).
"""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np

m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
LUM = np.array([.2627, .678, .0593], np.float32)
name, f0, f1, out = sys.argv[1:]


def read(f):
    a = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())
    return sum(LUT[a[..., c]] * LUM[c] for c in range(3)), (a == 0).all(-1)


def parts(m, least):
    n, lab, st, ce = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    return lab, st, ce, [i for i in range(1, n) if st[i, 4] >= least]


def dist_to_lit(z):
    lab, st, _, big = parts(~z, 2000)
    lut = np.zeros(len(st), bool)
    lut[big] = 1
    return cv2.distanceTransform((~lut[lab]).astype(np.uint8), cv2.DIST_L2, 5)


def shapes(z_from, z_to, y_to, far, close, least=12):
    m = z_from & ~z_to
    if close:
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((close, close), np.uint8)) > 0
    lab, st, ce, k = parts(m, least)
    o = []
    for i in k:
        x, y, w, h, a = st[i]
        s = np.s_[y:y + h, x:x + w]
        q = lab[s] == i
        o.append((int(a), int(ce[i][0]), int(ce[i][1]), float(far[s][q].max()), float(y_to[s][q].max()), float(y_to[s][q].mean())))
    return m, sorted(o, reverse=True)


(y0, z0), (y1, z1) = read(f0), read(f1)
print('%s: exactly black: default %d px (%.2f %%), rule %d px; black in default only %d, in rule only %d' % (name, z0.sum(), 100 * z0.mean(), z1.sum(), (z0 & ~z1).sum(), (z1 & ~z0).sum()))
d0, d1 = dist_to_lit(z0), dist_to_lit(z1)
for t, a, b, y, d in (('NEW light on black', z0, z1, y1, d0), ('light gone to black', z1, z0, y0, d1)):
    for close in (0, 7):
        m, o = shapes(a, b, y, d, close)
        far = [q for q in o if q[3] > 12]
        seen = [q for q in far if q[4] > .02]
        print('   %s, gaps closed %d: %d shapes of 12 px or more; %d reach over 12 px from lit parts (%d px), of these %d over 0.02 nits' % (t, close, len(o), len(far), sum(q[0] for q in far), len(seen)))
        print('      largest of those: ' + '; '.join('%d,%d (%d px, %.0f away, most %.3f, mean %.4f nits)' % (q[1], q[2], q[0], *q[3:]) for q in far[:10]))
        print('      brightest: ' + '; '.join('%d,%d (%d px, most %.3f)' % (q[1], q[2], q[0], q[4]) for q in sorted(far, key=lambda q: -q[4])[:8]))
b0, b1 = cv2.GaussianBlur(y0, (0, 0), 6), cv2.GaussianBlur(y1, (0, 0), 6)
for t, k, a, b in (('dim places the rule lights', (b0 < .05) & (b1 - b0 > .03), b0, b1), ('dim places the rule darkens', (b1 < .05) & (b0 - b1 > .03), b0, b1)):
    lab, st, ce, k2 = parts(k, 200)
    o = sorted(((int(st[i, 4]), int(ce[i][0]), int(ce[i][1])) for i in k2), reverse=True)
    print('   %s: %d places, %d px; largest %s' % (t, len(o), sum(q[0] for q in o), '; '.join('%d,%d (%d px)' % (q[1], q[2], q[0]) for q in o[:10])))
# made faults
both = z0 & z1
f = cv2.distanceTransform(both.astype(np.uint8), cv2.DIST_L2, 5)
j = np.unravel_index(np.where(f > 100, 1, 0).argmax(), f.shape)
e = np.argwhere((d0 > 10) & (d0 < 12) & (f > 9))[0]
for t, (cy, cx), light in (('12 px at 0.02 nits', j, .02), ('12 px at 0.005 nits', j, .005), ('touching the subject, 0.02 nits', e, .02)):
    y, z = y1.copy(), z1.copy()
    yy, xx = np.ogrid[:y.shape[0], :y.shape[1]]
    q = (yy - cy) ** 2 + (xx - cx) ** 2 <= 144
    y[q & both], z[q & both] = light, False
    _, o = shapes(z0, z, y, d0, 0)
    hit = [v for v in o if abs(v[1] - cx) < 14 and abs(v[2] - cy) < 14 and v[3] > 12]
    print('   made fault %s at %d,%d: found %s' % (t, cx, cy, hit[:1] or 'NOT'))
out = pathlib.Path(out)
out.mkdir(parents=True, exist_ok=True)
# the whole ground raised: new light on black in red, gone in blue, the rest by its light at 400 times; a quarter of the size, the most of each 4 x 4
w = lambda m: m[:6336, :9504].reshape(1584, 4, 2376, 4).max((1, 3))  # noqa: E731
g = np.clip(w(y1) * 400 / 203, 0, 1) ** (1 / 2.4) * 140
v = np.stack([g, g, g], -1)
v[w(z0 & ~z1)] = (255, 60, 40)
v[w(z1 & ~z0) & ~w(z0 & ~z1)] = (60, 90, 255)
cv2.imwrite(str(out / ('ground-map-%s.png' % name)), v[..., ::-1].astype(np.uint8))
