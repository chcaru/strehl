"""qf-review-depthwin: does a Laplacian-pyramid blend across the depth step make the veil by itself? A model, not the
engine (DERIVED): the two sides' in-focus truths, blended per coefficient by side, then collapsed.

    python -I veilblend.py <eye master>@dx,dy <bright-side master>@dx,dy <edge x> [levels]

Region rows 3972..4372, columns edge-344..edge+168 of today's frame (the eye on the left, the pronotum on the
right); each master read at its registration shift. Luma (BT.709). The per-row edge column is found on the eye
master (the largest 8 px rise, as veil_profile.py). Arms:
  hard   the eye truth left of the edge, the bright-side truth right of it (no pyramid)
  blend  Laplacian pyramid of each (Gaussian sigma 1, factor 2, `levels` levels plus the base), every level's
         coefficient taken from the side its position lies on (the mask reduced per level, threshold 0.5), collapsed
Reads, over rows 4100..4250, the eye level (-150..-100 px from each row's edge) and the veil band (-32..-16): the
excess (band - eye) and the ratio, as veilabs.py.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi
from scipy.ndimage import uniform_filter1d

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0, Y1 = 3972, 4372


def read(spec, ex):
    path, sh = spec.rsplit('@', 1)
    dx, dy = (int(v) for v in sh.split(','))
    m = tifffile.memmap(path, mode='r')
    return np.asarray(m[Y0 + dy:Y1 + dy, ex - 344 + dx:ex + 168 + dx, :3], dtype=np.float32) @ LUMA


def reduce_(a):
    return ndi.gaussian_filter(a, 1.0)[::2, ::2]


def expand(a, shape):
    up = np.zeros(shape, np.float32)
    up[::2, ::2] = a
    return ndi.gaussian_filter(up, 1.0) * 4.0


def lap(a, n):
    g = [a]
    for _ in range(n):
        g.append(reduce_(g[-1]))
    return [g[k] - expand(g[k + 1], g[k].shape) for k in range(n)] + [g[n]]


def collapse(p):
    a = p[-1]
    for k in range(len(p) - 2, -1, -1):
        a = p[k] + expand(a, p[k].shape)
    return a


def edges(eye):
    s = uniform_filter1d(eye, 5, axis=1)
    rise = s[:, 8:] - s[:, :-8]
    lo, hi = 344 - 40, 344 + 40
    return np.argmax(rise[:, lo:hi], axis=1) + lo + 4


def read_veil(img, e, label):
    rows = range(4100 - Y0, 4250 - Y0)
    base, band = [], []
    for r in rows:
        c = e[r]
        base.append(img[r, c - 150:c - 100].mean())
        band.append(img[r, c - 32:c - 16].mean())
    b, v = float(np.mean(base)), float(np.mean(band))
    print('  %-6s eye %.5f, veil band %.5f, excess %.5f, ratio %.3f' % (label, b, v, v - b, v / b - 1))


def main():
    ex = int(sys.argv[3])
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 7
    eye = read(sys.argv[1], ex)
    bright = read(sys.argv[2], ex) * float(__import__("os").environ.get("VS_BRIGHT_GAIN", "1"))
    e = edges(eye)
    cols = np.arange(eye.shape[1])[None, :]
    side = (cols >= e[:, None]).astype(np.float32)  # 1 on the bright side
    print('eye %s, bright side %s, edge %d, levels %d; edge column per row median %d' % (
        sys.argv[1], sys.argv[2], ex, n, int(np.median(e))))
    read_veil(eye, e, 'eye')
    read_veil(bright, e, 'bright')
    hard = np.where(side > 0.5, bright, eye)
    read_veil(hard, e, 'hard')
    pe, pb = lap(eye, n), lap(bright, n)
    m = side
    out = []
    for k in range(n + 1):
        out.append(np.where(m > 0.5, pb[k], pe[k]))
        m = reduce_(m)
    read_veil(collapse(out), e, 'blend')


if __name__ == '__main__':
    main()
