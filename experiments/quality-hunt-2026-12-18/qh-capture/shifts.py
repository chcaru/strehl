"""Where each group's first shot landed, against the first group of a reference run, at one focus
position (qh-capture, second pass, task 1: the furnace's effect on placement at 2.8x).

Member 1 of every group (same sensor-shift position), first green lattice, a central 2048 x 2048 crop of
the half-resolution lattice, Hann-windowed phase correlation with a parabolic sub-pixel peak; shifts
reported in sensor photosites (twice the lattice). Control: the reference frame against itself reads 0;
the spread of consecutive held groups is the floor a furnace phase is read against.

Usage: python -I shifts.py <archive_tool> <scratch_dir> <out.tsv> <label>=<run folder> ...
(the first group of the first run is the reference)
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy

tool, scratch, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
scratch.mkdir(parents=True, exist_ok=True)
N = 2048


def g1(path):
    with rawpy.imread(str(path)) as im:
        a = im.raw_image_visible.astype(np.float32).copy()
        pat = im.raw_pattern.copy()
    ys, xs = np.where(pat == 1)
    g = a[ys[0]::2, xs[0]::2]
    h, w = g.shape
    c = g[h // 2 - N // 2: h // 2 + N // 2, w // 2 - N // 2: w // 2 + N // 2]
    c = c - c.mean()
    win = np.outer(np.hanning(N), np.hanning(N))
    return np.fft.fft2(c * win)


def peak(F0, F1):
    R = F0 * np.conj(F1)
    R /= np.maximum(np.abs(R), 1e-9)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)

    def sub(v_m, v0, v_p):
        d = v_m - 2 * v0 + v_p
        return 0.0 if d == 0 else 0.5 * (v_m - v_p) / d
    dy = iy + sub(r[iy - 1, ix], r[iy, ix], r[(iy + 1) % N, ix])
    dx = ix + sub(r[iy, ix - 1], r[iy, ix], r[iy, (ix + 1) % N])
    dy = dy - N if dy > N / 2 else dy
    dx = dx - N if dx > N / 2 else dx
    return 2 * dx, 2 * dy, float(r.max())


ref = None
rows = []
for arg in sys.argv[4:]:
    label, run = arg.split("=", 1)
    files = sorted(Path(run).glob("frame-*.ARW.straw"))
    for gi in range(len(files) // 4):
        f = files[4 * gi]
        subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, check=True)
        raw = scratch / f.name[: -len(".straw")]
        F = g1(raw)
        raw.unlink()
        if ref is None:
            ref = F
            print("control: reference against itself", peak(ref, ref))
        dx, dy, q = peak(ref, F)
        rows.append((label, Path(run).name, gi, dx, dy, q))
        print(label, Path(run).name, gi, f"dx {dx:+.2f} dy {dy:+.2f} photosites, peak {q:.3f}", flush=True)
with out.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("label\trun\tgroup\tdx\tdy\tpeak\n")
    for r in rows:
        fh.write("\t".join(str(x) for x in r) + "\n")
