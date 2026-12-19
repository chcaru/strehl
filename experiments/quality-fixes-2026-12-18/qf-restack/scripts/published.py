"""qf-restack: the published files this lane compares against. For each: path, size, time, SHA-256 against the
projects.json record of its export (identity), then the PQ codes decoded once into scratch (.npy).

    python -I published.py <projects.json copy> <npy dir>
"""
import datetime
import hashlib
import json
import pathlib
import sys

import imagecodecs
import numpy as np

PUB = pathlib.Path(r'D:\edited\macro\insects')
FILES = {
    'ggs': 'green-gold-scarab-result-HDR.avif',
    'gs': 'green-scarab-result-HDR-2.avif',
    'gw': 'glitter-weevil-result-HDR (3).avif',
    'dfly': 'dragonfly-result-HDR.avif',
    'bfly': 'butterfly-result-HDR-2.avif',
    'hq': 'harlequin-beetle-result-HDR.avif',
    'lyc': 'lycorma-delicatula-result-HDR.avif',
}
d = json.load(open(sys.argv[1], encoding='utf-8'))
by_sha = {e['sha256']: e for e in d['photo_exports']}
npy = pathlib.Path(sys.argv[2])
npy.mkdir(parents=True, exist_ok=True)
for tag, name in FILES.items():
    p = PUB / name
    raw = p.read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    e = by_sha.get(h)
    print('%s %s bytes %d mtime %s sha256 %s record %s' % (
        tag, name, len(raw), datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
        h[:16], ('%s %s speed %s' % (pathlib.Path(e['path']).name,
                                     datetime.datetime.fromtimestamp(e['created']).strftime('%Y-%m-%d %H:%M'),
                                     e['settings'].get('speed'))) if e else 'NOT FOUND'), flush=True)
    out = npy / ('pub-%s.npy' % tag)
    if not out.exists():
        a = imagecodecs.avif_decode(raw)
        np.save(out, a.astype(np.uint16))
        print('   decoded', a.shape, a.dtype, int(a.max()), flush=True)
    del raw
