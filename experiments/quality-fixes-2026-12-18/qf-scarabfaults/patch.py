"""patch.py OUT x,y,plane,radius [...]: what a `retouch` that lays one plane over a fault could give, shown on a crop of A2 only.
Inside a soft round brush the finished picture takes the named plane of the kept window. The plane is brought to A2's look by a
table fitted round the brush (the plane's three colours with a soft shoulder, their products, to A2's values), so no person's setting
is guessed. Prints how far the fine marks in the brush agree
with the plane's own (1 = the same marks), before and after; after is near 1 by construction, so only 'before' says something. A demonstration:
nothing is written into A2."""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop, shots
S = 96


def terms(p):
    p = np.maximum(p, 0); q = np.sqrt(p / (p + .15) + 1e-5); r, g, b = q[..., 0], q[..., 1], q[..., 2]; return np.stack([np.ones_like(r), r, g, b, r * r, g * g, b * b, r * g, g * b, r * b], -1)


def fine(im, m): g = np.log2(im[..., 1] * 255 + 4); return (g - cv2.GaussianBlur(g, (0, 0), 1.5))[m]


def mend(x, y, k, rad):
    c, i, j = shots.cube(x, y, S, [k]); p = c[0]; a = crop.side('a', x, y, S, 1).astype(np.float32)
    yy, xx = np.mgrid[:S, :S] - S / 2 + .5; d = np.hypot(yy, xx); soft = np.clip((rad + 3 - d) / 6, 0, 1)[..., None]
    pb, ab = (cv2.GaussianBlur(v, (0, 0), 1.) for v in (p, a)); T, A = terms(pb).reshape(-1, 10), ab.reshape(-1, 3); w = (d.ravel() > rad + 2)
    for _ in range(12):                                     # leave out what the merge took from another plane
        C = np.linalg.lstsq(T[w].T @ T[w] + 1e-3 * np.eye(10) * w.sum() / 1e3, T[w].T @ A[w], rcond=None)[0]; e = np.abs(T @ C - A).max(1); w = (d.ravel() > rad + 2) & (e < np.percentile(e[d.ravel() > rad + 2], 60))
    q = np.clip(terms(p) @ C, 0, 1); out = a * (1 - soft) + q * soft; m = d < rad
    return a, out, q, np.corrcoef(fine(a, m), fine(q, m))[0, 1], np.corrcoef(fine(out, m), fine(q, m))[0, 1], float(np.median(e[w]))


if __name__ == '__main__':
    rows = []
    for v in sys.argv[2:]:
        x, y, k, rad = map(int, v.split(',')); a, o, q, b, f, e = mend(x, y, k, rad); print('%d,%d plane %d: fine marks agree with the plane %.2f before, %.2f after, table off by %.3f' % (x, y, k, b, f, e))
        r = []
        for im, t in ((a, 'before %d,%d' % (x, y)), (o, 'after, plane %d' % k), (q, 'the plane alone')): im = np.ascontiguousarray((crop.grow(im, 4) * 255 + .5).astype(np.uint8)); crop.label(im, t); r += [im, np.full((im.shape[0], 4, 3), 90, np.uint8)]
        rows += [np.hstack(r), np.full((4, np.hstack(r).shape[1], 3), 90, np.uint8)]
    cv2.imwrite(sys.argv[1], np.vstack(rows)[..., ::-1])
