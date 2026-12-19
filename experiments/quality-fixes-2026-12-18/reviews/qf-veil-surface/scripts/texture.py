"""Review qf-review-veil-surface, attack 1: does the composite's eye margin match the eye's own frames in level AND
texture, or only in the common-edge measure?

    python -I texture.py <dump prefix> <region> <composite npz> <out.json> [ey0 ey1 ex0 ex1]

Defaults: the close-up's eye rows 2050-2125, edge search columns 350-380 (plane px), as measure_common.py.
Reference: the lane's own (measure_common.py): the fold rebuilt from the eye's frames chosen by evidence. Edges found
per row on the reference (veil_profile.profile_rows), every array read at the same places. Zones on the eye side,
master px from the edge: A 8-24, B 24-48, C 48-80, and the interior 100-150 (the baseline). For each array and zone:
- level: mean over the zone / the reference's mean there;
- texture: band-pass (difference of Gaussians, plane-px sigma 0.5-1, 1-2, 2-4) rms over the zone / the reference's,
  and the correlation of the band-pass with the reference's (1 = the same texture in the same places).
Arrays: today's rebuild, the composite, the eye's own frame at the evidence peak, and two planted controls:
- FLAT: today with the zone A-C replaced by the reference's Gaussian (sigma 4 plane px) low-pass: the right level
  and no fine texture. The common-edge measure must pass it (that is the direction the measure can be fooled);
  the texture readings must fail it;
- RATIO: today x (ref low-pass / today low-pass), sigma 4 plane px: the right level with today's texture scaled.
"""
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

HERE = pathlib.Path(__file__).resolve().parent
LANE = HERE.parents[2] / 'qf-veil-surface' / 'scripts'
sys.path.insert(0, str(HERE.parents[2] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402
from veil_profile import common_edge, profile_rows  # noqa: E402

prefix, region, zp, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
ey0, ey1, ex0, ex1 = map(int, sys.argv[5:9]) if len(sys.argv) > 8 else (2050, 2125, 350, 380)
d = DL.Dump(prefix, region)
c0 = d.meta[0]['cut']
ax0, ay0 = c0[0], c0[1]
fr = np.array(d.frames)
c1 = d.meta[1]['cut']
ev = d.stack(1, 'ev').astype(np.float64)
by0, by1 = ey0 // 2 - c1[1], ey1 // 2 - c1[1]
bx0, bx1 = (ex0 - 75) // 2 - c1[0], (ex0 - 50) // 2 - c1[0]
prof = ev[:, by0:by1, bx0:bx1].mean((1, 2))
del ev
ok = np.where(prof >= 0.5 * prof.max())[0]
lo, hi = int(fr[ok.min()]), int(fr[ok.max()])
peak = int(fr[int(np.argmax(prof))])


def fuse(mask):
    out = {}
    for k in d.levels:
        num = den = tl = 0.0
        for i, f in enumerate(d.frames):
            l = d.load(f, k, 'l').astype(np.float64)
            tl = tl + l
            if mask[i]:
                w = d.load(f, k, 'w').astype(np.float64)
                num = num + w * l
                den = den + w
        out[k] = np.where(den > 0, num / np.where(den > 0, den, 1), tl / len(fr))
    return DL.collapse(d, out)


ref = fuse((fr >= lo) & (fr <= hi))
z = np.load(zp)
assert list(z['cut0']) == list(c0)
today, arm = z['today'].astype(np.float64), z['arm'].astype(np.float64)
single = DL.single_frame(d, peak)
# edges on the reference, rows ey0..ey1
rows = [ref[y - ay0, ex0 - ax0 - 80:ex1 - ax0 + 15] for y in range(ey0, ey1)]
_, edges = profile_rows(rows, ex0, ex1, 0.5)
edges = edges.astype(int)
zones = {'A_8_24': (8, 24), 'B_24_48': (24, 48), 'C_48_80': (48, 80), 'interior_100_150': (100, 150)}
masks = {}
for nm, (a, b) in zones.items():
    mk = np.zeros(ref.shape, bool)
    for y, e in zip(range(ey0, ey1), edges):
        c = e - ax0
        mk[y - ay0, c - b // 2:c - a // 2] = True
    masks[nm] = mk
band = masks['A_8_24'] | masks['B_24_48'] | masks['C_48_80']
refl = gaussian_filter(ref, 4)
flat = today.copy()
flat[band] = refl[band]
ratio = today * gaussian_filter(ref, 4) / np.maximum(gaussian_filter(today, 4), 1e-9)


def bp(a, s1, s2):
    return gaussian_filter(a, s1) - gaussian_filter(a, s2)


R = slice(ey0 - ay0, ey1 - ay0)
out = dict(near_frames=[lo, hi], peak_frame=peak, rows=[ey0, ey1], edges_median=float(np.median(edges)))
for nm, a in (('today', today), ('composite', arm), ('own_frame', single), ('FLAT_control', flat),
              ('RATIO_control', ratio), ('reference', ref)):
    rec = {'common_edge_lift': common_edge(a[R], ref[R], ax0, ex0, ex1, 0, ey1 - ey0)['lift']}
    for zn, mk in masks.items():
        r = {'level': round(float(a[mk].mean() / ref[mk].mean()), 3)}
        for s1, s2 in ((0.5, 1), (1, 2), (2, 4)):
            ba, br = bp(a, s1, s2)[mk], bp(ref, s1, s2)[mk]
            r['bp%g-%g_rms' % (s1, s2)] = round(float(ba.std() / br.std()), 3)
            r['bp%g-%g_corr' % (s1, s2)] = round(float(np.corrcoef(ba, br)[0, 1]), 3)
        rec[zn] = r
    out[nm] = rec
    print(nm, json.dumps(rec), flush=True)
json.dump(out, open(outp, 'w'), indent=1)
