# python identity.py <off master> <on master> <glint dump prefix>
"""Identity outside the glint layer's mask and new negative channels (gs3b gates).

Counts the samples (master px x channel) whose bits differ between the 'off' and 'on' linear
masters where the arm's own dumped mask (plane grid, each value covering a 2 x 2 quad) is zero:
must be 0. Also: samples under the mask that differ, the share of the picture under the mask, and
pixels with a negative channel in 'on' but none in 'off' (the review measured 256,601 on the
scarab and 50,283 on the wing for the first build).
Failing input: the review's first-build masters fail the negative-channel count; a mask shrunk by
one quad (--shrink) must report differing samples outside it when the layer changed anything.
"""
import json, sys
import numpy as np, tifffile
from scipy import ndimage

A = tifffile.memmap(sys.argv[1]); B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w']) > 0
if '--shrink' in sys.argv:
    mask = ndimage.binary_erosion(mask, iterations=1)
H, W = A.shape[:2]
out_diff = in_diff = under = neg_new = neg_off = 0
for y0 in range(0, H, 512):
    y1 = min(H, y0 + 512)
    a = np.asarray(A[y0:y1, :, :3]); b = np.asarray(B[y0:y1, :, :3])
    m = np.repeat(np.repeat(mask[y0 // 2:(y1 + 1) // 2], 2, 0), 2, 1)[y0 % 2:y0 % 2 + (y1 - y0), :W]
    d = (a.view(np.uint32) != b.view(np.uint32))
    out_diff += int(d[~m].sum())
    in_diff += int(d[m].sum())
    under += int(m.sum())
    na, nb = (a < 0).any(2), (b < 0).any(2)
    neg_new += int((nb & ~na).sum())
    neg_off += int(na.sum())
print(json.dumps({'differing_outside_mask': out_diff, 'differing_under_mask': in_diff,
                  'under_mask_share': under / (H * W), 'negative_new_px': neg_new,
                  'negative_in_off_px': neg_off}))
