"""Row banding from the lamp's ripple in short exposures, rebuilt with controls (rig night 11 `F`: 4 four-shot
groups at each of 1/8, 1/25, 1/30, 1/50, 1/60, 1/100, 1/125, 1/250 s at one position, ISO 100).

Scene removed by a reference of the same member (same sensor position): the mean of the 1/8 s frames of that
member (15 ripple periods, flat), scaled. Per frame: per green-lattice row, the mean over a fixed lit mask
(reference above 25 % of its p99) of frame / reference; the profile over its median, a cubic over rows
removed (whole-frame level and slow gradients); then a least-squares sinusoid at the frequency (10 to 14.5
cycles per frame height, 0.02 steps) that fits best: amplitude and frequency. The null is the same fit
searched at 20 to 30 cycles. Controls, run first: (1) flat: a 1/8 s frame of one group against the
reference built without it must read the null; (2) planted: the same frame multiplied by 1 + 0.5 % sin(2 pi 12.1
y / H) must read 0.5 % at 12.1. Units: % of the level, peak amplitude.
Usage: python banding2.py OUT.tsv DIR(1/8 s) DIR...
"""
import os
import sys

import numpy as np

import rawio

out, ref_dir, dirs = sys.argv[1], sys.argv[2], sys.argv[3:]


def greens(d, n):
    p = rawio.restore(os.path.join(d, n + ".straw"), os.path.join(rawio.TMP, "band-" + os.path.basename(d)))
    a, info = rawio.read_tiff(p)
    os.remove(p)
    act, _ = rawio.active(a, info)
    return (act[0::2, 1::2].astype(np.float64) + act[1::2, 0::2]) / 2 - 512


def frames(d):
    fi = rawio.frame_index(d)
    return sorted(fi.items())


ref_frames = frames(ref_dir)
refs = {}
for n, v in ref_frames:
    refs.setdefault(v["member"], []).append((n, greens(ref_dir, n)))
mask = None


def fit(profile, lo, hi):
    profile, good = profile
    H = len(profile)
    y = (np.arange(H) / H)[good]
    p = profile[good]
    best = (0, 0)
    for f in np.arange(lo, hi, 0.02):
        A = np.stack([np.sin(2 * np.pi * f * y), np.cos(2 * np.pi * f * y)], 1)
        c, *_ = np.linalg.lstsq(A, p, rcond=None)
        amp = np.hypot(*c)
        if amp > best[0]:
            best = (amp, f)
    return best


def profile(frame, ref):
    global mask
    if mask is None:
        mask = ref > 0.25 * np.percentile(ref, 99)
    num = (frame * mask).sum(1)
    den = (ref * mask).sum(1)
    ok = mask.sum(1) > 200
    r = np.where(ok, num / np.maximum(den, 1e-9), np.nan)
    rows = np.arange(len(r))
    good = ~np.isnan(r)
    r = r / np.nanmedian(r)
    c = np.polyfit(rows[good] / len(r), r[good], 3)
    resid = r - np.polyval(c, rows / len(r))
    resid[~good] = 0
    return resid, good


lines = ["shutter\tframe\tmember\tperiods_120Hz\tamp_pct\tfreq_cyc_per_height\tnull_amp_pct\tnull_freq"]
# controls on the 1/8 s set
m1 = refs[1]
test_n, test = m1[0]
others = np.mean([g for n, g in m1[1:]], axis=0)
flat = profile(test * others.mean() / test.mean(), others)
a, f = fit(flat, 10, 14.5); na, nf = fit(flat, 20, 30)
lines.append(f"control-flat\t{test_n}\t1\t15\t{100 * a:.4f}\t{f:.2f}\t{100 * na:.4f}\t{nf:.2f}")
H = test.shape[0]
plant = test * (1 + 0.005 * np.sin(2 * np.pi * 12.1 * np.arange(H) / H))[:, None]
pp = profile(plant, others)
a, f = fit(pp, 10, 14.5); na, nf = fit(pp, 20, 30)
lines.append(f"control-plant-0.5%\t{test_n}\t1\t15\t{100 * a:.4f}\t{f:.2f}\t{100 * na:.4f}\t{nf:.2f}")
print("\n".join(lines), flush=True)
refmean = {m: np.mean([g for n, g in lst], axis=0) for m, lst in refs.items()}
for d in [ref_dir] + dirs:
    for n, v in frames(d):
        g = greens(d, n)
        pr = profile(g, refmean[v["member"]])
        a, f = fit(pr, 10, 14.5)
        na, nf = fit(pr, 20, 30)
        sh = v["shutter_s"]
        line = f"{sh:.5g}\t{n}\t{v['member']}\t{sh * 120:.2f}\t{100 * a:.4f}\t{f:.2f}\t{100 * na:.4f}\t{nf:.2f}"
        lines.append(line)
        print(line, flush=True)
open(out, "w").write("\n".join(lines) + "\n")
