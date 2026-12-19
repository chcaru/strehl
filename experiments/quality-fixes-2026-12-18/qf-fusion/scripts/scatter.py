"""qf-fusion: a colour-scatter measure for multicoloured clusters inside glints (linear masters, BT.709).

    python -I scatter.py scan <master.tiff> [top]            every 16 px block of the frame, the top blocks
    python -I scatter.py box <x> <y> <w> <h> <master.tiff> [...]   the measure over one box (max over its blocks)
    python -I scatter.py control <master.tiff> <x> <y>       plant a cluster into a copy of a 16 px block and read it

Per pixel with its largest channel over 1.0 (inside a glint, over white), the hue as two log2 ratios
c1 = log2(R/G), c2 = log2(B/G) (each channel floored at 1/64 of the pixel's largest). Per 16 x 16 block with at
least 48 such pixels: the 2 x 2 covariance of (c1, c2) over them; the score is the square root of its SMALLER
eigenvalue, in stops: the spread of hue across the block's main hue axis. A glint whose hue runs along one line
(cyan to white, the dragonfly's recovered veins; white to yellow, a clipped rim) scores low however strong the
line; red, magenta, blue and yellow pixels together spread in two directions and score high.
How it can be fooled: a glint truly made of several hues in one 16 px block reads high (a real iridescence);
a cluster of two hues only (on one line) reads low.
"""
import sys

import numpy as np
import tifffile

B = 16
LIT = 1.0  # inside a glint: largest channel over white
NMIN = 48  # lit pixels a block needs


def block_scores(a, y0, x0):
    """Scores of the 16 px blocks of an H x W x 3 array (H, W multiples of 16). Returns list of (score, n, x, y)."""
    h, w, _ = a.shape
    mx = a.max(axis=2)
    lit = mx > LIT
    floor = np.maximum(mx / 64.0, 1e-6)
    r, g, b = (np.maximum(a[..., i], floor) for i in range(3))
    c1, c2 = np.log2(r / g), np.log2(b / g)
    out = []
    hb, wb = h // B, w // B
    L = lit[:hb * B, :wb * B].reshape(hb, B, wb, B).transpose(0, 2, 1, 3).reshape(hb, wb, B * B)
    C1 = c1[:hb * B, :wb * B].reshape(hb, B, wb, B).transpose(0, 2, 1, 3).reshape(hb, wb, B * B)
    C2 = c2[:hb * B, :wb * B].reshape(hb, B, wb, B).transpose(0, 2, 1, 3).reshape(hb, wb, B * B)
    n = L.sum(-1)
    ok = n >= NMIN
    for i, j in zip(*np.nonzero(ok)):
        m = L[i, j]
        x, y = C1[i, j][m], C2[i, j][m]
        cov = np.cov(np.stack([x, y]))
        ev = np.linalg.eigvalsh(cov)
        out.append((float(np.sqrt(max(ev[0], 0.0))), int(n[i, j]), x0 + j * B, y0 + i * B))
    return out


def scan(p, top):
    m = tifffile.memmap(p, mode='r')
    H, W = m.shape[0] // B * B, m.shape[1] // B * B
    res = []
    for y0 in range(0, H, 512):
        a = np.asarray(m[y0:min(y0 + 512, H), :W]).astype(np.float32)
        res += block_scores(a, y0, 0)
    res.sort(reverse=True)
    sc = np.array([r[0] for r in res])
    print(p, 'blocks scored', len(res), 'median %.3f p99 %.3f p99.9 %.3f' % (
        np.median(sc), np.percentile(sc, 99), np.percentile(sc, 99.9)))
    for s, n, x, y in res[:top]:
        print('  score %.3f lit %3d block (%d, %d)' % (s, n, x, y))


def box(x, y, w, h, paths):
    for p in paths:
        m = tifffile.memmap(p, mode='r')
        x0, y0 = x // B * B, y // B * B
        x1, y1 = -(-(x + w) // B) * B, -(-(y + h) // B) * B
        a = np.asarray(m[y0:y1, x0:x1]).astype(np.float32)
        res = sorted(block_scores(a, y0, x0), reverse=True)
        best = res[0] if res else (0.0, 0, x0, y0)
        print('%s box (%d,%d %dx%d): max %.3f at (%d, %d) lit %d; blocks %d' % (
            p, x, y, w, h, best[0], best[2], best[3], best[1], len(res)))


def control(p, x, y):
    m = tifffile.memmap(p, mode='r')
    a = np.asarray(m[y:y + B, x:x + B]).astype(np.float32).copy()
    base = block_scores(a, y, x)
    rng = np.random.default_rng(7)
    hues = np.array([[1.0, 0.2, 0.2], [1.0, 0.2, 1.0], [0.2, 0.3, 1.0], [1.0, 1.0, 0.2]], np.float32)
    for by in range(0, B, 2):
        for bx in range(0, B, 2):
            if rng.random() < 0.4:
                lum = a[by:by + 2, bx:bx + 2].max()
                a[by:by + 2, bx:bx + 2] = hues[rng.integers(4)] * max(lum, 1.0)
    planted = block_scores(a, y, x)
    print('control at (%d, %d): before %s; planted 2 px blocks of red, magenta, blue, yellow in 40 %% of the '
          'block: %s' % (x, y, ['%.3f' % s[0] for s in base], ['%.3f' % s[0] for s in planted]))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'scan':
        scan(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 20)
    elif c == 'box':
        box(*(int(v) for v in sys.argv[2:6]), sys.argv[6:])
    elif c == 'control':
        control(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
