"""Census lane: the keyed ground. What is left on it, and what the key takes from the subject.

  python ground.py <tag> [...]

On the default export (key-on) against the same recipe without the key (key-off), 8-bit display codes:
  ground   = key-on exactly (0, 0, 0)
  specks   = connected non-black blobs lying wholly farther than 40 px from the main subject (the largest
             non-black component, dilated): count, median and largest size, brightest code - dust on the
             ground, hot sites or key leftovers
  eaten    = pixels black with the key whose key-off code is >= 12 on any channel (visible on a display):
             count, and how many lie within 6 px of a kept subject pixel (dim hair tips and edges the key cut)
  moat     = kept pixels (not black) whose key-off luma code is <= 2 (ground left standing beside the subject)
  key-off ground level: median and 99th percentile luma code of the keyed pixels in the unkeyed picture.
Reduced 2x for the component labelling (speck sizes are in reduced pixels x4).
"""
import pathlib, sys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import look
for tag in sys.argv[1:]:
    on = look.cache8(tag, 'dev'); off = look.cache8(tag, 'keyoff')
    H, W = on.shape[:2]
    nz = np.zeros((H // 2, W // 2), bool); eaten = 0; eaten_near = 0; moat = 0; kept = 0; lv = []; speck_peak = np.zeros((H // 2, W // 2), np.uint8)
    for ys in range(0, H, 512):
        a = np.asarray(on[ys:ys + 512]); b = np.asarray(off[ys:ys + 512])
        k = a.max(axis=2) > 0
        hh = (k.shape[0] // 2) * 2
        nz[ys // 2:ys // 2 + hh // 2] = k[:hh, :(W // 2) * 2].reshape(hh // 2, 2, W // 2, 2).any(axis=(1, 3))
        speck_peak[ys // 2:ys // 2 + hh // 2] = a.max(axis=2)[:hh, :(W // 2) * 2].reshape(hh // 2, 2, W // 2, 2).max(axis=(1, 3))
        e = (~k) & (b.max(axis=2) >= 12)
        eaten += int(e.sum())
        eaten_near += int((e & ndi.binary_dilation(k, iterations=6)).sum())
        yb = 0.2126 * b[..., 0] + 0.7152 * b[..., 1] + 0.0722 * b[..., 2]
        moat += int((k & (yb <= 2)).sum()); kept += int(k.sum())
        lv.append(yb[~k][::7])
    lab, n = ndi.label(nz)
    sizes = np.bincount(lab.ravel())[1:]
    main = lab == (1 + int(np.argmax(sizes)))
    big = np.isin(lab, 1 + np.nonzero(sizes > 4000)[0])
    near = ndi.binary_dilation(big, iterations=20)
    ids = np.unique(lab[nz & ~near]); ids = ids[ids > 0]
    far_ids = [i for i in ids if not near[lab == i].any()] if len(ids) < 4000 else list(ids)
    ss = sizes[np.array(far_ids, int) - 1] * 4 if far_ids else np.array([0])
    peak = max([int(speck_peak[lab == i].max()) for i in far_ids[:500]], default=0)
    lv = np.concatenate(lv)
    print('%-7s ground %.3f | specks far from the subject: %d (median %d px, largest %d px, brightest code %d) | eaten visible px %d (within 6 px of kept subject %d) | moat px %d = %.4f of kept | unkeyed ground luma code median %.1f p99 %.1f' % (
        tag, 1 - nz.mean(), len(far_ids), np.median(ss), ss.max(), peak, eaten, eaten_near, moat, moat / max(1, kept), np.median(lv), np.percentile(lv, 99)))
