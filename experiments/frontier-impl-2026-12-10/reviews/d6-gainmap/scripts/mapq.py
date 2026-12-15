"""Review of lane d6-gainmap: what the map's own quality costs. Base at quality 99 as the candidate, map at 80 and 60
(libavif's default); same flags otherwise. Size, and libavif's full-headroom decode for errmap.py.

  python mapq.py <tag>
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

S = pathlib.Path('C:/strehl-scratch/impl/review-d6')
AV = S / 'tools' / 'libavif'
tag = sys.argv[1]
d = S / 'dev' / tag
nits = np.load(d / 'web-hdr-nits.npy')
clli = f'{int(np.ceil(nits.max()))},{int(np.ceil((nits @ np.array([0.2627, 0.6780, 0.0593])).mean()))}'
res = {}
for qm in (80, 60):
    out = d / 'out' / f'gm-q99-map{qm}.avif'
    cmd = [AV / 'avifgainmaputil.exe', 'combine', d / 'web-sdr16.png', d / 'web-hdr-pq16.png', out, '--cicp-base', '1/13/1',
           '--cicp-alternate', '9/16/9', '--clli-alternate', clli, '-q', 99, '--qgain-map', qm, '--depth-gain-map', '8',
           '--yuv-gain-map', '444', '--downscaling', '1', '-y', '444', '-d', '10', '-s', '6', '-j', 'all']
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    t = d / 'out' / 'dec' / f'{out.name}.hfull.png'
    r2 = subprocess.run([str(c) for c in [AV / 'avifgainmaputil.exe', 'tonemap', out, t, '--headroom', 4, '--cicp-output', '9/16/9', '-d', '10']],
                        capture_output=True, text=True)
    res[out.name] = {'exit': [r.returncode, r2.returncode], 'bytes': out.stat().st_size}
print(json.dumps({tag: res}))
with open(S / 'mapq.jsonl', 'a') as f:
    f.write(json.dumps({tag: res}) + '\n')
