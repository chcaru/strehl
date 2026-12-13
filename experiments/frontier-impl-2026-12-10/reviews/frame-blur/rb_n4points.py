"""Review of rig night 4: a second, spectrum-free measure of the kept blocks (C7 still, F-on 2 furnace running).

  python rb_n4points.py <codec exe> <out.json> <ref folder> <folder> [<folder> ...]

- Reference image: the per-pixel median of member 1 of each group of the reference block (first green lattice,
  black subtracted; native lattice pixels).
- Points: isolated bright points on that image (local maxima of a 3 x 3 mean with no brighter one within 12 px,
  at least 25 times the temporal noise above the median of a ring 9 to 12 px, no clipped site within 8 px, 60 px
  from the edges); the 150 strongest.
- Per frame: its shift against the reference by phase correlation of the central 1024 px (sub-pixel by a parabola),
  then at each point (moved by the rounded shift) the second moments over the disc of radius 8 after the ring's
  median is subtracted (negative values set to zero): sxx, syy, sxy in lattice px squared.
- Per frame against the reference image (the same moments at the same points): the median over points of the
  differences d_xx, d_yy, d_xy. A smear adds a covariance u u^T L^2 / 12 (u its direction, L its length): its
  direction is 0.5 atan2(2 d_xy, d_xx - d_yy) in degrees from the image x axis (90 = along the sensor's columns; the
  same convention as rb_analyse.direction), its length sqrt(12 lambda_max) lattice px, reported in photosites (x 2).
  The disc truncates long smears, so lengths over about 8 photosites are low.
"""
import json
import pathlib
import sys
import tempfile
import subprocess

import numpy as np
import rawpy
from scipy.ndimage import binary_dilation, maximum_filter, uniform_filter

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_measure  # noqa: E402  (identity only)

TMP = pathlib.Path('C:/strehl-scratch/impl/review-blur/tmp')
R_IN, R_OUT = 8, (9, 12)
yy, xx = np.mgrid[-12:13, -12:13]
RR = np.hypot(yy, xx)
DISC = RR <= R_IN
RING = (RR >= R_OUT[0]) & (RR <= R_OUT[1])


def green(codec, path):
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as r:
            raw = r.raw_image_visible.copy()
            pat = r.raw_pattern.copy()
            desc = r.color_desc.decode()
            black = float(np.mean(r.black_level_per_channel))
            white = float(r.white_level)
        arw.unlink()
    for dy in range(2):
        for dx in range(2):
            if desc[pat[dy, dx]] == 'G':
                return raw[dy::2, dx::2].astype(np.float32) - black, 0.98 * (white - black)


def centre(g, n=1024):
    h, w = g.shape
    c = g[h // 2 - n // 2:h // 2 + n // 2, w // 2 - n // 2:w // 2 + n // 2].astype(np.float64)
    c = c - c.mean()
    return c * np.outer(np.hanning(n), np.hanning(n))


def shift(a, b):
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    r = A * np.conj(B)
    r /= np.maximum(np.abs(r), 1e-12)
    c = np.fft.ifft2(r).real
    n = c.shape[0]
    iy, ix = np.unravel_index(np.argmax(c), c.shape)

    def sub(v0, v1, v2):
        den = v0 - 2 * v1 + v2
        return 0.0 if den == 0 else 0.5 * (v0 - v2) / den
    dy = iy + sub(c[(iy - 1) % n, ix], c[iy, ix], c[(iy + 1) % n, ix])
    dx = ix + sub(c[iy, (ix - 1) % n], c[iy, ix], c[iy, (ix + 1) % n])
    return (dy - n if dy > n / 2 else dy), (dx - n if dx > n / 2 else dx)


def moments(img, y, x):
    cut = img[y - 12:y + 13, x - 12:x + 13].astype(np.float64)
    if cut.shape != (25, 25):
        return None
    bg = np.median(cut[RING])
    v = np.where(DISC, np.maximum(cut - bg, 0.0), 0.0)
    t = v.sum()
    if t <= 0:
        return None
    cy, cx = (v * yy).sum() / t, (v * xx).sum() / t
    return ((v * (xx - cx) ** 2).sum() / t, (v * (yy - cy) ** 2).sum() / t, (v * (xx - cx) * (yy - cy)).sum() / t)


def frames(folder):
    ident = rb_measure.identity(folder)
    rows = [dict(name=k, **v) for k, v in ident.items() if (folder / k).exists() and v['tier'] == 'base']
    return sorted(rows, key=lambda r: (r['ordinal'], r['member'] or 0))


def main():
    codec, outp, ref = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    TMP.mkdir(parents=True, exist_ok=True)
    rr = frames(ref)
    firsts = [r for r in rr if r['member'] == 1]
    imgs = []
    top = None
    for r in firsts:
        g, top = green(codec, ref / r['name'])
        imgs.append(g)
    M = np.median(np.stack(imgs), axis=0)
    d = (imgs[0] - imgs[1]) / np.sqrt(2)
    dark = M < np.percentile(M, 25)
    noise = 1.4826 * float(np.median(np.abs(d[dark] - np.median(d[dark]))))
    clip = binary_dilation(np.max(np.stack(imgs), 0) >= top, iterations=8)
    del imgs
    s = uniform_filter(M, 3)
    mx = maximum_filter(s, size=25)
    h, w = M.shape
    ys, xs = np.where((s == mx) & ~clip)
    keep = (ys >= 60) & (ys < h - 60) & (xs >= 60) & (xs < w - 60)
    cand = []
    for y, x in zip(ys[keep], xs[keep]):
        cut = M[y - 12:y + 13, x - 12:x + 13]
        amp = M[y, x] - np.median(cut[RING])
        if amp >= 25 * noise:
            cand.append((float(amp), int(y), int(x)))
    cand.sort(reverse=True)
    pts = [(y, x) for _, y, x in cand[:150]]
    ref_m = [moments(M, y, x) for y, x in pts]
    cM = centre(M)
    out = dict(ref=str(ref), points=len(pts), noise=noise, frames=[])
    for folder in map(pathlib.Path, sys.argv[3:]):
        for r in frames(folder):
            g, _ = green(codec, folder / r['name'])
            sy, sx = shift(centre(g), cM)
            iy, ix = int(round(sy)), int(round(sx))
            dd = []
            for (y, x), m0 in zip(pts, ref_m):
                m = moments(g, y + iy, x + ix)
                if m is None or m0 is None:
                    continue
                dd.append([m[0] - m0[0], m[1] - m0[1], m[2] - m0[2]])
            dd = np.array(dd)
            dxx, dyy, dxy = (float(v) for v in np.median(dd, axis=0))
            lam = np.linalg.eigvalsh(np.array([[dxx, dxy], [dxy, dyy]]))
            th = float(0.5 * np.degrees(np.arctan2(2 * dxy, dxx - dyy)) % 180)
            out['frames'].append(dict(stack=folder.name, frame=r['name'], group=r['group'], member=r['member'],
                                      t_ms=r['t_ms'], shift_yx=[sy, sx], n=len(dd), d_xx=dxx, d_yy=dyy, d_xy=dxy,
                                      theta=th, L_photosites=2 * float(np.sqrt(12 * max(lam[-1], 0.0))),
                                      across=2 * float(np.sqrt(12 * max(lam[0], 0.0)))))
            print(folder.name, r['name'], round(th, 1), round(out['frames'][-1]['L_photosites'], 2), flush=True)
    outp.write_text(json.dumps(out))


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    main()
