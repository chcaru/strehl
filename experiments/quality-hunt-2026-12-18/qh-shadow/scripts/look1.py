"""Lane qh-shadow, test 1 first look: where are the close-up's darkest in-focus body tones, and what is their level?

    python -I look1.py <master.tiff> <result.depth.tif> <out dir>

Cells of 16 master px. Subject: luminance over 4x the ground key's threshold (0.000771, the render's log) AND a
confident focus peak (contrast page > 0) in the cell and its 8 neighbours. Dark body: the subject cells under the
20th percentile of subject luminance. Prints the dark cells' luminance range, their depth (frame index), and the
places (400 px windows) with the most dark in-focus cells, nearest plane 40 (60 680, the repeat set's plane) first.
Writes an orientation overview (1/16) with the dark cells marked.
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import shadow as S

mpath, dpath, out = sys.argv[1:4]
m = S.master(mpath)
Lm = S.block_mean_lum(m)
foc, con = S.depth(dpath)
H, W = Lm.shape
foc, con = foc[:H, :W], con[:H, :W]
GROUND_T = 0.000771
conf = ndi.minimum_filter((con > 0).astype(np.uint8), size=3) > 0
subj = (Lm > 4 * GROUND_T) & conf
p20 = np.percentile(Lm[subj], 20)
dark = subj & (Lm < p20)
res = dict(subject_cells=int(subj.sum()), dark_cells=int(dark.sum()), subject_lum_p5_p20_p50_p95=[
    float(np.percentile(Lm[subj], q)) for q in (5, 20, 50, 95)],
    dark_lum_median=float(np.median(Lm[dark])), dark_depth_p10_p50_p90=[
    float(np.percentile(foc[dark], q)) for q in (10, 50, 90)])
# 400 px windows (25 x 25 cells) with the most dark cells; report their mean depth
win = 25
cnt = ndi.uniform_filter(dark.astype(float), size=win, mode='constant') * win * win
dep = ndi.uniform_filter(np.where(dark, foc, 0), size=win, mode='constant') * win * win / np.maximum(cnt, 1)
cand = []
c2 = cnt.copy()
for _ in range(12):
    i = np.unravel_index(np.argmax(c2), c2.shape)
    if c2[i] < 20:
        break
    cy, cx = i
    cand.append(dict(y=int(max(cy - win // 2, 0) * 16), x=int(max(cx - win // 2, 0) * 16), dark_cells=int(c2[i]),
                     mean_depth=round(float(dep[i]), 2),
                     dark_lum=float(np.median(Lm[max(cy - 12, 0):cy + 13, max(cx - 12, 0):cx + 13][
                         dark[max(cy - 12, 0):cy + 13, max(cx - 12, 0):cx + 13]]))))
    c2[max(cy - win, 0):cy + win, max(cx - win, 0):cx + win] = 0
res['windows_most_dark'] = cand
# near plane 40
near = dark & (np.abs(foc - 40) < 1.5)
cnt40 = ndi.uniform_filter(near.astype(float), size=win, mode='constant') * win * win
c40 = []
for _ in range(6):
    i = np.unravel_index(np.argmax(cnt40), cnt40.shape)
    if cnt40[i] < 10:
        break
    cy, cx = i
    c40.append(dict(y=int(max(cy - win // 2, 0) * 16), x=int(max(cx - win // 2, 0) * 16), dark_cells_at_40=int(
        cnt40[i])))
    cnt40[max(cy - win, 0):cy + win, max(cx - win, 0):cx + win] = 0
res['windows_dark_at_plane40'] = c40
res['subject_cells_at_plane40'] = int((subj & (np.abs(foc - 40) < 1.5)).sum())
print(json.dumps(res, indent=1))
with open(out + '/look1.json', 'w') as f:
    json.dump(res, f, indent=1)
# overview
v = S.srgb_enc(np.clip(Lm / 0.3, 0, 1))
img = np.stack([v, v, v], -1)
img[dark] = [1, 0.2, 0.2]
img[near] = [0.2, 1, 0.2]
S.save_png(img, out + '/look1-overview-16x.png')
np.save(out + '/look1-maps.npy', np.stack([Lm, foc, con, subj, dark]))
