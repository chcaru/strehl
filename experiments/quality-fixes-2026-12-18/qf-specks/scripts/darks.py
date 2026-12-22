"""qf-specks: one-frame events on night 11's dark frames (lamp off, so nothing real can be mistaken for one).

    python -I darks.py <out npz>

Blocks of up to 16 frames of one shutter and ISO. Each frame less the median of its block; an excursion is a site over
15 DN (11 sigma of the model at black). Clusters: sites over 8 sigma joined where they touch (8-connected), kept when
the brightest is over 15 DN. Saved: every excursion (frame, x, y, dn) and every cluster (frame, x, y, peak, sum, sites,
width, height), and the frames' shutter, ISO, time and mean level. The analysis is darkstat.py."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

frames = []
for part in ('D-early', 'D'):
    for d in sorted((sp.N11 / part).iterdir()):
        for g in sp.groups(d):
            for m, f in enumerate(g['files']):
                frames.append((part, str(d), f, g['shutter'], g['iso'], g['ms'], m))
blocks = {}
for i, f in enumerate(frames):
    blocks.setdefault((f[0], f[1]), []).append(i)
exc, clu, meta = [], [], np.zeros((len(frames), 5))
for key, idx in blocks.items():
    for s in range(0, len(idx), 16):
        part = idx[s:s + 16]
        with ThreadPoolExecutor(4) as ex:
            A = np.stack(list(ex.map(lambda i: sp.decode(frames[i][1], frames[i][2]), part)))
        med = np.empty(A.shape[1:], np.int16)                 # the upper middle of the block, whole DN
        def rows(r):
            med[r:r + 64] = np.partition(A[:, r:r + 64], len(part) // 2, axis=0)[len(part) // 2]
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(rows, range(0, sp.H, 64)))
        for j, i in enumerate(part):
            f = frames[i]
            d = (A[j] - med).astype(np.int32)
            meta[i] = (f[3], f[4], f[5], f[6], A[j].mean())
            sg = sp.sigma(0.0, f[4])
            y, x = np.nonzero(d > 11 * sg)
            exc.append(np.c_[np.full(len(y), i), x, y, d[y, x]].astype(np.float32))
            lab, n = ndi.label(d > sp.K * sg, np.ones((3, 3)))
            done = set()
            for k in np.argsort(-d[y, x]):                    # brightest first; a cluster is read in a 41 x 41 window
                l = lab[y[k], x[k]]
                if l in done:
                    continue
                done.add(l)
                y0, x0 = max(y[k] - 20, 0), max(x[k] - 20, 0)
                b = (slice(y0, y[k] + 21), slice(x0, x[k] + 21))
                q = d[b] * (lab[b] == l)
                yy, xx = np.nonzero(q)
                clu.append((i, x[k], y[k], q.max(), q.sum(), len(yy), np.ptp(xx) + 1, np.ptp(yy) + 1))
        print(key[0], frames[part[0]][3], 's iso', frames[part[0]][4], len(part), 'frames; mean level', np.round(meta[part, 4].mean(), 3), flush=True)
np.savez(sys.argv[1], exc=np.concatenate(exc), clu=np.array(clu, np.float64), meta=meta, names=np.array([f[1] + '\\' + f[2] for f in frames]))
