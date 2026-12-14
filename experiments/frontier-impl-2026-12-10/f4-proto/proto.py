"""Lane f4-proto, step 3: the front-layer rule, prototyped on the planes.

Where a hair (hairs.py: a thin ridge in focus at plane kr) crosses a separate layer behind it (plane jb), the
picture shows the hair as its own frame shows it, composited over what today's master shows behind:

  label  L : hair pixels whose skeleton crosses detail, the hair mask within 3 px of such skeleton pixels;
  front  F : plane kr's colour-fitted content, kr median-filtered over 5 px inside the label (one plane per
             piece of hair, not a per-pixel patchwork);
  under  U : the front plane's own background under the hair, by normalised Gaussian convolution (sigma 3 px)
             of F over the pixels outside the label dilated by 2 px (the front frame outside the hair shows
             the background defocused, not occluded: census.md 4.1, consequence 2);
  matte  M : the projection of (F - U) on the hair's core colour (F - U at the pixel of largest |F - U| in a
             5 x 5 neighbourhood), clipped to [0, 1];
  C = master + W [ g(M) (F - U) - M (master - U) ],  g(M) = min(1, M / 0.1), W the label dilated 2 px and
             smoothed 1 px (the feather).
In the matte model F = M Fh + (1 - M) U, so F - U = M (Fh - U) and, with W = g = 1, C = M Fh + (1 - M) master:
at full cover C = F (the hair as its own frame draws it), where the hair covers part of a pixel the master's
background keeps 1 - M of its weight, and outside the feather C is today's master bit for bit. g gates the
front frame's excess to where a hair is, so the defocused background's own ripple is not added.

`wrong` (placebo) shifts the front plane by `wrong` planes (a front layer read at the wrong depth).
All filters 2-D per channel.
"""
import numpy as np
from scipy import ndimage as ndi

import f4lib as L


def norm_conv(img, valid, s=3.0):
    w = L.g2(valid.astype(np.float32), s)
    out = np.empty_like(img)
    for c in range(img.shape[-1]):
        out[..., c] = L.g2(img[..., c] * valid, s) / np.maximum(w, 1e-6)
    return out, w


def rule(d, a, sk, wrong=0, label=None):
    n = len(d['P'])
    X = sk & a['crosses']
    if label is None:
        label = a['hair'] & ndi.binary_dilation(X, np.ones((7, 7), bool))
    kr = a['kr'].copy()
    km = ndi.median_filter(np.where(label, kr, 0), size=5)
    kr = np.where(label, np.where(km > 0, km, kr), kr)
    kr = np.clip(kr + wrong, 0, n - 1)
    F = L.gather(d['P'], kr)
    outside = ~ndi.binary_dilation(label, np.ones((5, 5), bool))
    U, wU = norm_conv(F, outside)
    dv = F - U
    mag = np.sqrt((dv ** 2).sum(-1))
    big = ndi.maximum_filter(np.where(label, mag, 0), size=5)
    # core colour: the deviation where |F - U| is largest nearby
    iy, ix = np.nonzero(label)
    core = np.zeros_like(dv)
    if len(iy):
        win = 2
        H, W = mag.shape
        for y, x in zip(iy, ix):
            y0, y1, x0, x1 = max(0, y - win), min(H, y + win + 1), max(0, x - win), min(W, x + win + 1)
            sub = np.where(label[y0:y1, x0:x1], mag[y0:y1, x0:x1], -1)
            j = np.unravel_index(np.argmax(sub), sub.shape)
            core[y, x] = dv[y0 + j[0], x0 + j[1]]
    cn = (core ** 2).sum(-1)
    M = np.where(label & (cn > 0), (dv * core).sum(-1) / np.maximum(cn, 1e-20), 0)
    M = np.clip(M, 0, 1)
    Wf = L.g2(ndi.binary_dilation(label, np.ones((5, 5), bool)).astype(np.float32), 1.0)
    Wf = np.clip(Wf * 1.5, 0, 1) * (ndi.binary_dilation(label, np.ones((7, 7), bool)))
    g = np.clip(M / 0.1, 0, 1)
    C = d['master'] + Wf[..., None] * (g[..., None] * (F - U) - M[..., None] * (d['master'] - U))
    return dict(C=C.astype(np.float32), M=M, W=Wf, label=label, F=F, U=U, kr=kr, big=big, wU=wU)
