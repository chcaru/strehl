"""Lane qh-shadow, test 6: how far the picture moves from group to group in a repeat series at one plane.

    python shift_series.py <run> <out.json> [member]

Member 1 (or the given member) of every base group, restored into scratch and deleted at once; the G1 lattice
(2 sensor px pitch) of each against the first group's, by phase correlation on 256-lattice-px blocks holding
texture, an affine fit over the blocks (translation and scale) with one rejection pass. Reported per group, in
SENSOR px: the translation at the frame centre and the scale in ppm, with the time from the series' start.
Control: the first group against itself reads 0.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio  # noqa: E402
import shadow as S  # noqa: E402

run, out = sys.argv[1], sys.argv[2]
member = int(sys.argv[3]) if len(sys.argv) > 3 else 1
fi = rawio.frame_index(run)
pick = sorted([(d['plane'], n, d['t_ms']) for n, d in fi.items() if d['member'] == member and d['tier'] == 'base'])
B = 256


def g1(name):
    arw = rawio.restore(os.path.join(run, name + '.straw'))
    try:
        raw, info = rawio.read_tiff(arw)
    finally:
        os.remove(arw)
    act, _ = rawio.active(raw, info)
    return act[0::2, 1::2].astype(np.float64)  # one green lattice (RGGB: row 0, col 1)


ref = g1(pick[0][1])
H, W = ref.shape
blocks = []
for y in range(64, H - B - 64, 192):
    for x in range(64, W - B - 64, 192):
        a = ref[y:y + B, x:x + B]
        if a.mean() > 300 and S.band_power(a, 0.05, 0.25) > 4 * a.mean() * 0.4:
            blocks.append((y, x))
print('blocks', len(blocks), flush=True)
t0 = pick[0][2]
rows = []
for plane, name, t in pick:
    cur = ref if name == pick[0][1] else g1(name)
    pts = []
    for (y, x) in blocks:
        dy, dx = S.phase_corr(ref[y:y + B, x:x + B], cur[y:y + B, x:x + B], up=10)
        pts.append((y + B / 2 - H / 2, x + B / 2 - W / 2, dy, dx))
    p = np.array(pts)
    A = np.c_[np.ones(len(p)), p[:, 0], p[:, 1]]
    keep = np.ones(len(p), bool)
    for _ in range(2):
        cy = np.linalg.lstsq(A[keep], p[keep, 2], rcond=None)[0]
        cx = np.linalg.lstsq(A[keep], p[keep, 3], rcond=None)[0]
        r = np.hypot(A @ cy - p[:, 2], A @ cx - p[:, 3])
        keep = r < max(0.15, 3 * np.median(r))
    scale = 0.5 * (cy[1] + cx[2])
    # lattice px -> sensor px: x 2
    row = dict(plane=plane, name=name, t_s=round((t - t0) / 1000, 1), dy=round(2 * cy[0], 3), dx=round(2 * cx[0], 3),
               scale_ppm=round(1e6 * scale, 1), resid_lattice=round(float(np.sqrt((r[keep] ** 2).mean())), 3),
               blocks=int(keep.sum()))
    rows.append(row)
    print(json.dumps(row), flush=True)
json.dump(rows, open(out, 'w'), indent=1)
