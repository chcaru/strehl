"""Eight blocks drawn at random before anything was looked at, and the false patches: default, switch, the captured planes. Light only (the master's green as the camera saw it).

    python -B show-st.py <default master> <switch master> <scan folder> <whole npz> <out folder> [<name>:<x>,<y> ...]

random.png: seed 20261223, four textured blocks of any light, then four under 60 DN; 180 px round each at native size; rows default, switch, captured plane (half-size samples,
doubled). One transform a column: white at the 99.5th percentile of the captured crop, gamma 1/2.2. patches.png: the same for the places named, 300 px; the rows are default, switch,
captured sharp plane, and the greatest light any plane has at each point (a value, not a picture of one plane); white 400 DN in every cell.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

a, b, scan, whole, out, *pl = sys.argv[1:]
scan, out = pathlib.Path(scan), pathlib.Path(out)
z = np.load(whole)
A, tex, mR = z['A'], z['tex'], z['mR'] * 15872
M = [tifffile.memmap(f, mode='r') for f in (a, b)]
ref, top = np.load(scan / 'refc.npy', mmap_mode='r')[1], np.load(scan / 'top.npy', mmap_mode='r')
rng = np.random.default_rng(20261223)
cand = [np.argwhere(tex), np.argwhere(tex & (mR < 60))]
places = [tuple(int(v) for v in c[i] * 32 + 16) for c in cand for i in rng.choice(len(c), 4, replace=False)]


def sheet(places, s, rows, name, white=None):
    cols = []
    for y, x in places:
        r, c = min(max(y - s // 2, 0), 6336 - s) // 2 * 2, min(max(x - s // 2, 0), 9504 - s) // 2 * 2
        v = [np.asarray(m[r:r + s, c:c + s, :3], np.float32) @ A for m in M]
        v += [cv2.resize(np.asarray(q[r // 2:(r + s) // 2, c // 2:(c + s) // 2], np.float32), (s, s), interpolation=cv2.INTER_NEAREST) for q in rows]
        w = white / 15872 if white else max(np.percentile(v[2], 99.5), 20 / 15872)
        cols.append(np.vstack([np.pad((np.clip(q / w, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), ((0, 4), (0, 4)), constant_values=255) for q in v]))
        print('%s: middle %d,%d origin %d,%d size %d white %.0f DN; mean light DN, rows: %s' % (name, x, y, c, r, s, w * 15872, [round(float(q.mean() * 15872), 1) for q in v]))
    cv2.imwrite(str(out / name), np.hstack(cols))


sheet(places, 180, [ref], 'random.png')
if pl:
    sheet([tuple(int(v) for v in p.split(':')[1].split(',')[::-1]) for p in pl], 300, [ref, top], 'patches.png', 400)
