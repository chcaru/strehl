"""Emulate the owner's Web preset from a full-size HDR AVIF (DERIVED, not the desktop's code path): decode the
10-bit PQ codes to linear nits, resize to a 2546 px long edge with the separable Mitchell-Netravali filter
(B = C = 1/3, support widened by the reduction ratio, pixel-centre alignment, weights normalised; as
crates/strehl-edit/src/resample.rs), then the output sharpening of sharpen.rs (Gaussian sigma 0.8 px on
PQ-coded luminance, detail cored by 0.016, amount 0.5, one gain per pixel clamped 0.5..2), PQ encode, round to
10-bit codes. Saved as a 16-bit PNG of codes (not an AVIF; the AV1 coding step is not emulated).

  python -I web.py <in.avif> <out.png>
  python -I web.py --check <in_hdr.avif> <owner_web.avif>   (control: emulation of an owner's HDR file against
                                                              the owner's Web file of the same photograph)
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy import sparse

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from atlas import load_avif, pq_to_rel, rel_to_pq, Y2020, REF_NITS  # noqa: E402

LONG = 2546


def mitchell(x):
    x = np.abs(x)
    b = c = 1 / 3
    out = np.zeros_like(x)
    m1 = x < 1
    m2 = (x >= 1) & (x < 2)
    out[m1] = ((12 - 9 * b - 6 * c) * x[m1] ** 3 + (-18 + 12 * b + 6 * c) * x[m1] ** 2 + (6 - 2 * b)) / 6
    out[m2] = ((-b - 6 * c) * x[m2] ** 3 + (6 * b + 30 * c) * x[m2] ** 2 + (-12 * b - 48 * c) * x[m2]
               + (8 * b + 24 * c)) / 6
    return out


def matrix(src, dst):
    ratio = src / dst
    scale = max(ratio, 1.0)
    support = 2.0 * scale
    rows, cols, vals = [], [], []
    for o in range(dst):
        centre = (o + 0.5) * ratio
        left = min(max(int(np.floor(centre - support)), 0), src - 1)
        right = min(max(int(np.ceil(centre + support)), left + 1), src)
        i = np.arange(left, right)
        w = mitchell((i + 0.5 - centre) / scale)
        w = w / w.sum()
        rows += [o] * len(i)
        cols += list(i)
        vals += list(w)
    return sparse.csr_matrix((vals, (rows, cols)), shape=(dst, src))


def web(code):
    h, w = code.shape[:2]
    s = LONG / max(h, w)
    th, tw = round(h * s), round(w * s)
    lin = pq_to_rel(code) * REF_NITS  # nits, Rec.2020
    mh, mw = matrix(h, th), matrix(w, tw)
    out = np.empty((th, tw, 3), np.float32)
    for c in range(3):
        out[..., c] = (mh @ (mw @ lin[..., c].T).T)
    del lin
    y = np.maximum(out @ Y2020, 0)
    coded = rel_to_pq(y / REF_NITS) / 1023.0
    sigma = 0.8
    r = int(np.ceil(3 * sigma))
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma))
    k /= k.sum()
    blur = ndi.convolve1d(ndi.convolve1d(coded, k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
    detail = coded - blur
    cored = np.sign(detail) * np.maximum(np.abs(detail) - 0.016, 0)
    target = pq_to_rel(np.clip(coded + 0.5 * cored, 0, 1) * 1023.0) * REF_NITS
    gain = np.where((cored != 0) & (y > 1e-6), np.clip(target / np.maximum(y, 1e-6), 0.5, 2.0), 1.0)
    out *= gain[..., None]
    return np.clip(np.round(rel_to_pq(np.maximum(out, 0) / REF_NITS)), 0, 1023).astype(np.uint16)


if sys.argv[1] == '--check':
    em = web(load_avif(sys.argv[2])).astype(np.float32)
    ow = load_avif(sys.argv[3]).astype(np.float32)
    print('emulated', em.shape, 'owner web', ow.shape)
    hh, ww = min(em.shape[0], ow.shape[0]), min(em.shape[1], ow.shape[1])
    d = em[:hh, :ww] - ow[:hh, :ww]
    print('code difference: mean %.3f, rms %.3f, p99 |d| %.1f, share |d|>4 %.4f' % (
        d.mean(), np.sqrt((d ** 2).mean()), np.percentile(np.abs(d), 99), (np.abs(d) > 4).mean()))
    sys.exit()
from PIL import Image  # noqa: E402
c = web(load_avif(sys.argv[1]))
import imagecodecs  # noqa: E402
pathlib.Path(sys.argv[2]).write_bytes(imagecodecs.png_encode(c))
print(sys.argv[2], c.shape)
