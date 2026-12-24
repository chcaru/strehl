"""Finished exports side by side without names: is the floor better than the default to an eye?
    python -B blind.py <default.avif> <floor.avif> <out prefix> <seed> [<long edge> [<captured scan folder>]]
The places are those where the two differ most (difference of the shown values, averaged over 24 px, places at least 200 px apart), and as many drawn by lot. Each pair is put left
or right by lot; the key goes to <prefix>-key.txt, to be opened after the judgement is written. Shown: PQ decoded, 203 nits white, sRGB curve; native px of the size asked for."""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np

a, b, out, seed = sys.argv[1:5]
edge = int(sys.argv[5]) if len(sys.argv) > 5 else 0
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
M = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]], np.float32)


def load(f):
    v = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())[..., :3]
    if edge and max(v.shape) > edge:
        s = edge / max(v.shape)
        w = np.zeros((round(v.shape[0] * s), round(v.shape[1] * s), 3), np.float32)
        for c in range(3):
            w[..., c] = cv2.resize(LUT[v[..., c]], w.shape[1::-1], interpolation=cv2.INTER_AREA)
        lin = w
    else:
        lin = LUT[v]
    del v
    for r in range(0, len(lin), 512):
        lin[r:r + 512] = np.clip(lin[r:r + 512] @ M.T / 203, 0, 1) ** (1 / 2.2)
    return lin


A, B = load(a), load(b)
print('size', A.shape)
d = np.zeros(A.shape[:2], np.float32)
for r in range(0, len(A), 512):
    d[r:r + 512] = np.abs(A[r:r + 512] - B[r:r + 512]).mean(-1)
print('difference of the shown values: mean %.5f, share of px over 0.02: %.3f %%, over 0.1: %.4f %%' % (d.mean(), 100 * (d > .02).mean(), 100 * (d > .1).mean()))
m = cv2.boxFilter(d, -1, (24, 24))
S = 200
q = np.random.default_rng(int(seed))
lit = cv2.boxFilter(A.mean(-1), -1, (S, S)) > .03
P = []
for _ in range(12):
    y, x = np.unravel_index(m.argmax(), m.shape)
    P.append((x, y, 'most'))
    m[max(y - S, 0):y + S, max(x - S, 0):x + S] = 0
ys, xs = np.nonzero(lit[::16, ::16])
for i in q.choice(len(ys), 4, replace=False):
    P.append((xs[i] * 16, ys[i] * 16, 'lot'))
key, rows = [], []
for i, (x, y, w) in enumerate(P):
    c, r = min(max(x - S // 2, 0), A.shape[1] - S), min(max(y - S // 2, 0), A.shape[0] - S)
    v = [k[r:r + S, c:c + S] for k in (A, B)]
    flip = q.random() < .5
    key.append('%d %s: middle %d,%d origin %d,%d; left is the %s; mean difference %.3f' % (i + 1, w, x, y, c, r, 'floor' if flip else 'default', d[r:r + S, c:c + S].mean()))
    v = v[::-1] if flip else v
    pair = np.hstack([np.pad(k, ((0, 6), (0, 4), (0, 0)), constant_values=1) for k in v])
    cv2.putText(pair := np.ascontiguousarray(pair), str(i + 1), (4, 18), 0, .6, (1, 1, 0), 2)
    rows.append(pair)
im = np.vstack([np.hstack([np.pad(k, ((0, 0), (0, 14), (0, 0))) for k in rows[i:i + 2]]) for i in range(0, 16, 2)])
for h, n in ((0, 'a'), (4, 'b')):
    cv2.imwrite('%s-%s.png' % (out, n), (im[h * (S + 6):(h + 4) * (S + 6), :, ::-1] * 255 + .5).astype(np.uint8))
pathlib.Path(out + '-key.txt').write_text('\n'.join(key) + '\n')
