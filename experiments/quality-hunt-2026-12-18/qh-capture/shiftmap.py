"""Local displacement between renders of the same capture, per 256 px tile (qh-capture, third pass: the
subsets' own alignment against the full stack's).

Green of each linear master; for every tile a 512 px window centred on it, phase correlation with a
parabolic peak; tiles whose correlation peak is under 0.05 (no structure) are left out. Prints the
displacement field's spread and writes a TSV of tiles; a list of (y, x) places prints their shifts.

Usage: python -I shiftmap.py <out.tsv> <ref master> <label>=<master> ... -- y,x [y,x ...]
"""
import sys

import numpy as np
import tifffile

args = sys.argv[1:]
cut = args.index("--") if "--" in args else len(args)
out, refp = args[0], args[1]
arms = [a.split("=", 1) for a in args[2:cut]]
places = [tuple(int(v) for v in p.split(",")) for p in args[cut + 1:]]
T, W = 256, 512


def green(p):
    return np.ascontiguousarray(tifffile.imread(p)[..., 1], dtype=np.float32)


def corr(a, b):
    n = a.shape[0]
    win = np.outer(np.hanning(n), np.hanning(n))
    R = np.fft.fft2((a - a.mean()) * win) * np.conj(np.fft.fft2((b - b.mean()) * win))
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)

    def sub(m, c, p):
        d = m - 2 * c + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d
    dy = iy + sub(r[iy - 1, ix], r[iy, ix], r[(iy + 1) % n, ix])
    dx = ix + sub(r[iy, ix - 1], r[iy, ix], r[iy, (ix + 1) % n])
    return (dy - n if dy > n / 2 else dy), (dx - n if dx > n / 2 else dx), float(r.max())


F = green(refp)
h, w = F.shape
rows = []
for lab, p in arms:
    X = green(p)
    field = {}
    for y0 in range(0, h - T + 1, T):
        for x0 in range(0, w - T + 1, T):
            cy, cx = y0 + T // 2, x0 + T // 2
            ya, xa = cy - W // 2, cx - W // 2
            if ya < 0 or xa < 0 or ya + W > h or xa + W > w:
                continue
            dy, dx, q = corr(F[ya:ya + W, xa:xa + W], X[ya:ya + W, xa:xa + W])
            if q < 0.05:
                continue
            field[(y0, x0)] = (dy, dx, q)
            rows.append((lab, y0, x0, dy, dx, q))
    v = np.array(list(field.values()))
    mag = np.hypot(v[:, 0], v[:, 1])
    print(f"{lab} against {refp}: tiles {len(v)}; dy p10..p90 {np.percentile(v[:, 0], 10):+.2f}..{np.percentile(v[:, 0], 90):+.2f}, "
          f"dx {np.percentile(v[:, 1], 10):+.2f}..{np.percentile(v[:, 1], 90):+.2f}; |shift| median {np.median(mag):.2f}, p90 {np.percentile(mag, 90):.2f}, max {mag.max():.2f} px")
    for (py, px) in places:
        k = (py // T * T, px // T * T)
        if k in field:
            dy, dx, q = field[k]
            print(f"  at ({py}, {px}): ({dy:+.2f}, {dx:+.2f}) px, peak {q:.2f}")
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("label\ty\tx\tdy\tdx\tpeak\n")
    for r in rows:
        fh.write("\t".join(str(x) for x in r) + "\n")
