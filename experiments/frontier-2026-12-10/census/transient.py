"""Census lane: which frame holds a ground speck? Every base plane, all four members: the brightest raw
photosite within 4 px of the master position mapped through the render's map. Prints the frames above `thr`
DN, and the distribution over all frames (median, 99th pct of the per-frame maximum).

  python transient.py <tag> <stack> <X> <Y> [thr=150] [workers=6]
"""
import concurrent.futures as cf
import pathlib, sys, os
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, stack, X, Y = pos[0], pos[1], float(pos[2]), float(pos[3]); thr = float(kv.get('thr', 150))
P = frames.Placer(tag, stack)
jobs = []
for k in sorted(P.maps):
    if (k + 1) not in P.groups:
        continue
    sx, sy = P.to_sensor(k, np.array([X]), np.array([Y]))
    for mi, f in enumerate(P.groups[k + 1]['files']):
        jobs.append((k, mi, f, int(round(sx[0])), int(round(sy[0]))))
def one(j):
    k, mi, f, cx, cy = j
    cfa, cl, colour, wb = frames.decode(stack, f, frames.SCR / 'tmp' / ('tr%d-%d' % (os.getpid(), hash(f) % 97)))
    sy, sx = frames.SEQ[mi]
    w = cfa[cy - sy - 4:cy - sy + 5, cx - sx - 4:cx - sx + 5]
    jj = np.unravel_index(np.argmax(w), w.shape)
    return k, mi, f, float(w[jj]), cx - sx - 4 + jj[1], cy - sy - 4 + jj[0], colour[(cy - sy - 4 + jj[0]) % 2, (cx - sx - 4 + jj[1]) % 2], float(np.median(w))
with cf.ThreadPoolExecutor(int(kv.get('workers', 6))) as ex:
    res = list(ex.map(one, jobs))
mx = np.array([r[3] for r in res])
print('%s (%g, %g): %d frames; per-frame maximum within 4 px: median %.0f DN, 99th pct %.0f, largest %.0f' % (tag, X, Y, len(res), np.median(mx), np.percentile(mx, 99), mx.max()))
for r in sorted(res, key=lambda r: -r[3])[:12]:
    if r[3] >= thr:
        print('  plane %3d member %d %s: %.0f DN at sensor (%d, %d) %s, neighbourhood median %.0f' % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]))
