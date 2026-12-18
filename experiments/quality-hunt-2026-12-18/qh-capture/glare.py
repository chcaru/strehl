"""Ground level against distance from the subject, on one RAW (qh-capture, lead 6: stray light).

Reads the green sites (mean of the two greens per 2x2 cell, black subtracted), masks the subject as
cells above `thresh` times the frame's 5th percentile level, and reports the median ground level in
rings of distance from the subject mask (in 2x2 cells), in DN, electrons per second and as a share of
the subject's median level. A ground lit evenly by the lamp gives a flat profile; lens glare or light
scattered from the subject onto the ground gives a profile that falls with distance.
The far ring is the reference. The control: the same rings drawn around a mask shifted into empty
ground (a placebo subject) must read flat.

Usage: python -I glare.py <raw.ARW> <gain_dn_per_e> <exposure_s> [thresh]
"""
import sys
import numpy as np
import rawpy
from scipy import ndimage as ndi

path, gain, t = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
thresh = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0
with rawpy.imread(path) as r:
    a = r.raw_image_visible.astype(np.float32).copy()
    pat = r.raw_pattern.copy()
    black = np.array(r.black_level_per_channel, dtype=np.float32)
h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
a = a[:h, :w]
gs = [a[dy::2, dx::2] - black[int(pat[dy, dx])] for dy in (0, 1) for dx in (0, 1) if int(pat[dy, dx]) in (1, 3)]
G = 0.5 * (gs[0] + gs[1])
# 4x4 cell blocks to tame noise for the mask
bh, bw = G.shape[0] // 4, G.shape[1] // 4
Gb = G[: bh * 4, : bw * 4].reshape(bh, 4, bw, 4).mean(axis=(1, 3))
floor = np.percentile(Gb, 5)
subj = Gb > thresh * max(floor, 0.5)
subj = ndi.binary_opening(subj, iterations=2)
subj = ndi.binary_dilation(subj, iterations=2)
dist = ndi.distance_transform_edt(~subj) * 4.0  # in 2x2 cells (one cell = one photosite quad)
subj_med = np.median(Gb[subj]) if subj.any() else float("nan")
edges = [0, 8, 16, 32, 64, 128, 256, 512, 1024, 4096]
print(f"file {path}; t {t} s; gain {gain} DN/e; subject share {subj.mean():.3f}; subject median {subj_med:.1f} DN")
print("ring (cells) | n blocks | ground median DN | e-/s | share of subject median | p25..p75 DN")
far = None
rows = []
for lo, hi in zip(edges[:-1], edges[1:]):
    m = (~subj) & (dist > lo) & (dist <= hi)
    if m.sum() < 50:
        continue
    v = Gb[m]
    med = float(np.median(v))
    rows.append((lo, hi, int(m.sum()), med, float(np.percentile(v, 25)), float(np.percentile(v, 75))))
for lo, hi, n, med, p25, p75 in rows:
    print(f"{lo:5d}-{hi:<5d} | {n:7d} | {med:8.2f} | {med / gain / t:8.2f} | {med / subj_med:.4f} | {p25:.2f}..{p75:.2f}")
# placebo: shift the subject mask by a quarter frame to the side with most ground
best = None
for dy, dx in [(0, bw // 3), (0, -bw // 3), (bh // 3, 0), (-bh // 3, 0)]:
    sm = np.roll(np.roll(subj, dy, axis=0), dx, axis=1)
    overlap = (sm & subj).mean()
    if best is None or overlap < best[0]:
        best = (overlap, dy, dx, sm)
_, dy, dx, sm = best
pd = ndi.distance_transform_edt(~sm) * 4.0
ground = ~subj & (dist > 128)
print(f"placebo: mask shifted ({dy},{dx}) blocks; rings over ground farther than 128 cells from the real subject")
for lo, hi in zip(edges[:-1], edges[1:]):
    m = ground & ~sm & (pd > lo) & (pd <= hi)
    if m.sum() < 50:
        continue
    print(f"  placebo {lo:5d}-{hi:<5d} | {int(m.sum()):7d} | {float(np.median(Gb[m])):8.2f}")
