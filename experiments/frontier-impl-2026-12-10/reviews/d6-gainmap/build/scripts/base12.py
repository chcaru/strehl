"""Review of the d6-gainmap build: would a 12-bit base cure the error under 1 nit? A libavif stand-in (libavif's map,
offsets 1/64): the same uncoded renditions combined with a 10-bit and a 12-bit base, map 10-bit, quality 99 for both;
libavif's tonemap at full headroom; deltaE ITP under 1 nit and from 1 nit; sizes. Only the base's depth differs.

  python base12.py <tag>
"""
import json
import pathlib
import subprocess
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/review-d6b/scripts')
from hdrside import Y2020, de_itp, pq_decode, pq_encode, read_png  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/review-d6b')
AV = S / 'tools' / 'libavif'
tag = sys.argv[1]
d = S / 'web' / tag
o = d / 'b12'
o.mkdir(exist_ok=True)
rep = json.loads((d / 'report.json').read_text())
W, H = rep['renditions']['width'], rep['renditions']['height']
sdr = np.fromfile(d / 'sdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
hdr = np.fromfile(d / 'hdr.f32', '<f4').reshape(H, W, 3).astype(np.float64)
(o / 'sdr16.png').write_bytes(imagecodecs.png_encode(np.round(np.clip(sdr, 0, 1) * 65535).astype(np.uint16)))
(o / 'hdr16.png').write_bytes(imagecodecs.png_encode(np.round(pq_encode(hdr) * 65535).astype(np.uint16)))
clli = f'{int(np.ceil(hdr.max()))},{int(np.ceil((hdr @ Y2020).mean()))}'
Yr = hdr @ Y2020
sub = (Yr < 1) & (Yr > 0)
res = {'tag': tag}
for depth in (10, 12):
    f = o / f'gm-base{depth}.avif'
    r = subprocess.run([str(c) for c in [AV / 'avifgainmaputil.exe', 'combine', o / 'sdr16.png', o / 'hdr16.png', f,
                        '--cicp-base', '1/13/1', '--cicp-alternate', '9/16/9', '--clli-alternate', clli, '-q', 99,
                        '--qgain-map', 99, '--depth-gain-map', 10, '--yuv-gain-map', '444', '-y', '444', '-d', depth,
                        '-s', 6, '-j', 'all']], capture_output=True, text=True)
    t = o / f'gm-base{depth}.full.png'
    r2 = subprocess.run([str(c) for c in [AV / 'avifgainmaputil.exe', 'tonemap', f, t, '--headroom', 4,
                         '--cicp-output', '9/16/9', '-d', '12']], capture_output=True, text=True)
    got = pq_decode(read_png(t)[..., :3].astype(np.float64) / 65535.0)
    de = de_itp(got, hdr)
    res[f'base {depth}-bit'] = {'exit': [r.returncode, r2.returncode], 'bytes': f.stat().st_size,
                                'under_1_nit_dE_ITP_p50_p90': [float(np.percentile(de[sub], q)) for q in (50, 90)],
                                'from_1_nit_dE_ITP_p50': float(np.percentile(de[Yr >= 1], 50))}
print(json.dumps(res))
with open(S / 'results' / 'base12.jsonl', 'a') as fh:
    fh.write(json.dumps(res) + '\n')
