"""qf-review-depthwin: a seam line for a targeted window (the root's request 2, 2026-12-19).

    python -I seam.py <today> <arm> <mask.npz> master            d = arm - today as rendered (a product's master)
    python -I seam.py <today> <arm> <mask.npz> feather <f> [...]  d = w_f (arm - today), w_f the hard mask blurred
                                                                  by a Gaussian of f px (0: a hard seam; planted)

On luma (BT.709), outside today's fused cells and glints (largest channel over 1 in today or arm, grown 6 px):
the difference d is split into a high-pass (d less its Gaussian low-pass of 8 px) and read as rms over two bands
of the hard mask's edge: the edge band (within 3 px of the edge, either side) and the interior band (8 to 24 px
inside). Seam ratio = rms(edge) / rms(interior), per 256 px tile of edge (tiles with at least 200 edge-band px)
and overall. A seam concentrates the difference's fine energy at the edge: ratio over 1. Relative edge step: the
edge band's high-pass rms over today's mean luma there.
How it fools: a mask edge that runs along a real edge in the picture (a vein) mixes the picture's own edge into
d only if the arm moves that edge; an edge with no change inside reads 0/0 (skipped).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
TS = 256


def load(p):
    m = tifffile.memmap(p, mode='r')
    H = m.shape[0]
    y = np.empty(m.shape[:2], np.float32)
    mx = np.empty(m.shape[:2], np.float32)
    for y0 in range(0, H, 512):
        a = np.asarray(m[y0:y0 + 512, :, :3], dtype=np.float32)
        y[y0:y0 + 512] = a @ LUMA
        mx[y0:y0 + 512] = a.max(-1)
    return y, mx


def main():
    pt, pa, pm, mode = sys.argv[1:5]
    yt, mxt = load(pt)
    ya, mxa = load(pa)
    z = np.load(pm)
    shape = tuple(z['shape'])
    hard = np.unpackbits(z['mask'])[:shape[0] * shape[1]].reshape(shape).astype(bool)
    glint = ndi.binary_dilation((mxt > 1) | (mxa > 1), iterations=6)
    din = ndi.distance_transform_edt(hard)
    dout = ndi.distance_transform_edt(~hard)
    edge = ((din > 0) & (din <= 3)) | ((dout > 0) & (dout <= 3))
    inner = (din >= 8) & (din <= 24)
    edge &= ~glint
    inner &= ~glint
    arms = [('master', None)] if mode == 'master' else [('feather %s' % f, float(f)) for f in sys.argv[5:]]
    print('%s vs %s, mask %s: mask %.4f of the frame; edge band %d px, interior band %d px (glints excluded)' % (
        pt, pa, pm, hard.mean(), int(edge.sum()), int(inner.sum())))
    H, W = yt.shape
    for name, f in arms:
        if f is None:
            d = ya - yt
        else:
            w = hard.astype(np.float32)
            if f > 0:
                w = np.clip(ndi.gaussian_filter(w, f), 0, 1)
            d = w * (ya - yt)
        hp = d - ndi.gaussian_filter(d, 8)
        e2, i2 = hp[edge] ** 2, hp[inner] ** 2
        ratio = np.sqrt(e2.mean() / max(i2.mean(), 1e-30))
        step = np.sqrt(e2.mean()) / max(float(yt[edge].mean()), 1e-6)
        # per tile
        rs = []
        for y0 in range(0, H, TS):
            for x0 in range(0, W, TS):
                eb = edge[y0:y0 + TS, x0:x0 + TS]
                ib = inner[y0:y0 + TS, x0:x0 + TS]
                if eb.sum() < 200 or ib.sum() < 200:
                    continue
                h = hp[y0:y0 + TS, x0:x0 + TS]
                rs.append((np.sqrt((h[eb] ** 2).mean() / max((h[ib] ** 2).mean(), 1e-30)), x0, y0))
        rs.sort(reverse=True)
        r = np.array([v[0] for v in rs]) if rs else np.array([np.nan])
        print('  %s: seam ratio overall %.3f; edge step %.4f of local luma; tiles %d, ratio p50 %.3f p90 %.3f max '
              '%.3f; worst %s' % (name, ratio, step, len(rs), np.median(r), np.percentile(r, 90), r.max(),
                                  ', '.join('(%d,%d) %.2f' % (v[1], v[2], v[0]) for v in rs[:4])))


if __name__ == '__main__':
    main()
