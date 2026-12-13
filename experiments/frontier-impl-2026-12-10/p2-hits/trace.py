"""Lane p2-hits: which frame and photosite made a speck? (The census lane's transient.py with this lane's paths.)

    python -I trace.py <arm> <stack> <X> <Y> [thr=150] [workers=6]

For master pixel (X, Y) of render/<arm>, every base four-shot group of the stack: the position on member 0's
sensor through the render's in-focus warp map (maps/<arm>/*.warpmap.txt or render/<arm>/*.warpmap.txt) and the
coverage scale in the arm's log (census.md section 2, "Placement check": good to about 0.15 px in focus), then in
each member the brightest photosite within 4 px of where that member sees the point (the A7CR sequence of
census frames.py). Frames are restored one at a time into C:/strehl-scratch/impl/p2-hits/tmp with the installed
strehl-raw-archive.exe and decoded with rawpy (independent of strehl-raw); the capture is only read. Prints
the frames above thr DN over black with the photosite, its colour and the median of its 9 x 9 neighbourhood,
and the distribution of the per-frame maxima.
"""
import concurrent.futures as cf
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/p2-hits')
os.environ['AUDIT_SCRATCH'] = str(SCR / 'tmp' / 'audit')
sys.path.insert(0, str(HERE.parents[1] / 'frontier-2026-12-10' / 'census'))
import frames  # noqa: E402 - the census lane's decoder, map reader and sequence

pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
arm, stack, X, Y = pos[0], pos[1], float(pos[2]), float(pos[3])
thr = float(kv.get('thr', 150))
mapdir = SCR / 'maps' / arm if (SCR / 'maps' / arm).exists() else SCR / 'render' / arm
maps, meta = frames.read_map(mapdir)
cover = frames.coverage(SCR / 'render' / arm / 'log.txt')
pw, ph = meta['plane']
groups = frames.base_groups(stack)


def to_sensor(idx):
    a, b = maps[idx]
    px = cover * ((X + 0.5) / 2.0 - pw / 2.0)
    py = cover * ((Y + 0.5) / 2.0 - ph / 2.0)
    z = a * (px + 1j * py) + b
    return 2.0 * (z.real + pw / 2.0) - 0.5, 2.0 * (z.imag + ph / 2.0) - 0.5


jobs = []
for k in sorted(maps):
    if (k + 1) not in groups:
        continue
    sx, sy = to_sensor(k)
    for mi, f in enumerate(groups[k + 1]['files']):
        jobs.append((k, mi, f, int(round(sx)), int(round(sy))))


def one(j):
    k, mi, f, cx, cy = j
    cfa, cl, colour, wb = frames.decode(stack, f, SCR / 'tmp' / ('tr%d-%d' % (os.getpid(), hash(f) % 97)))
    sy, sx = frames.SEQ[mi]
    w = cfa[cy - sy - 4:cy - sy + 5, cx - sx - 4:cx - sx + 5]
    jj = np.unravel_index(np.argmax(w), w.shape)
    y, x = cy - sy - 4 + jj[0], cx - sx - 4 + jj[1]
    return k, mi, f, float(w[jj]), x, y, colour[y % 2, x % 2], float(np.median(w))


with cf.ThreadPoolExecutor(int(kv.get('workers', 6))) as ex:
    res = list(ex.map(one, jobs))
mx = np.array([r[3] for r in res])
print('%s (%g, %g): %d frames, coverage %.5f; per-frame maximum within 4 px: median %.0f DN, 99th pct %.0f, largest %.0f'
      % (arm, X, Y, len(res), cover, np.median(mx), np.percentile(mx, 99), mx.max()))
for r in sorted(res, key=lambda r: -r[3])[:12]:
    if r[3] >= thr:
        print('  plane %3d member %d %s: %.0f DN at sensor (%d, %d) %s, neighbourhood median %.0f' % r)
