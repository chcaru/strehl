"""Lane site-sdr: does today's build develop the same saved edits into the same HDR picture as the build
that made the site's HDR file? The site's HDR source (read only) against candidate 10's HDR export of
the same version's edits (dev/<tag>/hdr.avif), both decoded by libavif to 10-bit PQ codes.

Printed per photograph: the sizes, the mean and the 99.9th percentile of the absolute code difference
(10-bit PQ codes, all channels), the share of samples that differ by more than 4 codes, and the ratio
of mean absolute light (PQ decoded, Rec.2020 luminance weights). A control first: a file against
itself reads 0.

  python hdr_builds.py
"""
import pathlib

import imagecodecs
import numpy as np

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
SITE = {
    'weevil': r'D:\edited\macro\insects\result-edited.avif',
    'white-scarab': r'C:\Users\chris\Pictures\Strehl\strehl-1794242079224-12992-0\result-edited.avif',
    'longhorn': r'C:\Users\chris\Pictures\Strehl\strehl-1794131223145-68328-2\result-edited.avif',
}
W2020 = np.array([0.2627, 0.6780, 0.0593])


def pq_nits(code):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    e = np.clip(code / 1023.0, 0, 1) ** (1 / m2)
    return 10000.0 * (np.maximum(e - c1, 0) / (c2 - c3 * e)) ** (1 / m1)


def compare(a, b):
    d = np.abs(a.astype(np.int32) - b.astype(np.int32))
    la, lb = pq_nits(a[::2, ::2, :3].astype(np.float64)) @ W2020, pq_nits(b[::2, ::2, :3].astype(np.float64)) @ W2020
    return (float(d.mean()), float(np.percentile(d, 99.9)), float(100 * (d > 4).mean()),
            float(lb.mean() / la.mean()))


for tag, site in SITE.items():
    a = imagecodecs.avif_decode(open(site, 'rb').read())
    if tag == 'weevil':
        print('control, site file against itself:', compare(a, a))
    b = imagecodecs.avif_decode(open(S / 'dev' / tag / 'hdr.avif', 'rb').read())
    print(tag, 'shapes', a.shape, b.shape, a.dtype, int(a.max()), int(b.max()))
    if a.shape == b.shape:
        m, p, share, light = compare(a, b)
        print(f'  mean |d| {m:.3f} codes, 99.9th pct {p:.0f}, >4 codes {share:.3f} %, '
              f'light c10/site {light:.4f}')
