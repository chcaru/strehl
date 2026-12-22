"""Cuts windows of the raws of javanica pass 1 round a few places of the picture, for every plane that has a 0.6 s group.

    python -I rawcut.py <warp map> <out.npz>     (under the lock: run.py's @scan)

Per window and plane: the four 0.6 s and the four 6 s shots (DN over black, int16), 280 px square, with the sensor position
of the window's corner and the plane's placement. The capture is only read; an archive is restored into scratch and removed.
Reading helpers after lane qf-javanicafinish's trace.py."""
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy

C = pathlib.Path('C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651')
W = pathlib.Path('C:/strehl-scratch/impl/qf-glintsquares/flakes')
TOOL = str(W / 'strehl-raw-archive.exe')
SW, SH, N, K = 9504, 6336, 280, 0.9584691840040518
AT = {'flakes': (3280, 5095), 'rim': (2050, 1150), 'rimtop': (2010, 1080)}


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]                                   # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def to_sensor(x, y, w):
    ar, ai, bx, by = w
    x, y = (x + .5 - SW / 2) * K, (y + .5 - SH / 2) * K
    return ar * x - ai * y + 2 * bx + SW / 2 - .5, ai * x + ar * y + 2 * by + SH / 2 - .5


def raw(name):
    with tempfile.TemporaryDirectory(dir=W) as t:
        subprocess.run([TOOL, 'restore', str(C / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            return r.raw_image[20:20 + SH, 32:32 + SW].astype(np.int32).copy() - 512


if __name__ == '__main__':
    w = placements(sys.argv[1])
    g = {}
    for s in open(C / 'events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        if e['event'] == 'capture_buffered':
            g.setdefault(e['data']['ordinal'], {})[e['data'].get('tier') or 'base'] = [x['name'] for x in e['data']['response']['files']]
    planes = [o for o in sorted(g) if len(g[o]) == 2 and o in w]
    out = {'planes': np.array(planes), 'placements': np.array([w[o] for o in planes])}
    corner = {}
    for n, (x, y) in AT.items():
        corner[n] = []
        for o in planes:
            a, b = to_sensor(x, y, w[o])
            corner[n].append((int(a - N / 2) & ~1, int(b - N / 2) & ~1))
        out[n + '-corner'] = np.array(corner[n])

    def one(i):
        r = {}
        for t in g[planes[i]]:
            A = [raw(f) for f in g[planes[i]][t]]
            for n in AT:
                x, y = corner[n][i]
                r[n, t] = np.stack([a[y:y + N, x:x + N] for a in A]).astype(np.int16)
        print('plane', planes[i], flush=True)
        return r
    with ThreadPoolExecutor(5) as ex:
        R = list(ex.map(one, range(len(planes))))
    for n in AT:
        for t in ('base', 'short'):
            k = 'base' if t == 'base' else next(q for q in g[planes[0]] if q != 'base')
            out['%s-%s' % (n, t)] = np.stack([r[n, k] for r in R])
    np.savez(sys.argv[2], **out)
    print('done', {k: v.shape for k, v in out.items()})
