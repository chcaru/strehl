"""qf-depthwin2: the far frames' defocus disc, measured on the preview's dump (the mask's size from the optics).

    python -I optics.py <preview dir> <white DN> [half window cells]

Compact sources: 8-connected components of cells whose largest luma reaches white in some preview frame, 1 to 4
cells, with no other source within the window. A source's focus ks: the preview frame where its largest luma peaks.
Per preview frame k: the excess E_k = cell mean in k less the cell's least mean over the preview frames (removes the
static subject), in a (2h+1)^2 cell window around the source, source cells and cells within 1 of them dropped. The
disc's radius from the excess's second moment: for a uniform disc of radius R, rms distance = R / sqrt 2; so
R_k = sqrt(2 sum(E d^2) / sum(E)), d in master px (16 per cell). Fit R = R0 + beta |k - ks| per source over frames
with a measurable excess (sum E over 50 x white / 1e3), robust median over sources.
How it fools: other light in the window raises R towards the window's own rms (about 0.8 h cells); read the fit
only where R stays well under that, and report the saturation.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

pv = pathlib.Path(sys.argv[1])
white = float(sys.argv[2])
h = int(sys.argv[3]) if len(sys.argv) > 3 else 20
MODE = sys.argv[4] if len(sys.argv) > 4 else 'area'
pj = json.loads((pv / 'preview.json').read_text())
cw, ch = pj['cells']
kept = np.array(pj['recorded'], float)
n = len(kept)
lum = np.fromfile(pv / 'luma.bin', '<f4').reshape(n, 2, ch, cw).astype(np.float64)
mean, mx = np.nan_to_num(lum[:, 0]), np.nan_to_num(lum[:, 1])
floor = mean.min(axis=0)
src = (mx >= white).any(axis=0)
lab, ns = ndi.label(src, structure=np.ones((3, 3)))
sizes = ndi.sum(src, lab, index=np.arange(1, ns + 1))
objs = ndi.find_objects(lab)
yy, xx = np.mgrid[-h:h + 1, -h:h + 1]
dist = np.hypot(yy, xx) * 16.0
rows = []
for i, sl in enumerate(objs):
    if not 1 <= sizes[i] <= 4:
        continue
    cy = (sl[0].start + sl[0].stop - 1) // 2
    cx = (sl[1].start + sl[1].stop - 1) // 2
    if cy < h or cx < h or cy + h >= ch or cx + h >= cw:
        continue
    win = (slice(cy - h, cy + h + 1), slice(cx - h, cx + h + 1))
    others = (lab[win] > 0) & (lab[win] != i + 1)
    if (others & (np.abs(yy) <= 6) & (np.abs(xx) <= 6)).any():
        continue
    near = ndi.binary_dilation(lab[win] == i + 1, structure=np.ones((3, 3)))
    near |= ndi.binary_dilation(others, structure=np.ones((3, 3)), iterations=3)
    ks = kept[int(np.argmax([mx[k][win][lab[win] == i + 1].max() for k in range(n)]))]
    pts = []
    for k in range(n):
        e = np.clip(mean[k][win] - floor[win], 0, None)
        e[near] = 0
        tot = e.sum()
        if tot < 0.05 * white:
            continue
        r = 16.0 * np.sqrt(tot / (np.pi * max(e.max(), 1e-9))) if MODE == 'area' else np.sqrt(
            2 * (e * dist ** 2).sum() / tot)
        pts.append((abs(kept[k] - ks), r, tot / white))
    if len(pts) < 4:
        continue
    p = np.array(pts)
    far = p[p[:, 0] >= 8]
    if len(far) < 3:
        continue
    beta, r0 = np.polyfit(far[:, 0], far[:, 1], 1)
    rows.append((cy * 16, cx * 16, ks, beta, r0, far[:, 1].max(), far[:, 0].max(), len(far)))
rows = np.array(rows)
sat = 0.8 * h * 16 * np.sqrt(2) / np.sqrt(2)
print('compact isolated sources fitted: %d (window +-%d cells = %d master px; a flat window reads R about %.0f)' % (
    len(rows), h, h * 16, np.sqrt(2) * np.sqrt(((dist ** 2).mean()))))
if len(rows):
    b = rows[:, 3]
    print('beta (master px of disc radius per frame): p25 %.2f p50 %.2f p75 %.2f; R0 p50 %.0f' % (
        *np.percentile(b, [25, 50, 75]), np.median(rows[:, 4])))
    print('largest R at the farthest frame: p50 %.0f px at |dk| p50 %.0f' % (np.median(rows[:, 5]),
                                                                           np.median(rows[:, 6])))
    for r in rows[np.argsort(rows[:, 3])][:: max(1, len(rows) // 12)]:
        print('  source (%5d, %5d) focus %3d: beta %.2f R0 %.0f maxR %.0f at dk %.0f (%d frames)' % (
            r[1], r[0], r[2], r[3], r[4], r[5], r[6], r[7]))
