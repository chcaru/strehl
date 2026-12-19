"""Review qf-review-veil-surface: a native crop pair, today | the step-0 composite, from wsurf.py's npz and the dump
render's own master (member-1 or single shot, restoration off). The composite is carried as the luminance ratio
(today1 + diff1) / today1, enlarged 4x bilinear from level 1 (the lane's pair method; levels 0-1 are today's in the
composite, so the change is smooth at that scale). Display: (v - 0.00025) / (white - 0.00025), clipped, sRGB curve,
the same for both panels. python -I pair_w.py <npz> <master.tiff> <x> <y> <s> <white> <out.png>"""
import sys
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import zoom
zp, mp = sys.argv[1], sys.argv[2]
x, y, S = map(int, sys.argv[3:6]); white = float(sys.argv[6]); outp = sys.argv[7]
z = np.load(zp); T1 = z['today1'].astype(np.float64); D1 = z['diff1'].astype(np.float64); c1 = z['cut1']
ratio = np.where(np.abs(T1) > 1e-6, (T1 + D1) / np.where(np.abs(T1) > 1e-6, T1, 1), 1.0)
ratio = np.where(D1 != 0, ratio, 1.0)
pad = 2
ly, lx = y // 4 - c1[1] - pad, x // 4 - c1[0] - pad
sub = np.ones((S // 4 + 2 * pad, S // 4 + 2 * pad))
a0, b0 = max(ly, 0), max(lx, 0)
a1, b1 = min(ly + sub.shape[0], ratio.shape[0]), min(lx + sub.shape[1], ratio.shape[1])
sub[a0 - ly:a1 - ly, b0 - lx:b1 - lx] = ratio[a0:a1, b0:b1]
rr = zoom(sub, 4, order=1)[4 * pad:4 * pad + S, 4 * pad:4 * pad + S]
m = tifffile.memmap(mp)
today = np.asarray(m[y:y + S, x:x + S, :3], np.float64)
comp = today * np.clip(rr, 0, 4)[..., None]
def disp(v):
    v = np.clip((v - 0.00025) / (white - 0.00025), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)
Image.fromarray(np.hstack([disp(today), np.full((S, 4, 3), 255, np.uint8), disp(comp)])).save(outp)
print(outp, 'ratio min', round(float(rr.min()), 3), 'max', round(float(rr.max()), 3), 'changed share', round(float((np.abs(rr - 1) > 0.03).mean()), 3))
