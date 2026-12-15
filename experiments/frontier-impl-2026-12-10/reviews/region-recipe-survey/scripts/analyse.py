"""Review of the region-recipe survey: the weevil as it was (asis) against as a first stack (first).

  python -I analyse.py <masters dir> <developed dir> <out dir>

Inputs: <masters>/<arm>/master.tiff (linear RGB float), <developed>/<arm>-dev.tiff (the photograph's saved edits by
`strehl develop`, SDR sRGB 16 bit). Writes numbers to <out>/numbers.json and crops to <out>/*.png.

1. Frame: phase correlation of the two developed lumas on 8 windows (expect 0 px).
2. Gain map: 64 px tiles of the subject (linear luma over 0.1 of its 99.9th percentile), green power in B2 0.15-0.30
   and B3 0.30-0.41 cycles/px, first over asis; percentiles over textured tiles (asis B2 power over its level floor
   x 30).
3. Colour at edges (what colour carry changes): at strong luma edges (Sobel magnitude, top 1 % of subject pixels,
   dilated 1 px, luma over 0.15 of the 99th percentile) the hue ratios r = R / (R+G+B), b = B / (R+G+B) minus their
   5 x 5 median: rms; the same in bright flat subject areas (the noise baseline). Control: the first arm with red
   moved 1 px and 0.5 px (Fourier) must read higher at edges than the first arm itself.
4. Rings at edges: along the luma gradient at the strongest edges, the dark side's lowest value 1 to 4 px out against
   its value 6 to 8 px out, over the edge's height (negative = an undershoot ring); median and 10th percentile.
   Control: the asis arm with a strong unsharp mask (amount 1.5, sigma 1 px) must read more negative.
5. Ground: the darkest 5 % of 64 px tiles by developed luma: mean and rms of the developed 8-bit level.
6. Web: each developed picture to 2546 px long edge (Mitchell, linear light) and the preset's sharpening (amount 0.5,
   radius 0.8 px, threshold 0.016 on sRGB-coded luma), SDR; green power in 0.06-0.15 and 0.15-0.30 cycles/px of the
   Web image on the same textured tiles (scaled), first over asis.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def srgb_to_lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def band_power(t, lo, hi):
    n = t.shape[0]
    f = np.fft.fftfreq(n)
    fr = np.hypot(f[:, None], f[None, :])
    w = np.outer(np.hanning(n), np.hanning(n))
    F = np.fft.fft2(w * (t - t.mean()))
    m = (fr >= lo) & (fr < hi)
    return float(np.sum(np.abs(F[m]) ** 2))


def phase_shift(a, b):
    A = np.fft.fft2(a - a.mean())
    B = np.fft.fft2(b - b.mean())
    R = B * np.conj(A)
    R /= np.maximum(np.abs(R), 1e-20)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)
    n = a.shape[0]
    return (iy - n if iy > n // 2 else iy), (ix - n if ix > n // 2 else ix)


def median5(x):
    from numpy.lib.stride_tricks import sliding_window_view
    p = np.pad(x, 2, mode='edge')
    return np.median(sliding_window_view(p, (5, 5)), axis=(-1, -2))


def sobel(L):
    gy = np.zeros_like(L)
    gx = np.zeros_like(L)
    gy[1:-1, 1:-1] = (L[2:, :-2] + 2 * L[2:, 1:-1] + L[2:, 2:] - L[:-2, :-2] - 2 * L[:-2, 1:-1] - L[:-2, 2:]) / 8
    gx[1:-1, 1:-1] = (L[:-2, 2:] + 2 * L[1:-1, 2:] + L[2:, 2:] - L[:-2, :-2] - 2 * L[1:-1, :-2] - L[2:, :-2]) / 8
    return gy, gx


def hue_fringe(M, edge, flat):
    """Robust (1.4826 x median absolute) deviation of chroma over luma, (R - G) / L and (B - G) / L, from its 5 x 5
    median, at edges and in flat areas; pixels whose own luma is under the mask's threshold are left out."""
    L = M @ LUMA
    ok = L > 0.05 * np.percentile(L[edge], 50)
    out = {}
    for name, c in (('r', 0), ('b', 2)):
        h = np.clip((M[..., c] - M[..., 1]) / np.maximum(L, 1e-6), -5, 5)
        d = np.abs(h - median5(h))
        out[name + '_edge'] = float(1.4826 * np.median(d[edge & ok]))
        out[name + '_flat'] = float(1.4826 * np.median(d[flat & ok]))
    return out


def fourier_shift_x(ch, dx):
    F = np.fft.fft2(ch)
    fx = np.fft.fftfreq(ch.shape[1])[None, :]
    return np.real(np.fft.ifft2(F * np.exp(-2j * np.pi * fx * dx)))


def ring(L, gy, gx, pts):
    vals = []
    H, W = L.shape
    for y, x in pts:
        g = np.hypot(gy[y, x], gx[y, x])
        if not g > 0:
            continue
        uy, ux = gy[y, x] / g, gx[y, x] / g  # towards brighter
        prof = []
        for t in range(-8, 9):
            yy, xx = int(round(y + t * uy)), int(round(x + t * ux))
            if not (0 <= yy < H and 0 <= xx < W):
                prof = None
                break
            prof.append(L[yy, xx])
        if prof is None:
            continue
        prof = np.array(prof)  # index 8 = the edge; 0..7 dark side
        dark_far = prof[0:3].mean()
        dark_near = prof[4:8].min()
        bright = prof[12:17].mean()
        height = bright - dark_far
        if height <= 0:
            continue
        vals.append((dark_near - dark_far) / height)
    v = np.array(vals)
    return dict(n=len(v), median=float(np.median(v)), p10=float(np.percentile(v, 10)), p1=float(np.percentile(v, 1)))


def mitchell(x):
    x = np.abs(x)
    B = C = 1.0 / 3.0
    return np.where(x < 1, ((12 - 9 * B - 6 * C) * x ** 3 + (-18 + 12 * B + 6 * C) * x ** 2 + (6 - 2 * B)) / 6,
                    np.where(x < 2, ((-B - 6 * C) * x ** 3 + (6 * B + 30 * C) * x ** 2 + (-12 * B - 48 * C) * x
                                     + (8 * B + 24 * C)) / 6, 0.0))


def resize_axis(a, n_out, axis):
    n_in = a.shape[axis]
    scale = n_in / n_out
    support = 2.0 * scale
    centres = (np.arange(n_out) + 0.5) * scale - 0.5
    k = int(np.ceil(support)) * 2 + 1
    left = np.floor(centres - support).astype(int) + 1
    idx = left[:, None] + np.arange(k)[None, :]
    w = mitchell((idx - centres[:, None]) / scale)
    w /= w.sum(1, keepdims=True)
    idx = np.clip(idx, 0, n_in - 1)
    a = np.moveaxis(a, axis, 0)
    out = np.zeros((n_out,) + a.shape[1:], np.float32)
    for j in range(k):
        out += w[:, j].reshape((-1,) + (1,) * (a.ndim - 1)).astype(np.float32) * a[idx[:, j]]
    return np.moveaxis(out, 0, axis)


def gaussian(radius):
    r = int(np.ceil(3 * radius))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / radius) ** 2)
    return k / k.sum()


def blur(img, k):
    r = len(k) // 2
    p = np.pad(img, r, mode='edge')
    rows = sum(k[i] * p[r:-r, i:i + img.shape[1]] for i in range(len(k)))
    p2 = np.pad(rows, ((r, r), (0, 0)), mode='edge')
    return sum(k[i] * p2[i:i + img.shape[0], :] for i in range(len(k)))


def web(dev_srgb):
    lin = srgb_to_lin(dev_srgb.astype(np.float32))
    H, W = lin.shape[:2]
    nh = int(round(H * 2546 / W))
    small = np.clip(resize_axis(resize_axis(lin, 2546, 1), nh, 0), 0, None)
    Y = small @ LUMA
    coded = lin_to_srgb(np.minimum(Y, 1))
    b = blur(coded, gaussian(0.8))
    detail = coded - b
    cored = np.sign(detail) * np.maximum(np.abs(detail) - 0.016, 0)
    target = srgb_to_lin(np.clip(coded + 0.5 * cored, 0, None))
    gain = np.where(Y > 1e-6, np.clip(target / np.maximum(Y, 1e-6), 0.5, 2.0), 1.0)
    gain = np.where(cored == 0, 1.0, gain)
    return lin_to_srgb(small * gain[..., None])


def main(mdir, ddir, odir):
    mdir, ddir, odir = pathlib.Path(mdir), pathlib.Path(ddir), pathlib.Path(odir)
    odir.mkdir(parents=True, exist_ok=True)
    res = {}
    dev = {a: tifffile.imread(str(ddir / ('%s-dev.tiff' % a)))[..., :3].astype(np.float32) / 65535 for a in ('asis', 'first')}
    Ld = {a: dev[a] @ LUMA for a in dev}
    H, W = Ld['asis'].shape
    # 1. frame
    shifts = []
    for y in range(1000, H - 1000, (H - 2000) // 2):
        for x in range(1500, W - 1500, (W - 3000) // 3):
            shifts.append(phase_shift(Ld['asis'][y:y + 512, x:x + 512], Ld['first'][y:y + 512, x:x + 512]))
    res['frame_shifts'] = shifts
    print('frame shifts', shifts, flush=True)
    # masters (linear)
    M = {a: tifffile.imread(str(mdir / a / 'master.tiff'))[..., :3].astype(np.float32) for a in ('asis', 'first')}
    L = {a: M[a] @ LUMA for a in M}
    top = np.percentile(L['first'][::8, ::8], 99.9)
    # 2. gain map
    T = 64
    rows = []
    for y in range(0, H - T, T):
        for x in range(0, W - T, T):
            la = L['asis'][y:y + T, x:x + T]
            if (la > 0.1 * top).mean() < 0.5:
                continue
            ga, gf = M['asis'][y:y + T, x:x + T, 1], M['first'][y:y + T, x:x + T, 1]
            rows.append((y, x, la.mean(), band_power(ga, .15, .30), band_power(ga, .30, .41), band_power(gf, .15, .30),
                         band_power(gf, .30, .41), band_power(ga, .06, .15)))
    R = np.array(rows)
    lvl = R[:, 2]
    floor = np.percentile(R[:, 3] / lvl ** 2, 5)
    tex = R[:, 3] / lvl ** 2 > 30 * floor
    g2 = R[tex, 5] / R[tex, 3]
    g3 = R[tex, 6] / R[tex, 4]
    res['gain'] = dict(tiles=int(len(R)), textured=int(tex.sum()),
                       B2=[float(np.percentile(g2, q)) for q in (10, 50, 90)],
                       B3=[float(np.percentile(g3, q)) for q in (10, 50, 90)])
    print('gain B2 p10/50/90', res['gain']['B2'], 'B3', res['gain']['B3'], 'of', tex.sum(), 'textured tiles', flush=True)
    # neutral place: the subject window with the most mid-band (B1) power in asis, 384 px
    best, bp = None, -1
    for y in range(0, H - 384, 128):
        for x in range(0, W - 384, 128):
            la = L['asis'][y:y + 384:4, x:x + 384:4]
            if (la > 0.1 * top).mean() < 0.8:
                continue
            p = band_power(M['asis'][y:y + 384, x:x + 384, 1], .06, .15) / max(la.mean(), 1e-6) ** 2
            if p > bp:
                best, bp = (y, x), p
    res['neutral_place'] = best
    # 3. colour at edges
    Lf = L['first']
    gy, gx = sobel(Lf)
    gm = np.hypot(gy, gx)
    subj = Lf > 0.15 * np.percentile(Lf[::8, ::8], 99)
    thr = np.percentile(gm[subj], 99)
    edge = (gm >= thr) & subj
    e2 = edge.copy()
    e2[1:, :] |= edge[:-1, :]
    e2[:-1, :] |= edge[1:, :]
    e2[:, 1:] |= edge[:, :-1]
    e2[:, :-1] |= edge[:, 1:]
    edge = e2 & subj
    flat = subj & (gm < np.percentile(gm[subj], 30))
    # work on a central region to keep memory and time modest
    ys, xs = slice(1200, 5200), slice(2400, 7400)
    sub = lambda a: a[ys, xs]
    E, Fm = sub(edge), sub(flat)
    res['fringe'] = {}
    for a in ('asis', 'first'):
        res['fringe'][a] = hue_fringe(sub(M[a]), E, Fm)
    pl = sub(M['first']).copy()
    pl[..., 0] = np.roll(pl[..., 0], 1, axis=1)
    res['fringe']['first_red_1px'] = hue_fringe(pl, E, Fm)
    pl = sub(M['first']).copy()
    pl[..., 0] = fourier_shift_x(pl[..., 0], 0.5)
    res['fringe']['first_red_0.5px'] = hue_fringe(pl, E, Fm)
    print('fringe', json.dumps(res['fringe']), flush=True)
    # 4. rings
    rng = np.random.default_rng(1)
    strong = np.argwhere(sub(gm >= np.percentile(gm[subj], 99.7)) & E)
    pts = strong[rng.choice(len(strong), size=min(4000, len(strong)), replace=False)]
    res['ring'] = {}
    for a in ('asis', 'first'):
        La = sub(L[a])
        gya, gxa = sobel(La)
        res['ring'][a] = ring(La, gya, gxa, pts)
    La = sub(L['asis'])
    us = La + 1.5 * (La - blur(La, gaussian(1.0)))
    gya, gxa = sobel(us)
    res['ring']['asis_unsharp_control'] = ring(us, gya, gxa, pts)
    print('ring', json.dumps(res['ring']), flush=True)
    # 5. ground (developed)
    gl = []
    for y in range(0, H - T, T):
        for x in range(0, W - T, T):
            gl.append((Ld['first'][y:y + T, x:x + T].mean(), y, x))
    gl.sort()
    dark = gl[:max(1, len(gl) // 20)]
    res['ground'] = {}
    for a in ('asis', 'first'):
        v = np.concatenate([Ld[a][y:y + T, x:x + T].ravel() for _, y, x in dark]) * 255
        res['ground'][a] = dict(mean=float(v.mean()), rms=float(v.std()), p999=float(np.percentile(v, 99.9)))
    print('ground', res['ground'], flush=True)
    del M, L
    # 6. Web
    webs = {a: web(dev[a]) for a in ('asis', 'first')}
    f = 2546 / W
    w1, w2 = [], []
    for y, x in R[tex, :2].astype(int):
        wy, wx = int(y * f), int(x * f)
        if wy + 32 > webs['asis'].shape[0] or wx + 32 > webs['asis'].shape[1]:
            continue
        a = webs['asis'][wy:wy + 32, wx:wx + 32] @ LUMA
        b = webs['first'][wy:wy + 32, wx:wx + 32] @ LUMA
        w1.append(band_power(b, .06, .15) / max(band_power(a, .06, .15), 1e-20))
        w2.append(band_power(b, .15, .30) / max(band_power(a, .15, .30), 1e-20))
    res['web'] = dict(B1=[float(np.percentile(w1, q)) for q in (10, 50, 90)],
                      B2=[float(np.percentile(w2, q)) for q in (10, 50, 90)], tiles=len(w1))
    print('web', res['web'], flush=True)
    for a in webs:
        np.save(odir / ('web-%s.npy' % a), (webs[a] * 255 + 0.5).astype(np.uint8))
    (odir / 'numbers.json').write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:4])
