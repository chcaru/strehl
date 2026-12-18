"""Review of qh-raw: ripple bands in short exposures (rig night 11 `F`), by a second statistic.

Per member index, the scene reference is the median of that member's 1/8 s frames (4 groups). For every
frame: per row of the green lattice (G1), the sum of the frame over the sum of the reference over the lit
sites (the 1/8 s reference over 5 DN; rows with fewer than 500 such sites interpolated), normalised to its
median, detrended by a cubic in the row, Hann-windowed, and its discrete Fourier amplitude read at
every frequency from 6 to 40 cycles per frame height (zero-padded x8). Reported: the peak amplitude between
10 and 14.5 cycles (in % of the level, corrected for the window's gain) and the median amplitude between
20 and 40 (the null). Control first: a 1/8 s frame against the others, and the same frame with a planted
band of 0.5 % at 12.1 cycles (multiplied into the raw samples above black).

Usage: python ripple_review.py OUT.txt
"""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio_review as rio  # noqa: E402

F = "C:/strehl-scratch/impl/rig/caps/night11/F"
out = open(sys.argv[1], "w")


def log(s):
    print(s)
    out.write(s + "\n")
    out.flush()


frames = []
for st in sorted(glob.glob(F + "/stack-*")):
    for name, v in rio.frame_index(st).items():
        frames.append((v["shutter_s"], v["member"], v["ordinal"], os.path.join(st, name + ".straw")))


def g1(path):
    a, info = rio.read_straw(path)
    act, _ = rio.active(a, info)
    return act[0::2, 1::2].astype(np.float32) - float(np.mean(info["black"]))


def spectrum(prof):
    n = len(prof)
    y = np.arange(n) / n
    c = np.polyfit(y, prof, 3)
    r = (prof - np.polyval(c, y)) * np.hanning(n)
    pad = 8
    f = np.fft.rfft(r, n * pad)
    freqs = np.fft.rfftfreq(n * pad, d=1.0 / n)  # cycles per frame height
    amp = 2 * np.abs(f) / np.hanning(n).sum()
    return freqs, amp


def measure(img, ref, mask):
    num = np.where(mask, img, 0).sum(axis=1)
    den = np.where(mask, ref, 0).sum(axis=1)
    ok = (mask.sum(axis=1) >= 500) & (den > 0)
    prof = np.where(ok, num / np.where(den > 0, den, 1), np.nan)
    prof = prof / np.nanmedian(prof)
    prof = np.interp(np.arange(len(prof)), np.nonzero(ok)[0], prof[ok])
    f, a = spectrum(prof)
    band = (f >= 10) & (f <= 14.5)
    null = (f >= 20) & (f <= 40)
    i = np.argmax(np.where(band, a, -1))
    return 100 * a[i], f[i], 100 * np.median(a[null])


refs = {}
for m in (1, 2, 3, 4):
    fs = sorted(p for s, mm, o, p in frames if abs(s - 0.125) < 1e-6 and mm == m)
    stack = np.stack([g1(p) for p in fs])
    refs[m] = (np.median(stack, 0), fs, stack)
    log(f"member {m}: reference from {len(fs)} 1/8 s frames")
# Controls on member 1.
ref1, fs1, st1 = refs[1]
others = np.median(st1[1:], 0)
mask = others > 5
log(f"lit mask: {mask.mean():.3f} of the lattice; rows with 500 or more lit sites {(mask.sum(1) >= 500).mean():.3f}")
a0, f0, n0 = measure(st1[0], others, mask)
yy = np.arange(st1.shape[1])[:, None] / st1.shape[1]
planted = st1[0] * (1 + 0.005 * np.sin(2 * np.pi * 12.1 * yy + 0.7))
a1, f1, n1 = measure(planted, others, mask)
log(f"control: a 1/8 s frame against the others {a0:.3f} % at {f0:.2f} (null {n0:.3f} %); planted 0.500 % at "
    f"12.1 reads {a1:.3f} % at {f1:.2f} (null {n1:.3f} %)")
del st1
for sh in sorted({s for s, _, _, _ in frames}):
    res = []
    for s, m, o, p in sorted(frames):
        if abs(s - sh) > 1e-9:
            continue
        ref = refs[m][0]
        mk = ref > 5
        res.append(measure(g1(p), ref, mk))
    r = np.array(res)
    log(f"1/{1 / sh:.0f} s: {len(r)} frames; band median {np.median(r[:, 0]):.3f} % (p10 {np.percentile(r[:, 0], 10):.3f}, "
        f"p90 {np.percentile(r[:, 0], 90):.3f}) at {np.median(r[:, 1]):.2f} cycles; null {np.median(r[:, 2]):.3f} %")
out.close()
