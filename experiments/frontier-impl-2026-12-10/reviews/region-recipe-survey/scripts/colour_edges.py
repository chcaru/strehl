"""Review of the region-recipe survey: what colour carry changes on coloured edges, with planted controls.

  python -I colour_edges.py <masters dir> <out json>

On the linear masters (asis: no colour carry; first: colour carry and restoration). Patches of 32 px centred on
4000 strong luma edges (Sobel magnitude, top 0.5 % of subject pixels, luma over 0.15 of the 99th percentile), chosen
on the first arm, the same patches in both arms. Per patch and channel c: sharpness S_c = mean |gradient of c|^2 over
(range of c)^2 (an edge's steepness, independent of its colour's level); registration: the sub-pixel shift of the red
and blue gradient magnitudes against green's (phase correlation, parabolic peak). Reported: median S_R / S_G and
S_B / S_G (a softer chroma edge reads lower), and the median absolute red and blue shift against green, in px.
Controls on the first arm: red blurred (Gaussian sigma 1 px) must lower S_R / S_G; red moved 0.5 px across must read
about 0.5 px of red shift.
"""
import json
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
P = 32


def grad2(c):
    gy = np.zeros_like(c)
    gx = np.zeros_like(c)
    gy[1:-1, :] = (c[2:, :] - c[:-2, :]) / 2
    gx[:, 1:-1] = (c[:, 2:] - c[:, :-2]) / 2
    return gy, gx


def shift_of(a, b):
    w = np.outer(np.hanning(P), np.hanning(P))
    A = np.fft.fft2(w * (a - a.mean()))
    B = np.fft.fft2(w * (b - b.mean()))
    R = B * np.conj(A)
    R /= np.maximum(np.abs(R), 1e-20)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)

    def par(m, z, p):
        d = m - 2 * z + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d
    dy = par(r[(iy - 1) % P, ix], r[iy, ix], r[(iy + 1) % P, ix])
    dx = par(r[iy, (ix - 1) % P], r[iy, ix], r[iy, (ix + 1) % P])
    sy, sx = iy + dy, ix + dx
    sy = sy - P if sy > P / 2 else sy
    sx = sx - P if sx > P / 2 else sx
    return float(np.hypot(sy, sx))


def gblur(c, s):
    r = int(3 * s) + 1
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / s) ** 2)
    k /= k.sum()
    p = np.pad(c, r, mode='edge')
    rows = sum(k[i] * p[:, i:i + c.shape[1]] for i in range(len(k)))[r:-r, :]
    p2 = np.pad(rows, ((r, r), (0, 0)), mode='edge')
    return sum(k[i] * p2[i:i + c.shape[0], :] for i in range(len(k)))


def fshift_x(c, dx):
    F = np.fft.fft2(c)
    fx = np.fft.fftfreq(c.shape[1])[None, :]
    return np.real(np.fft.ifft2(F * np.exp(-2j * np.pi * fx * dx))).astype(np.float32)


def measure(M, pts):
    sr, sb, shr, shb = [], [], [], []
    for y, x in pts:
        t = M[y - P // 2:y + P // 2, x - P // 2:x + P // 2]
        S, G = [], []
        for c in range(3):
            ch = t[..., c].astype(np.float64)
            gy, gx = grad2(ch)
            rng = np.percentile(ch, 98) - np.percentile(ch, 2)
            S.append(np.mean(gy[2:-2, 2:-2] ** 2 + gx[2:-2, 2:-2] ** 2) / max(rng, 1e-9) ** 2)
            G.append(np.hypot(gy, gx))
        sr.append(S[0] / S[1])
        sb.append(S[2] / S[1])
        shr.append(shift_of(G[1], G[0]))
        shb.append(shift_of(G[1], G[2]))
    return dict(S_R_over_G=float(np.median(sr)), S_B_over_G=float(np.median(sb)),
                red_shift_px=float(np.median(shr)), blue_shift_px=float(np.median(shb)))


def main(mdir, outp):
    ys, xs = slice(1200, 5200), slice(2400, 7400)
    M = {a: tifffile.imread('%s/%s/master.tiff' % (mdir, a))[ys, xs, :3].astype(np.float32) for a in ('asis', 'first')}
    L = M['first'] @ LUMA
    gy, gx = grad2(L)
    gm = np.hypot(gy, gx)
    subj = L > 0.15 * np.percentile(L[::4, ::4], 99)
    strong = np.argwhere((gm >= np.percentile(gm[subj], 99.5)) & subj)
    strong = strong[(strong[:, 0] > P) & (strong[:, 0] < L.shape[0] - P) & (strong[:, 1] > P) & (strong[:, 1] < L.shape[1] - P)]
    rng = np.random.default_rng(2)
    pts = strong[rng.choice(len(strong), size=min(4000, len(strong)), replace=False)]
    res = {'patches': int(len(pts))}
    for a in ('asis', 'first'):
        res[a] = measure(M[a], pts)
        print(a, res[a], flush=True)
    c = M['first'].copy()
    c[..., 0] = gblur(c[..., 0], 1.0)
    res['control_first_red_blur_1px'] = measure(c, pts)
    print('control blur', res['control_first_red_blur_1px'], flush=True)
    c = M['first'].copy()
    c[..., 0] = fshift_x(c[..., 0], 0.5)
    res['control_first_red_shift_0.5px'] = measure(c, pts)
    print('control shift', res['control_first_red_shift_0.5px'], flush=True)
    open(outp, 'w').write(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
