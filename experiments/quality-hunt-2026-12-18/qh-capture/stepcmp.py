"""What the fold keeps when a close-up is shot at step 34 or 51 instead of 17 (qh-capture, second pass,
entry 06): renders of every second and every third plane of night 11's product stack against the stack
as shot, same build, same settings (render.py).

Linear masters, green. The arm is registered to the full render by phase correlation (central 4096 px),
then compared per 256 px tile in three difference-of-Gaussian bands (sigma 0.5/1, 1/2, 2/4 px, about
0.16-0.32, 0.08-0.16 and 0.04-0.08 cycles/px). "Kept" is the arm's band projected on the full render's,
over the full render's band power: sum(B_arm * B_full) / sum(B_full^2). Detail the arm lost between its
planes lowers it; noise the arm does not share with the full render does not raise it.

Ways it can be fooled: noise the arm shares with the full render (its frames are a subset of the full
render's) raises "kept" on tiles where noise dominates, so the subject's detailed tiles are reported apart
from the ground. A misregistration lowers it in the fine band (the registration's residual is printed).
Control that must fail: the full render blurred by a Gaussian of 0.7 px, as an arm, must lose clearly in
the fine band; the full render against itself reads 1.

Usage: python -I stepcmp.py <full master.tiff> <out.txt> <label>=<arm master.tiff> ...
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

full_path, out = sys.argv[1], sys.argv[2]
arms = [a.split("=", 1) for a in sys.argv[3:]]
T = 256
BANDS = [(0.5, 1.0), (1.0, 2.0), (2.0, 4.0)]


def green(p):
    a = tifffile.imread(p)
    return np.ascontiguousarray(a[..., 1], dtype=np.float32)


def shift_of(a, b, n=4096):
    h, w = a.shape
    y0, x0 = h // 2 - n // 2, w // 2 - n // 2
    A = np.fft.fft2(a[y0:y0 + n, x0:x0 + n] * np.outer(np.hanning(n), np.hanning(n)))
    B = np.fft.fft2(b[y0:y0 + n, x0:x0 + n] * np.outer(np.hanning(n), np.hanning(n)))
    R = A * np.conj(B)
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)

    def sub(m, c, p):
        d = m - 2 * c + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d
    dy = iy + sub(r[iy - 1, ix], r[iy, ix], r[(iy + 1) % n, ix])
    dx = ix + sub(r[iy, ix - 1], r[iy, ix], r[iy, (ix + 1) % n])
    return (dy - n if dy > n / 2 else dy), (dx - n if dx > n / 2 else dx)


def bands(x):
    return [ndi.gaussian_filter(x, s1) - ndi.gaussian_filter(x, s2) for s1, s2 in BANDS]


def tiles(x):
    h, w = x.shape[0] // T, x.shape[1] // T
    return x[: h * T, : w * T].reshape(h, T, w, T)


F = green(full_path)
Fb = bands(F)
lvl = tiles(F).mean(axis=(1, 3))
fine = tiles(Fb[0] ** 2).mean(axis=(1, 3))
ground = lvl < np.percentile(lvl, 20)
subj = lvl > 4 * np.percentile(lvl, 10)
detailed = subj & (fine > np.percentile(fine[subj], 70))
lines = [f"full {full_path}; tiles {lvl.size}, subject {int(subj.sum())}, detailed {int(detailed.sum())}, ground {int(ground.sum())}"]


def local_shift(a, b):
    """Shift of b against a for one window, phase correlation with a parabolic peak (pixels)."""
    n = a.shape[0]
    win = np.outer(np.hanning(n), np.hanning(n))
    A = np.fft.fft2((a - a.mean()) * win)
    B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B)
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)

    def sub(m, c, p):
        d = m - 2 * c + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d
    dy = iy + sub(r[iy - 1, ix], r[iy, ix], r[(iy + 1) % n, ix])
    dx = ix + sub(r[iy, ix - 1], r[iy, ix], r[iy, (ix + 1) % n])
    return (dy - n if dy > n / 2 else dy), (dx - n if dx > n / 2 else dx), float(r.max())


def fshift(x, dy, dx):
    """Sub-pixel shift by the Fourier theorem (no interpolation blur)."""
    ky = np.fft.fftfreq(x.shape[0])[:, None]
    kx = np.fft.fftfreq(x.shape[1])[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(x) * np.exp(-2j * np.pi * (ky * dy + kx * dx))))


def compare(label, X):
    """Per tile: register the arm locally (a 512 px window centred on the tile, phase correlation on the
    green itself), shift its bands by the Fourier theorem, then project. The local registration absorbs
    the arm's own geometry (its alignment reference and scale differ from the full render's)."""
    h, w = F.shape
    th, tw = h // T, w // T
    kept = np.full((3, th, tw), np.nan)
    powr = np.full((3, th, tw), np.nan)
    shifts = []
    Xb = bands(X)
    M = 128
    for ty in range(th):
        for tx in range(tw):
            y0, x0 = ty * T, tx * T
            ya, xa = max(0, y0 - M), max(0, x0 - M)
            yb, xb_ = min(h, y0 + T + M), min(w, x0 + T + M)
            if yb - ya < T + 2 * M or xb_ - xa < T + 2 * M:
                continue
            dy, dx, q = local_shift(F[ya:yb, xa:xb_], X[ya:yb, xa:xb_])
            if abs(dy) > 20 or abs(dx) > 20:
                continue
            shifts.append((dy, dx, q))
            for i in range(3):
                fb = Fb[i][ya:yb, xa:xb_]
                xs = fshift(Xb[i][ya:yb, xa:xb_], dy, dx)
                fc = fb[M:M + T, M:M + T]
                xc = xs[M:M + T, M:M + T]
                den = float((fc * fc).sum())
                kept[i, ty, tx] = float((fc * xc).sum()) / max(den, 1e-12)
                powr[i, ty, tx] = float((xc * xc).sum()) / max(den, 1e-12)
    sh = np.array(shifts)
    parts = [f"{label}: local shifts median ({np.median(sh[:, 0]):+.2f}, {np.median(sh[:, 1]):+.2f}) px, "
             f"spread (p10-p90) dy {np.percentile(sh[:, 0], 10):+.2f}..{np.percentile(sh[:, 0], 90):+.2f}, "
             f"dx {np.percentile(sh[:, 1], 10):+.2f}..{np.percentile(sh[:, 1], 90):+.2f}; tiles {len(sh)}"]
    per = []
    for i in range(3):
        k, p = kept[i], powr[i]
        d = detailed & np.isfinite(k)
        sj = subj & np.isfinite(k)
        g = ground & np.isfinite(k)
        per.append(k)
        parts.append(f"  band {i} (sigma {BANDS[i][0]}/{BANDS[i][1]}): kept detailed median {np.median(k[d]):.3f} "
                     f"(p10 {np.percentile(k[d], 10):.3f}), subject {np.median(k[sj]):.3f}, ground {np.median(k[g]):.3f}; "
                     f"power ratio detailed {np.median(p[d]):.3f}, ground {np.median(p[g]):.3f}")
    return parts, per


for label, X in [("control: full against itself", F), ("control: full blurred 0.7 px", ndi.gaussian_filter(F, 0.7))]:
    lines += compare(label, X)[0]
worst = {}
for label, path in arms:
    parts, per = compare(label, green(path))
    lines += parts
    k = per[0].copy()
    k[~detailed | ~np.isfinite(k)] = np.inf
    idx = np.argsort(k, axis=None)[:5]
    worst[label] = [(int(i // k.shape[1]) * T, int(i % k.shape[1]) * T, float(k.flat[i])) for i in idx]
    lines.append(f"  fine band, five detailed tiles that lost most (y, x, kept): {worst[label]}")
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("\n".join(lines))
