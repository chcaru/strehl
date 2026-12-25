"""Does the count of switches agree with the picture? Masters only: no engine is run.

    python count-against-picture.py <out.png> <recommended master.tiff> <other master.tiff> [turn]

For places of 48 px on the subject: small light dots (a pixel that stands over its 5 x 5 surround) and fine detail (the
light less its blur by 1.2 px, against the light) in both masters. Fine detail alone cannot say which is better, since
noise raises it too: so the places are printed and drawn, and a person looks. Drawn: the places where the recommended
master has lost most, six pairs, the recommended one on the left.
"""
import sys
import cv2
import numpy as np
import tifffile

out, one, two = sys.argv[1:4]
turn = int(sys.argv[4]) if len(sys.argv) > 4 else 1
a, b = (np.rot90(tifffile.memmap(f, mode='r'), turn) for f in (one, two))
assert a.shape == b.shape
N = 48
H, W = (v // N * N for v in a.shape[:2])


def judge(v):
    g = v.max(2)
    low = cv2.GaussianBlur(g, (0, 0), 1.2)
    fine = np.abs(g - low)
    ring = cv2.erode(cv2.medianBlur(g, 5), np.ones((3, 3), np.uint8))
    dots = (g > 4 * np.maximum(ring, .002)) & (g > .03)
    f = lambda q: q.reshape(-1, N, W // N, N).sum((1, 3))
    return f(fine) / np.maximum(f(low), 1e-3), f(dots.astype(np.float32)), f(low) / N / N


rows = [[], []]
for y in range(0, H, N * 8):
    for k, m in enumerate((a, b)):
        rows[k].append(judge(np.array(m[y:min(y + N * 8, H), :W], np.float32)))
(fa, da, la), (fb, db, lb) = ([np.concatenate([r[i] for r in q]) for i in range(3)] for q in rows)
on = (la > .004) & (lb > .004)
print(f'{on.sum()} places of {N} px on the subject')
q = fa[on] / np.maximum(fb[on], 1e-4)
print(f'fine detail, recommended over other: middle {np.median(q):.3f}, 5th {np.percentile(q, 5):.3f}, 95th {np.percentile(q, 95):.3f}; '
      f'less by a tenth or more at {100 * (q < .9).mean():.1f} % of the places, more by a tenth at {100 * (q > 1.1).mean():.1f} %')
print(f'lone bright dots: {int(da[on].sum())} against {int(db[on].sum())}')
loss = np.where(on, (fb - fa) * np.sqrt(lb), 0)
taken, tiles = [], []
for i in np.argsort(-loss, axis=None):
    j, k = np.unravel_index(i, loss.shape)
    if all(abs(j - u) + abs(k - v) > 12 for u, v in taken):
        taken.append((j, k))
    if len(taken) == 6:
        break
curve = lambda v: np.clip(np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055), 0, 1)
for j, k in taken:
    y, x = max(0, j * N + N // 2 - 60), max(0, k * N + N // 2 - 60)
    p, r = (np.array(m[y:y + 120, x:x + 120], np.float32) for m in (a, b))
    white = max(.02, float(np.percentile(np.maximum(p, r), 99.5)))
    print(f'  {x + 60}, {y + 60}: fine detail {fa[j, k]:.3f} against {fb[j, k]:.3f}, dots {int(da[j, k])} against {int(db[j, k])}')
    tiles.append(np.hstack([curve(np.clip(m / white, 0, None)).repeat(3, 0).repeat(3, 1) for m in (p, r)] ))
gap = np.zeros((360, 12, 3), np.float32)
cv2.imwrite(out, (np.vstack([np.hstack([tiles[i], gap, tiles[i + 1]]) for i in (0, 2, 4)]) * 255).round().astype(np.uint8)[..., ::-1])
