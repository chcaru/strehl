"""qf-depthwin2: are the audit's "lost detail" tiles thin structure or one glint? Read only.

    python -I glinttiles.py <audit tiles.npz> <today master.tiff> <arm master.tiff>

Recomputes the audit's selection (audit.py: textured tiles, band-1 rms over 4 x the smoothest lit tenth's
median; failing = band 1 or band 2 ratio under 0.85) from its tiles file, then per failing tile, from the masters
(the audit's bands on luma, tile plus a 16 px margin): the share of today's band energy in the top 1 % of the tile's
pixels; the band ratios as the audit reads them; and the same ratios with glint pixels masked on both sides
(luma over 1 in today or the arm, grown by 2 px). A tile that passes once glints are masked lost a glint, not a
thin structure.
"""
import sys

import numpy as np
import scipy.ndimage as ndi
import tifffile

T, M = 64, 16
LUMA = np.array([0.2126, 0.7152, 0.0722])
d = np.load(sys.argv[1])
mt, b1t, b1a, b2t, b2a = (d[k] for k in ('mt', 'b1t', 'b1a', 'b2t', 'b2a'))
lit = mt > 0.01
rel = np.where(lit, b1t / np.maximum(mt, 1e-9), np.inf)
smooth = lit & (rel <= np.percentile(rel[lit], 10))
tex = b1t > 4 * np.median(b1t[smooth])
r1, r2 = b1a / np.maximum(b1t, 1e-12), b2a / np.maximum(b2t, 1e-12)
fail = tex & ((r1 < 0.85) | (r2 < 0.85))
print('textured %d, failing %d' % (tex.sum(), fail.sum()))
today, arm = (tifffile.memmap(p, mode='r') for p in sys.argv[2:4])
H, W = today.shape[:2]


def bands(y):
    g07, g14, g28 = (ndi.gaussian_filter(y, s) for s in (0.7, 1.4, 2.8))
    return g07 - g14, g14 - g28


rows, passed = [], 0
for ty, tx in zip(*np.nonzero(fail)):
    x0, y0 = tx * T, ty * T
    xa, ya = max(x0 - M, 0), max(y0 - M, 0)
    xb, yb = min(x0 + T + M, W), min(y0 + T + M, H)
    lt, la = (np.asarray(m[ya:yb, xa:xb, :3], np.float64) @ LUMA for m in (today, arm))
    inner = (slice(y0 - ya, y0 - ya + T), slice(x0 - xa, x0 - xa + T))
    glint = ndi.binary_dilation((lt > 1) | (la > 1), iterations=2)[inner]
    keep = ~glint
    out = []
    for bt, ba in zip(bands(lt), bands(la)):
        et, ea = bt[inner] ** 2, ba[inner] ** 2
        top = np.sort(et.ravel())[::-1]
        share = top[:max(1, et.size // 100)].sum() / et.sum()
        full = np.sqrt(ea.mean() / et.mean())
        masked = np.sqrt(ea[keep].mean() / et[keep].mean()) if keep.sum() > 64 else np.nan
        out += [share, full, masked]
    ok = np.nanmin([out[2], out[5]]) >= 0.85
    passed += ok
    rows.append((x0, y0, glint.mean(), lt[inner].max(), la[inner].max(), *out, ok))
print('failing tiles that pass with glints masked: %d of %d' % (passed, len(rows)))
print('tile (x, y) | glint share | today max, arm max | band 1: top-1%% share, ratio, masked | band 2: same | '
      'passes masked')
for r in sorted(rows, key=lambda r: min(r[6], r[9])):
    print('(%5d, %5d) | %.3f | %6.2f %6.2f | %.2f %.3f %.3f | %.2f %.3f %.3f | %s' % r)
