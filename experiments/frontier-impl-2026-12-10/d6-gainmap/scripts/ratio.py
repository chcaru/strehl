"""Lane d6-gainmap: how far apart the two renditions are (log2 of HDR over SDR x 203 nits luminance on lit
pixels), and the PQ error of decoded files against both renditions.

  python ratio.py <tag> [<decoded png> ...]
"""
import sys
import numpy as np
import imagecodecs
sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import proto as P

tag = sys.argv[1]
d = P.S / 'dev' / tag
o = d / 'out'
ref16 = P.read_png(d / 'web-sdr16.png')
refh = np.load(d / 'web-hdr-nits.npy').astype(np.float64)
sdr2020 = np.einsum('ij,...j->...i', np.linalg.inv(P.R2020_TO_709), P.webcopy.srgb_decode(ref16 / 65535.0)) * P.WHITE
print('baseline SDR*203 vs HDR', P.hdr_compare(sdr2020, refh))
ys, yh = sdr2020 @ P.Y2020, refh @ P.Y2020
m = (ys > 0.5) | (yh > 0.5)
r = np.log2((yh[m] + 0.01) / (ys[m] + 0.01))
print('log2 HDR/SDR luminance on lit: pcts 1,5,25,50,75,95,99,99.9', np.percentile(r, [1, 5, 25, 50, 75, 95, 99, 99.9]).round(3))
print('share |log2|>0.05', float((np.abs(r) > 0.05).mean()), ' >0.25', float((np.abs(r) > 0.25).mean()))
for name in sys.argv[2:]:
    a = P.read_png(o / 'dec' / name)
    print(name, a.dtype, a.shape, a.max())
    nits = P.pq_decode(a[..., :3].astype(np.float64) / 65535.0)
    print(' vs HDR', P.hdr_compare(nits, refh))
    print(' vs SDR*203', P.hdr_compare(nits, sdr2020))
