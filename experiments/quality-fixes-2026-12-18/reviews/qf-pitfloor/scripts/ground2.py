"""Does the haze rule lift the ground of the black jewel beetle? Rings outside my own outlines.    python -B ground2.py      (light, under 3 GB; after ground1.py)
An outline at t DN: px of today's render over t (Gauss 1.5 px), gaps under 12 px closed, joined pieces over 40,000 px, holes filled (joined to no border as ground). Exact distance, full size.
Low t puts a halo inside the outline and hides it; high t puts dark skin outside and calls it ground: so four t. A second kind reads no light level: 'grain' = px whose fine band
(0.8 less 3 px) over the noise of its own light stands out over 9 px. Sides cut by the picture's border are no outline. Plants: today's render plus a halo (0.5 % of its Gauss 15 px) and plus 0.5 DN."""
import cv2
import numpy as np
import own
O = own.OUT + 'gr/'
RINGS = ((0, 5), (5, 10), (10, 20), (20, 30), (30, 60), (60, 150), (150, 400), (400, 20000))
off = np.load(O + 'off.npy')
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)      # noqa: E731


def body(m, gap=12):
    p = 2 * gap
    m = cv2.copyMakeBorder(m.astype(np.uint8), p, p, p, p, cv2.BORDER_REPLICATE)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (gap + 1, gap + 1))
    m = cv2.erode(cv2.dilate(m, k), k)[p:-p, p:-p]
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 40000]).astype(np.uint8)
    m[640:6140, 0] = 1          # the animal is cut by the picture's lower border: its dark skin must not join the ground there
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    small = [i for i in range(1, n) if i not in edge]
    m |= np.isin(lab, small).astype(np.uint8)
    return m


def outlines():
    s = G(off, 1.5)
    for t in (10, 15, 30, 60):
        yield '%d DN' % t, body(s > t)
    d = G(off, .8) - G(off, 3)
    e = np.sqrt(G(d * d, 9)) / np.sqrt(np.maximum(G(off, 9), 1) + 4)
    base = np.median(e[600:1800:5, 7000:9000:5])
    yield 'grain', body(e > 6 * base)


if __name__ == '__main__':
    far_lane = np.load('G:/strehl-work/qf-pitfloor/stage/ground-mask.npz')['far']
    D = {k: np.load(O + k + '.npy') for k in ('relative', 'contrast')}
    D['plant: halo'] = off + .005 * G(off, 15)
    D['plant: 0.5 DN'] = off + .5
    for name, m in outlines():
        far = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
        print('outline %s: %.3f of the picture inside' % (name, m.mean()))
        w = far_lane[m == 0]
        print('   my ground: %.4f of it inside the lane\'s outline; the lane\'s ground: %.4f of it inside mine' % ((w == 0).mean(), (m[far_lane > 0] > 0).mean()))
        np.save(O + 'far-%s.npy' % name.split()[0], np.minimum(far, 60000).astype(np.uint16))
        print('   %-14s %10s | today: mean, median, 99 %%, 99.9 %% | %s' % ('ring', 'px', ' | '.join('%s: mean, 99 %%, 99.9 %%; up, down over 2 DN, %%' % k for k in D)))
        for a, b in RINGS:
            z = (far > a) & (far <= b)
            o = off[z]
            t = '   %-14s %10d | %5.2f %5.2f %6.1f %6.1f' % ('%d to %d' % (a, b), z.sum(), o.mean(), np.median(o), *np.percentile(o, (99, 99.9)))
            for v in D.values():
                q = v[z]
                t += ' | %5.2f %6.1f %6.1f; %.2f %.2f' % (q.mean(), *np.percentile(q, (99, 99.9)), 100 * (q - o > 2).mean(), 100 * (q - o < -2).mean())
            print(t, flush=True)
