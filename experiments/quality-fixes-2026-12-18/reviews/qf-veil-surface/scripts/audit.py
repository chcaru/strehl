"""Review qf-review-veil-surface: the whole-region harm audit of the step-0 composite (wsurf.py's npz).

    python -I audit.py <wsurf npz> <master.tiff> <out dir> <label> [white=<linear>] [ncrops=<n>]

Changed: |diff1| > 3 % of today's level-1 luminance AND > 0.2 % of the region's 99.9th luminance percentile (the
lane's rule was 2 % and 0.002 absolute at level 0, but the dump's luma is in raw units, where 0.002 is nothing; the
floor keeps sensor-level wobble on the black ground out). Stated before any run. Regions: 8-connected components of
"changed" on the level-1 grid (one level-1 px = 4 x 4 master px). Every region is listed (results/<label>-regions.tsv)
with its master-px box, area, the largest and the mean relative change, today's level there, and whether it lies in
the matte. Also listed: matte components where nothing changes ("near layer, no action").
Crops, native scale: master RGB, today | composite carried as the luminance ratio (today1 + diff1) / today1, enlarged
4x bilinear (the lane's pair method), 160 x 160 master px centred on the region. One display for both panels:
(v - 0.00025) / (white - 0.00025), clipped, sRGB curve; white = the master's 99.9th luminance percentile unless given.
An orientation overview (reduced, not for judging): grey today, red = changed darker, green = changed lighter,
blue = matte with no change.
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import label, find_objects, zoom

zp, mp, od, lab = sys.argv[1:5]
opts = dict(a.split('=', 1) for a in sys.argv[5:])
ncrops = int(opts.get('ncrops', 40))
os.makedirs(od, exist_ok=True)
z = np.load(zp)
T1, D1 = z['today1'].astype(np.float64), z['diff1'].astype(np.float64)
near = z['near']
c1 = z['cut1']
m = tifffile.memmap(mp)
Hm, Wm = m.shape[:2]
lumw = np.array([0.2126, 0.7152, 0.0722])
if 'white' in opts:
    white = float(opts['white'])
else:
    sub = np.asarray(m[::16, ::16, :3], np.float64) @ lumw
    white = float(np.percentile(sub, 99.9))
rel = D1 / np.maximum(np.abs(T1), 1e-9)
p999 = float(np.nanpercentile(T1, 99.9))
changed = (np.abs(D1) > 0.03 * np.abs(T1)) & (np.abs(D1) > 0.002 * p999)
L, n = label(changed, structure=np.ones((3, 3)))
objs = find_objects(L)
rows = []
for i, sl in enumerate(objs, 1):
    msk = L[sl] == i
    area = int(msk.sum())
    r = rel[sl][msk]
    ys, xs = np.nonzero(msk)
    cy, cx = ys.mean() + sl[0].start, xs.mean() + sl[1].start
    rows.append(dict(id=i, area_l1=area, x0=int(4 * (sl[1].start + c1[0])), y0=int(4 * (sl[0].start + c1[1])),
                     x1=int(4 * (sl[1].stop + c1[0])), y1=int(4 * (sl[0].stop + c1[1])),
                     cx=int(4 * (cx + c1[0])), cy=int(4 * (cy + c1[1])),
                     maxabs=float(np.abs(r).max()), mean=float(r.mean()),
                     today=float(np.median(T1[sl][msk])), in_matte=float(near[sl][msk].mean())))
rows.sort(key=lambda r: -r['area_l1'])
with open(os.path.join(od, lab + '-regions.tsv'), 'w') as f:
    f.write('rank\tid\tarea_l1\tbox_master(x0,y0,x1,y1)\tcentre\tmax|rel|\tmean_rel\ttoday_lvl\tin_matte\n')
    for k, r in enumerate(rows):
        f.write('%d\t%d\t%d\t%d,%d,%d,%d\t%d,%d\t%.3f\t%+.3f\t%.4f\t%.2f\n' % (
            k, r['id'], r['area_l1'], r['x0'], r['y0'], r['x1'], r['y1'], r['cx'], r['cy'], r['maxabs'], r['mean'],
            r['today'], r['in_matte']))
# matte components with no action
Ln, nn = label(near, structure=np.ones((3, 3)))
idle = 0
idle_area = 0
for i, sl in enumerate(find_objects(Ln), 1):
    msk = Ln[sl] == i
    if not changed[sl][msk].any():
        idle += 1
        idle_area += int(msk.sum())
summary = dict(label=lab, regions=n, regions_4px_or_more=sum(r['area_l1'] >= 4 for r in rows),
               changed_share=float(changed.mean()), changed_l1px=int(changed.sum()),
               darker_share_of_changed=float((D1[changed] < 0).mean()) if changed.any() else None,
               matte_share=float(near.mean()), matte_components=int(nn), matte_components_no_action=idle,
               matte_no_action_l1px=idle_area, white=white, abs_floor=0.002 * p999, T=float(z['T']), mode=str(z['mode']))
print(summary)
with open(os.path.join(od, lab + '-summary.txt'), 'w') as f:
    f.write(repr(summary) + '\n')


def disp(v):
    v = np.clip((v - 0.00025) / (white - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


ratio = np.where(np.abs(T1) > 1e-6, (T1 + D1) / np.where(np.abs(T1) > 1e-6, T1, 1), 1.0)
ratio = np.where(D1 != 0, ratio, 1.0)
S = 160
for k, r in enumerate(rows[:ncrops]):
    x = int(np.clip(r['cx'] - S // 2, 0, Wm - S))
    y = int(np.clip(r['cy'] - S // 2, 0, Hm - S))
    ly, lx = y // 4 - c1[1], x // 4 - c1[0]
    pad = 2
    sub = np.ones((S // 4 + 2 * pad, S // 4 + 2 * pad))
    yy0, xx0 = ly - pad, lx - pad
    a0, b0 = max(yy0, 0), max(xx0, 0)
    a1, b1 = min(yy0 + sub.shape[0], ratio.shape[0]), min(xx0 + sub.shape[1], ratio.shape[1])
    if a1 > a0 and b1 > b0:
        sub[a0 - yy0:a1 - yy0, b0 - xx0:b1 - xx0] = ratio[a0:a1, b0:b1]
    rr = zoom(sub, 4, order=1)[4 * pad:4 * pad + S, 4 * pad:4 * pad + S]
    today = np.asarray(m[y:y + S, x:x + S, :3], np.float64)
    comp = today * np.clip(rr, 0, 4)[..., None]
    gap = np.full((S, 4, 3), 255, np.uint8)
    Image.fromarray(np.hstack([disp(today), gap, disp(comp)])).save(
        os.path.join(od, '%s-r%02d-x%d-y%d-%dpx.png' % (lab, k, x, y, S)))
# orientation overview, reduced 8x from level 1 (32x from the master)
f = 8
Hh, Ww = (T1.shape[0] // f) * f, (T1.shape[1] // f) * f
base = T1[:Hh, :Ww].reshape(Hh // f, f, Ww // f, f).mean((1, 3))
g = disp(base * (np.median(np.asarray(m[::16, ::16, 1], np.float64)) / max(np.median(T1), 1e-9)))
ch = changed[:Hh, :Ww].reshape(Hh // f, f, Ww // f, f)
dk = (changed & (D1 < 0))[:Hh, :Ww].reshape(Hh // f, f, Ww // f, f).any((1, 3))
lt = (changed & (D1 > 0))[:Hh, :Ww].reshape(Hh // f, f, Ww // f, f).any((1, 3))
nm = (near & ~changed)[:Hh, :Ww].reshape(Hh // f, f, Ww // f, f).any((1, 3))
rgb = np.stack([g, g, g], -1)
rgb[nm] = [60, 90, 255]
rgb[lt] = [40, 230, 40]
rgb[dk] = [255, 40, 40]
Image.fromarray(rgb).save(os.path.join(od, lab + '-overview-reduced32.png'))
