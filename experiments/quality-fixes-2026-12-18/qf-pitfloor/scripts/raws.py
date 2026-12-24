"""Windows of single captured planes, straight from the RAWs, brought to the master's own grid.

    python -B raws.py get <animal> <planes> [shots]        planes: a-b/step or a list; shots: 1 or 1234 (default 1)
Archives are read in place, unpacked one at a time into a private folder that is emptied at once, and only the windows round the named places are kept
(G:/strehl-work/qf-pitfloor/raw/<animal>/fNNNNNN.npz). One thread, one core, below normal priority, and a pause as long as the work after each file:
light enough to run beside a timing. sheet.py shows them.

Geometry: strehl's warp map (reference -> frame, 2 px planes), the cover scale of the depth file, the shots' whole-photosite offsets. No lateral colour
correction and no sub-photosite correction: green is what is judged.
"""
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

import numpy as np
import psutil

from look import ARMS, W

G = pathlib.Path('G:/strehl-work/qf-pitfloor')
PACK = 'C:/strehl-scratch/impl/qf-pitfloor/bin/strehl-raw-archive.exe'
MAPS = {'cy': ('G:/strehl-work/qf-c27/maps/cyphogastra-night.warpmap.txt', ARMS['ci']),
        'be': ('C:/strehl-scratch/impl/qf-sternocera/stage-c/maps/A.txt', ARMS['bi'])}
# upright picture px. P: a pit floor, F: a flat patch. Chosen on the masters before any plane was decoded.
PLACES = {'cy': {'P1': (3970, 3936), 'P2': (3976, 4053), 'P3': (3961, 3783), 'F1': (3130, 6575), 'F2': (4096, 4180), 'F3': (3616, 3596)},
          'be': {'P1': (4950, 3580), 'P2': (4587, 3810), 'F1': (3800, 3130), 'F2': (2080, 2850), 'F3': (2505, 2850), 'F4': (2980, 3230)}}
HALF, EDGE = 112, 12
C = 4751.5 + 3167.5j          # centre of the picture, master px


class Stack:
    def __init__(s, a):
        m, out = MAPS[a]
        f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
        s.P = [[f(x) for x in re.findall(r'\b([0-9a-f]{16})\b', q)[:4]] for q in open(m) if re.match(r'\d+ placed', q)]
        s.G = json.load(open(out + '/result.four-shot-groups.json'))['groups']
        s.k = json.load(open(out + '/result.depth.json'))['cover']['k']
        assert len(s.P) == len(s.G)

    def at(s, i, z):
        """Master px (complex) to the frame's active photosites."""
        a, b = s.P[i][0] + 1j * s.P[i][1], s.P[i][2] + 1j * s.P[i][3]
        return 2 * (a * ((z - C) * s.k / 2) + b) + C

    def files(s, i, shots):
        first = int(re.search(r'frame-(\d+)', s.G[i]['member1']).group(1))
        return [(m, first + m - 1, re.sub(r'frame-\d+', 'frame-%06d' % (first + m - 1), s.G[i]['member1'])) for m in shots]


def corner(S, i, place):
    ux, uy = place
    z = S.at(i, complex(W - 1 - uy, ux))
    return int(z.real) // 2 * 2 - HALF - EDGE, int(z.imag) // 2 * 2 - HALF - EDGE


def planes(t):
    if '-' in t:
        r, _, st = t.partition('/')
        a, b = map(int, r.split('-'))
        return list(range(a, b + 1, int(st or 1)))
    return [int(v) for v in t.split(',')]


def get(a, t, shots):
    import rawpy
    me = psutil.Process()
    me.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    me.cpu_affinity([psutil.cpu_count() - 1])
    S, out, top = Stack(a), G / 'raw' / a, 0
    out.mkdir(parents=True, exist_ok=True)
    tmp = G / 'raw' / 'tmp'
    tmp.mkdir(exist_ok=True)
    for i in planes(t):
        for m, n, f in S.files(i, shots):
            o = out / ('f%06d.npz' % n)
            if o.exists():
                continue
            t0 = time.time()
            d = pathlib.Path(tempfile.mkdtemp(dir=tmp))
            subprocess.run([PACK, 'restore', f, '--output-dir', str(d)], check=True, capture_output=True, creationflags=0x4000)
            with rawpy.imread(str(next(d.iterdir()))) as r:
                v = r.raw_image_visible.copy()[20:20 + 6336, 32:32 + 9504]
            shutil.rmtree(d)
            side = 2 * (HALF + EDGE)
            keep = {}
            for p, q in PLACES[a].items():
                x, y = corner(S, i, q)
                keep[p] = v[y - 2:y + side + 2, x - 2:x + side + 2].copy()          # 2 px more each way, for the shots' offsets
                assert keep[p].shape == (side + 4, side + 4)
            np.savez(o, **keep)
            top = max(top, me.memory_info().peak_wset)
            print('plane', i, 'shot', m, 'frame', n, '%.1f s' % (time.time() - t0), flush=True)
            time.sleep(max(1., time.time() - t0))
    print('peak working set %.2f GB' % (top / 2 ** 30))


if __name__ == '__main__':
    get(sys.argv[2], sys.argv[3], [int(c) for c in (sys.argv[4] if len(sys.argv) > 4 else '1')])
