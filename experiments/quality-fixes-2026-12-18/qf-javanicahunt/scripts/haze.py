"""How much of the dark skin has lost its texture though a plane holds it sharp. From blocks.npz (raws.py); light work.

    python haze.py <raw folder> <out png> <out json>
A 64 px block counts as veiled when
  1. the raws hold texture there: the best plane's detail power T (product of two independent halves, so noise averages to
     nothing) is over 6 times its own scatter in planes far from it;
  2. that plane is the surface: within 6 planes of the median best plane of the 5 x 5 blocks round it. (A glint's blur disc has
     sharp edges in far planes; without this rule it would pass for texture.)
  3. the finished picture holds less than a quarter of the detail power (half the size of the texture) that blocks of the same
     light usually keep of the best plane's.
The master's noise counts as detail in 3, so the share is a lower bound. Glints and 8 px round them are out of all of it.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ND

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

z = np.load(pathlib.Path(sys.argv[1]) / 'blocks.npz')
T, L, M, LM, K, planes = (z[k] for k in ('T', 'L', 'M', 'LM', 'K', 'planes'))
o = np.argsort(planes)
T, L, planes = T[o], L[o], planes[o]
D = tifffile.imread('C:/strehl-scratch/impl/qf-javanicafinish/runs/p1/result.depth.tif', key=0).astype(np.float32)
nz, h, w = T.shape
d = np.median(D[:h * 4, :w * 4].reshape(h, 4, w, 4).transpose(0, 2, 1, 3).reshape(h, w, 16), -1)

S = ND.uniform_filter1d(T, 3, axis=0, mode='nearest')
b = S.argmax(0)
B = np.take_along_axis(S, b[None], 0)[0]
far = np.abs(np.arange(nz)[:, None, None] - b[None]) > 25
q = np.where(far, S, np.nan)
scat = 1.4826 * np.nanmedian(np.abs(q - np.nanmedian(q, 0)), 0)
bm = ND.median_filter(b, 5)
Lb = np.take_along_axis(L, b[None], 0)[0]
r = np.median((LM / np.maximum(Lb, 1e-3))[(K > .5) & (Lb > 20)])
print('master light per DN %.3g' % r)

used = (K > .5) & (Lb > 3)
tex = used & (B > 6 * scat) & (np.abs(b - bm) <= 6)
kept = M / np.maximum(B * r * r, 1e-30)
# what blocks of the same light usually keep: running median over log light
lg = np.log(np.maximum(Lb, 1e-3))
edges = np.quantile(lg[tex], np.linspace(0, 1, 13))
mid, med = [], []
for a, c in zip(edges[:-1], edges[1:]):
    s = tex & (lg >= a) & (lg <= c)
    mid.append(lg[s].mean())
    med.append(np.median(kept[s]))
usual = np.interp(lg, mid, med)
print('usual kept by light', [(round(float(np.exp(a)), 1), round(float(c), 2)) for a, c in zip(mid, med)])
rel = kept / usual
veil = tex & (rel < .25)
dark = tex & (Lb < np.median(Lb[tex]))
off = np.abs(d - b) > 6
R = dict(blocks=int(used.sum()), textured=int(tex.sum()), dark=int(dark.sum()), veiled=int(veil.sum()), veiled_dark=int((veil & dark).sum()),
         share_of_textured=float(veil.sum() / tex.sum()), share_of_dark=float((veil & dark).sum() / dark.sum()),
         veiled_with_map_over_6_planes_off=float((off & veil).sum() / max(veil.sum(), 1)),
         textured_not_veiled_with_map_off=float((off & tex & ~veil).sum() / (tex & ~veil).sum()))
for t in (.1, .15, .25, .35, .5):
    R['share_of_dark_under_%g' % t] = float((dark & (rel < t)).sum() / dark.sum())
lab, n = ND.label(veil, np.ones((3, 3)))
sz = np.bincount(lab.ravel())
R['patches'] = []
for i in np.argsort(-sz[1:])[:25] + 1:
    yy, xx = np.nonzero(lab == i)
    R['patches'].append(dict(blocks=int(sz[i]), x=[int(xx.min() * 64), int(xx.max() * 64 + 64)], y=[int(yy.min() * 64), int(yy.max() * 64 + 64)],
                             best=float(np.median(b[lab == i])), map=float(np.median(d[lab == i])), kept=round(float(np.median(rel[lab == i])), 3)))
end = used & (B > 6 * scat) & ((b <= 1) | (b >= nz - 2))     # sharpest in the first or last plane shot
R['blocks_sharpest_at_the_first_or_last_plane'] = int(end.sum())
json.dump(R, open(sys.argv[3], 'w'), indent=1)
print(json.dumps(R, indent=1))
np.savez(pathlib.Path(sys.argv[1]) / 'haze.npz', veil=veil, tex=tex, rel=rel, b=b, d=d, B=B, scat=scat, end=end, Lb=Lb, used=used, dark=dark, usual=usual, r=r)

b8 = np.load(V.W / 'work' / 'web.npy', mmap_mode='r')
im = V.show(np.asarray(b8), 3)
f = im.shape[1] / 9504
up = lambda m: cv2.warpAffine(m.astype(np.uint8), np.float32([[64 * f, 0, 32 * f], [0, 64 * f, 32 * f]]), (im.shape[1], im.shape[0]), flags=cv2.INTER_NEAREST) > 0  # noqa: E731
im[up(veil)] = (im[up(veil)] * .5 + np.array([255, 0, 255]) * .5).astype(np.uint8)
im[up(end)] = (im[up(end)] * .5 + np.array([0, 255, 255]) * .5).astype(np.uint8)
V.save(im, sys.argv[2])
