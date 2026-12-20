"""qf-review-depthwin, the veil-seam check: the lane qf-veilseam's post-fold form, made non-circular.

    python -I vsbins.py <out.txt> <stand-in>@dx,dy [<stand-in>@dx,dy ...] -- <judge>@dx,dy [...]

The form, as the lane's post_real.py / voids2.py (copied operators, seam_lib.py from its head e280201af):
O = today + EXPAND^K( a * (G_K(stand-in) - G_K(today)) ), K = 3 master (= plane level 2), a = 1 on eye cells within
256 master px of the step, ramp to 0 at 384 px, 0 on the bright side; variants with the 5 x 5 median on the
difference and the floor at half the stand-in's level-K Gaussian expanded. Today = Coff. The label: per-row edges
found on the JUDGE (rows 4060..4320, held outside), not on the stand-in.

Each stand-in is judged against every judge: lift(d) = median over rows 4100..4250 of (arm - judge) / judge's level
100..150 px in. The stand-in judged against itself is the lane's circular reading; a half judged against the other
half is not. 'disagree' rows give the stand-in minus the judge with no form at all (how far the two truths differ).
Crop rows 2900..5460, columns 0..2560 of the master; each render read at its (dx, dy) shift onto today's grid.
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0F, H, WD = 2900, 2560, 2560
W = 'C:/strehl-scratch/impl/qf-review-depthwin/work/'
out = open(sys.argv[1], 'w')


def say(s):
    print(s, flush=True)
    out.write(s + '\n')


def load(spec):
    name, sh = spec.rsplit('@', 1)
    dx, dy = (int(v) for v in sh.split(','))
    m = tifffile.memmap(W + name + '/master.tiff', mode='r')
    x0 = max(dx, 0)
    a = np.zeros((H, WD), np.float64)
    blk = np.asarray(m[Y0F + dy:Y0F + dy + H, x0:dx + WD, :3], dtype=np.float32) @ LUMA
    a[:, x0 - dx:] = blk
    return name, a


args = sys.argv[2:]
cut = args.index('--')
stands = [load(s) for s in args[:cut]]
judges = [load(s) for s in args[cut + 1:]]
_, today = load('Coff@0,0')
K = 3
gt = S.gauss_levels(today, K, 'eng')
ev = np.arange(4060, 4321) - Y0F
rows = np.arange(4100, 4250) - Y0F
DS = (-256, -150, -96, -64, -48, -32, -24, -16, -8, -4)


def label_from(img):
    e = S.row_edges(img, ev, 700, 800)
    eo = np.empty(H, np.int64)
    eo[:ev[0]] = e[0]
    eo[ev[0]:ev[-1] + 1] = e
    eo[ev[-1] + 1:] = e[-1]
    return e, (np.arange(WD)[None, :] >= eo[:, None]).astype(np.int8)


def up(d):
    for k in range(K - 1, -1, -1):
        d = S.expand_eng(d, gt[k].shape)
    return d


def post(stand, lab, med=0, floor=False):
    sk = lab[::2 ** K, ::2 ** K]
    dist = ndi.distance_transform_edt(sk == 0) * 2 ** K
    a = np.clip((384 - dist) / 128.0, 0, 1) * (sk == 0)
    gs = S.gauss_levels(stand, K, 'eng')[K]
    diff = gs - gt[K]
    if med:
        diff = ndi.median_filter(diff, med, mode='nearest')
    o = today + up(a * diff)
    if floor:
        o = np.where(up(a) > 0, np.maximum(o, np.minimum(0.5 * up(gs), today)), o)
    return o


def read(o, judge, edges, tag):
    lift, br = [], []
    for r, c in zip(rows, edges[rows - ev[0]]):
        base = judge[r, c - 150:c - 100].mean()
        lift.append([(o[r, c + d] - judge[r, c + d]) / base for d in DS])
        br.append(o[r, c + 4:c + 41].mean() / today[r, c + 4:c + 41].mean())
    li = np.median(np.array(lift), 0)
    reg = (slice(3600 - Y0F, 4800 - Y0F), slice(0, 1400))
    t, a = today[reg], o[reg]
    vm = (a < 0.5 * t) & (t > np.percentile(t, 20))
    say('  %-34s %s | bright %.3f voids %d' % (tag, ' '.join('%+.3f' % v for v in li), float(np.median(br)),
                                              int(vm.sum())))


say('lift at d = %s px (share of the judge\'s level 100..150 px in), rows 4100..4250' % ','.join(map(str, DS)))
for jn, j in judges:
    edges, lab = label_from(j)
    say('judge %s (label edge median %d)' % (jn, int(np.median(edges))))
    read(today, j, edges, 'today (Coff)')
    for sn, s in stands:
        read(s, j, edges, 'disagree: %s itself' % sn)
        read(post(s, lab), j, edges, 'post K3 from %s' % sn)
        read(post(s, lab, 5, True), j, edges, 'post K3M5 floor from %s' % sn)
out.close()
