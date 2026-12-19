"""Lane qf-veil-surface (a): the common-edge veil measure on a region dump, with its controls.

    python -I measure_common.py <dump prefix> <region> <ey0> <ey1> <ex0> <ex1> <out.json> [label=arm.npz ...]

Plane px; ey0..ey1 rows and ex0..ex1 the edge search columns (the close-up's eye: 2050 2125 350 380).

The reference is the near surface's own image: the fold rebuilt (the lane's dumplib, no ensemble blend, no hull)
from the near surface's own frames only, today's weights kept there. Those frames are chosen from the evidence,
not by hand: the level-1 pooled evidence averaged over the near surface's interior (the box 50-75 plane px left of
the edge search window, rows ey0..ey1), and every frame between the first and last whose mean is at least half the
largest. The measure is veil_profile.common_edge: the edge found on the reference, both read at the same columns,
lift = (test - reference) / reference baseline.

Controls, always run: the placebo (reference against itself, must read 0); a planted veil (the reference plus
0.5 x baseline x exp(-|d| / 20 master px) on the dark side, must read 0.5 exp(-|d|/20) within 0.02); today's
rebuild (the defect: must read a clear lift); the single frame at the interior's evidence peak (the near surface's
own frame: must read near 0; it carries its own noise and texture). Each npz given (key 'arm', the dump's level-0
cut) is read the same way.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402
from veil_profile import common_edge, profile_rows  # noqa: E402

prefix, region = sys.argv[1], int(sys.argv[2])
ey0, ey1, ex0, ex1 = map(int, sys.argv[3:7])
outp = sys.argv[7]
arms = [a.split('=', 1) for a in sys.argv[8:]]
d = DL.Dump(prefix, region)
c0 = d.meta[0]['cut']
ax0, ay0 = c0[0], c0[1]
fr = np.array(d.frames)

# the near surface's frames, from its interior's level-1 evidence
c1 = d.meta[1]['cut']
ev = d.stack(1, 'ev').astype(np.float64)
by0, by1 = ey0 // 2 - c1[1], ey1 // 2 - c1[1]
bx0, bx1 = (ex0 - 75) // 2 - c1[0], (ex0 - 50) // 2 - c1[0]
prof = ev[:, by0:by1, bx0:bx1].mean((1, 2))
del ev
ok = np.where(prof >= 0.5 * prof.max())[0]
lo, hi = int(fr[ok.min()]), int(fr[ok.max()])
peak = int(fr[int(np.argmax(prof))])
near = (fr >= lo) & (fr <= hi)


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


today = fuse(np.ones(len(fr), bool))
ref = fuse(near)
single = DL.single_frame(d, peak)
R = slice(ey0 - ay0, ey1 - ay0)


def m(test):
    return common_edge(test[R], ref[R], ax0, ex0, ex1, 0, ey1 - ey0)


res = dict(prefix=prefix, region=region, rows=[ey0, ey1], edge_cols=[ex0, ex1], near_frames=[lo, hi],
           interior_evidence_peak_frame=peak, interior_evidence=[round(float(v), 1) for v in prof])
# planted veil, on the reference's own edges
rows = [ref[y - ay0, ex0 - ax0 - 80:ex1 - ax0 + 15] for y in range(ey0, ey1)]
_, edges = profile_rows(rows, ex0, ex1, 0.5)
plant = ref.copy()
for y, e in zip(range(ey0, ey1), edges.astype(int)):
    c = e - ax0
    base = ref[y - ay0, c - 75:c - 50].mean()
    xs = np.arange(0, c)
    dist = (c - xs) * 2.0  # master px
    plant[y - ay0, xs] += 0.5 * base * np.exp(-dist / 20.0)
expect = {dd: round(0.5 * np.exp(-abs(dd) / 20.0), 3) for dd in (-80, -64, -48, -32, -24, -16)}
res['control_placebo'] = m(ref)['lift']
res['control_plant'] = dict(read=m(plant)['lift'], expected=expect)
res['control_today'] = m(today)
res['control_own_frame'] = dict(frame=peak, **m(single))
for lab, p in arms:
    z = np.load(p)
    assert list(z['cut0']) == list(c0), 'the npz is not on this dump region'
    res[lab] = m(z['arm'].astype(np.float64))
json.dump(res, open(outp, 'w'), indent=1)
print('near frames', lo, hi, 'peak', peak)
for k in [k for k in res if k.startswith('control')] + [a[0] for a in arms]:
    print(k, res[k])
