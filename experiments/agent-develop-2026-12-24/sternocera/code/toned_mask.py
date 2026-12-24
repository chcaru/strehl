"""out/masks: where the showpiece treats the merge's faults (the full light no longer does) (difference with and without), and the spread of light
where the bar is burnt white. python toned_mask.py"""
import os, shutil, cv2, numpy as np, tifffile
from grade import run
import showpiece
from measure_lib import L
from where import D, W
os.makedirs('out/both/masks', exist_ok=True)
m = cv2.resize(np.load(D + 'mask4.npy'), (6336, 9504), interpolation=cv2.INTER_NEAREST) > .5
for f, n, p in (('out/both/b-showpiece.tiff', 'b-showpiece', showpiece.p),):
    o, _ = run(dict(p, own=showpiece.limb_colour)); d = np.abs(o.astype(np.int32) - tifffile.imread(f)).max(-1) > 3 * 257
    cv2.imwrite('out/both/masks/%s-toned-faults.png' % n, d.astype(np.uint8) * 255); print(n, 'faults toned by more than 3 of 255: %.2f %% of the animal' % (100 * d[m].mean()))
shutil.copy(D + 'fill.png', 'out/both/masks/b-and-c-drawn.png'); cv2.imwrite('out/both/masks/outline.png', m.astype(np.uint8) * 255)
a = tifffile.imread('bar-both.tiff'); w = (a.min(-1) > .98 * 65535) & m
for f in ('bar-both.tiff', 'out/both/a-tone-only.tiff', 'out/both/b-showpiece.tiff', 'out/both/c-full-light.tiff'):
    l = L(tifffile.imread(f)[w]); print(f, 'where the bar is burnt: L* 5 %% %.1f, median %.1f, 95 %% %.1f' % tuple(np.percentile(l, (5, 50, 95))))
