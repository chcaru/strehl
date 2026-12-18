"""Repeat-series reader (lane qh-raw, second pass): every frame of one or more capture folders shot at one
focus position. Per frame:
- the whole-active-area mean per colour lattice (black removed) and the mean over a fixed lit, unclipped
  mask (from the first frame of member 1, 16 x 16 lattice bins between 3 % and 70 % of full scale);
- the same over a 6 x 6 grid of regions of that mask (per colour), so a level change can be split into a
  whole-frame gain, a spatial pattern and a colour change;
- the shift against the first frame of the same member (same sensor position), green lattice, phase
  correlation with a parabolic sub-pixel peak, on the central 2048 x 2048 lattice crop: in lattice px
  (x 2 = sensor px). Control: a frame against itself shifted by a known amount.
Usage: python series.py OUT.csv DIR...
"""
import csv
import os
import sys

import numpy as np

import rawio

BIN = 16
GRID = 6
OFF = ((0, 0), (0, 1), (1, 0), (1, 1))
CH = ("R", "G1", "G2", "B")


def lattices(path):
    a, info = rawio.read_tiff(path)
    act, _ = rawio.active(a, info)
    return [act[dy::2, dx::2].astype(np.float32) - 512 for dy, dx in OFF], [act[dy::2, dx::2] for dy, dx in OFF]


def binm(x, b=BIN):
    h, w = x.shape[0] // b * b, x.shape[1] // b * b
    return x[:h, :w].reshape(h // b, b, w // b, b).mean(axis=(1, 3))


def phase_shift(a, b):
    """Shift of b relative to a (b(x) = a(x - s)), parabolic sub-pixel peak."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * win)
    B = np.fft.fft2((b - b.mean()) * win)
    R = B * np.conj(A)
    R /= np.abs(R) + 1e-12
    c = np.fft.ifft2(R).real
    i, j = np.unravel_index(np.argmax(c), c.shape)
    def sub(m1, m0, p1):
        d = m1 - 2 * m0 + p1
        return 0.5 * (m1 - p1) / d if d < 0 else 0.0
    n0, n1 = c.shape
    dy = i + sub(c[(i - 1) % n0, j], c[i, j], c[(i + 1) % n0, j])
    dx = j + sub(c[i, (j - 1) % n1], c[i, j], c[i, (j + 1) % n1])
    if dy > n0 / 2: dy -= n0
    if dx > n1 / 2: dx -= n1
    return dx, dy


out = sys.argv[1]
rows = []
mask = None
regions = None
refs = {}
for d in sys.argv[2:]:
    fi = rawio.frame_index(d)
    for gi, n in enumerate(sorted(fi)):
        v = fi[n]
        p = rawio.restore(os.path.join(d, n + ".straw"), os.path.join(rawio.TMP, "series-" + os.path.basename(d.rstrip("/\\"))))
        L, raw = lattices(p)
        os.remove(p)
        if mask is None:
            gb = binm((L[1] + L[2]) / 2)
            mx = binm(np.maximum(raw[1], raw[2]).astype(np.float32), BIN)
            mask = (gb > 0.03 * 14848) & (gb < 0.7 * 14848)
            hh, ww = mask.shape
            yy, xx = np.mgrid[0:hh, 0:ww]
            regions = (yy * GRID // hh) * GRID + (xx * GRID // ww)
        r = dict(run=os.path.basename(d), frame=n, member=v["member"], group=v["group"], shutter=v["shutter_s"],
                 iso=v["iso"], focus=v["focus"], t=v["t_ms"] / 1000 + (v["cam_s"] or 0))
        for c, cn in enumerate(CH):
            r[f"{cn}_all"] = float(L[c].mean())
            b = binm(L[c])
            r[f"{cn}_lit"] = float(b[mask].mean())
            for k in range(GRID * GRID):
                sel = mask & (regions == k)
                r[f"{cn}_r{k}"] = float(b[sel].mean()) if sel.sum() > 20 else float("nan")
        g = L[1]
        h, w = g.shape
        crop = g[h // 2 - 1024:h // 2 + 1024, w // 2 - 1024:w // 2 + 1024].astype(np.float64)
        key = (v["member"], v["shutter_s"], v["iso"])
        if key not in refs:
            refs[key] = crop
            sx, sy = phase_shift(crop, np.roll(crop, (1, 0), axis=(0, 1)))  # control: +1 px in y
            r["ctrl_dx"], r["ctrl_dy"] = round(sx, 3), round(sy, 3)
        dx, dy = phase_shift(refs[key], crop)
        r["dx"], r["dy"] = round(dx, 4), round(dy, 4)
        rows.append(r)
        print(f"{n} m{v['member']} {v['shutter_s']}s iso{v['iso']} G_lit {r['G1_lit']:.1f} dx {dx:+.3f} dy {dy:+.3f}", flush=True)
with open(out, "w", newline="") as f:
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    w = csv.DictWriter(f, fieldnames=keys)
    w.writeheader()
    w.writerows(rows)
print("wrote", out, len(rows))
