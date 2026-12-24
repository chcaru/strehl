"""out/final/masks: outline; what is drawn in B and in B-deep; where the merge's faults are toned. python masks_final.py (MASTER=hits)"""
import shutil, cv2, numpy as np, tifffile
from grade import run
import showpiece
from where import D
o = 'out/final/masks/'; m = cv2.resize(np.load(D + 'mask4.npy'), (6336, 9504), interpolation=0) > .5
cv2.imwrite(o + 'outline.png', m.astype(np.uint8) * 255); shutil.copy(D + 'fill.png', o + 'b-drawn.png'); shutil.copy(D + 'fill-deep.png', o + 'b-deep-drawn.png'); shutil.copy(D + 'lay-deep.png', o + 'b-deep-toned-faults.png')
a, _ = run(dict(showpiece.p, own=showpiece.limb_colour)); d = np.abs(a.astype(np.int32) - tifffile.imread('out/final/b.tiff')).max(-1) > 3 * 257
cv2.imwrite(o + 'b-toned-faults.png', d.astype(np.uint8) * 255)
for n in ('b-drawn', 'b-deep-drawn', 'b-toned-faults', 'b-deep-toned-faults'): print(n, '%.3f %% of the animal' % (100 * (cv2.imread(o + n + '.png', 0) > 0)[m].mean()))
