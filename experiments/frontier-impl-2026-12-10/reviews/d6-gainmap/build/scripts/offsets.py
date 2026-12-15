"""Review of the d6-gainmap build: is the sub-1-nit error partly a bias from the regulariser?

The writer computes g = log2((hdr/203 + d) / (sdr + d)) with d = 2^-14, but stores offsets 0, so a viewer computes
sdr * 2^g, which is darker than the rendition wherever sdr is near d and hdr differs from sdr. Simulated from the
file's own decoded base, map codes and metadata (the specification's formula matched libavif's tonemap to 0.14 to
0.48 PQ codes rms, results/<tag>.json): the HDR side as written (offsets 0), and as a viewer would compute it if
the metadata carried base and alternate offsets d (the same map codes; no re-encoding). Ground: offsets d with the
ground's -24 stops give (s + d) * 2^-24 - d < 0, clamped to 0.

  python offsets.py <tag>
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/review-d6b/scripts')
from hdrside import M709_TO_2020, Y2020, de_itp, pq_encode, read_png, srgb_decode  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/review-d6b')
tag = sys.argv[1]
d = S / 'web' / tag
rep = json.loads((d / 'report.json').read_text())
W, H = rep['renditions']['width'], rep['renditions']['height']
hdr_r = np.fromfile(d / 'hdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
meta = json.loads((d / 'dec' / 'meta.json').read_text())
base = srgb_decode(imagecodecs.avif_decode((d / 'web-gm.avif').read_bytes()).astype(np.float64) / 1023.0) @ M709_TO_2020.T
mp = read_png(d / 'dec' / 'map.png')[..., :3].astype(np.float64)
codes = np.round(mp * 1023.0 / 65535.0) if mp.max() > 1023 else mp
ch = meta['channels']
lo = np.array([c['min'] for c in ch])
hi = np.array([c['max'] for c in ch])
gam = np.array([c['gamma'] for c in ch])
g = lo + (hi - lo) * (codes / 1023.0) ** (1 / gam)
D = 1.0 / 16384.0
Yr = hdr_r @ Y2020
sub = (Yr < 1.0) & (Yr > 0)
ground = hdr_r.max(-1) == 0
res = {'tag': tag}
for name, got in (('offsets 0 (as written)', base * np.exp2(g) * 203.0),
                  ('offsets d (metadata change only)', np.maximum((base + D) * np.exp2(g) - D, 0) * 203.0)):
    de = de_itp(got, hdr_r)
    e12 = (pq_encode(got @ Y2020) - pq_encode(Yr)) * 4095
    res[name] = {'under_1_nit_dE_ITP_p50_p90': [float(np.percentile(de[sub], q)) for q in (50, 90)],
                 'under_1_nit_signed_pq12_mean': float(e12[sub].mean()),
                 'from_1_nit_dE_ITP_p50': float(np.percentile(de[Yr >= 1], 50)),
                 'ground_max_nits': float((got @ Y2020)[ground].max()) if ground.any() else None}
print(json.dumps(res))
with open(S / 'results' / 'offsets.jsonl', 'a') as f:
    f.write(json.dumps(res) + '\n')
