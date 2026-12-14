import sys
import numpy as np
sys.path.insert(0, 'C:/strehl-scratch/impl/d6-gainmap/scripts')
import proto as P

tag, name = sys.argv[1], sys.argv[2]
d = P.S / 'dev' / tag
refh = np.load(d / 'web-hdr-nits.npy').astype(np.float64)
h, w, _ = refh.shape
f = d / 'out' / 'dec' / name
if name.endswith('.raw'):
    p = np.fromfile(f, '<u4')[: h * w].reshape(h, w)
    c = np.stack([(p >> (10 * i)) & 1023 for i in range(3)], -1).astype(np.float64)
    print('alpha bits', np.unique(p >> 30)[:5], 'code min/max', c.min(), c.max())
    nits = P.pq_decode(c / 1023)
else:
    a = P.read_png(f)
    nits = P.pq_decode(a[..., :3].astype(np.float64) / 65535.0)
yr, yg = refh @ P.Y2020, nits @ P.Y2020
for lo, hi in ((0, 0.1), (0.1, 1), (1, 10), (10, 50), (50, 203), (203, 1e9)):
    m = (yr >= lo) & (yr < hi)
    if not m.any():
        continue
    e = (P.pq_encode(nits[m]) - P.pq_encode(refh[m])) * 1023
    print(f'ref lum {lo}-{hi} nits share {m.mean():.4f} rms {np.sqrt((e**2).mean()):.2f} mean {e.mean():.2f} '
          f'light ratio {yg[m].mean()/yr[m].mean():.3f}')
for ch in range(3):
    m = yr > 5
    print('channel', ch, 'ratio got/ref (lum>5)', float(np.median(nits[m, ch] / np.maximum(refh[m, ch], 1e-3))))
