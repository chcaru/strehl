"""The one heavy pass: decode the full-size HDR export and the Web export with ffmpeg, check, tile, and measure each tile.

    python tile.py            (under locked.py)
Command run for each picture:  ffmpeg -v error -i <avif> -f rawvideo -pix_fmt yuv444p10le <file>
The Rec.2020 matrix (full range, 10 bits) and the PQ curve are applied here, in float32.
"""
import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

F = pathlib.Path('C:/strehl-scratch/impl/qf-javanicafinish')
W = V.W
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32


def pq(v):
    p = np.power(np.clip(v, 0, 1), 1 / m2)
    return 10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)


def decode(src, w, h, name):
    print(src, 'sha256', hashlib.sha256(src.read_bytes()).hexdigest())
    y = W / 'work' / (name + '.yuv')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-f', 'rawvideo', '-pix_fmt', 'yuv444p10le', str(y)], check=True)
    a = np.fromfile(y, np.uint16).reshape(3, h, w)
    out = np.lib.format.open_memmap(W / 'work' / (name + '.npy'), mode='w+', dtype=np.float32, shape=(h, w, 3))
    for i in range(0, h, 256):
        Y, B, R = (a[k, i:i + 256].astype(np.float32) / 1023 for k in range(3))
        B, R = B - 512 / 1023, R - 512 / 1023
        r, b = Y + 1.4746 * R, Y + 1.8814 * B
        g = (Y - .2627 * r - .0593 * b) / .6780
        out[i:i + 256] = pq(np.stack([r, g, b], -1)).astype(np.float32)
    out.flush()
    del a
    y.unlink()
    return out


a = decode(F / 'runs' / 'p1-HDR.avif', 9504, 6336, 'hdr')
b = decode(F / 'runs' / 'p1-Web.avif', 2546, 1697, 'web')
o = np.load(F / 'work' / 'p1-HDR.npy', mmap_mode='r')            # the finish lane's decode by another program (imagecodecs)
d = [np.abs(np.log10((a[i:i + 64] @ V.LUM) + .01) - np.log10((o[i:i + 64] @ V.LUM) + .01)) for i in range(0, 6336, 640)]
d = np.concatenate(d)
print('against the other decode, difference of log10 light (+0.01 nits), every tenth strip: median %.5f, 99.9 %% %.5f, largest %.4f' % (np.median(d), np.percentile(d, 99.9), d.max()))
print('control, moved one pixel: median %.5f, 99.9 %% %.4f' % tuple(np.percentile(np.abs(np.log10((a[:64, 1:] @ V.LUM) + .01) - np.log10((o[:64, :-1] @ V.LUM) + .01)), (50, 99.9))))
tab = []
for r in range(16):
    for c in range(24):
        t = np.asarray(a[r * 400:(r + 1) * 400, c * 400:(c + 1) * 400])
        y = t @ V.LUM
        tab.append(dict(r=r, c=c, x=c * 400, y=r * 400, black=float((t.max(-1) <= 0).mean()), under_002=float((y < .02).mean()), median=float(np.median(y)), p99=float(np.percentile(y, 99)), top=float(y.max()), top_channel=float(t.max())))
json.dump(tab, open(W / 'work' / 'tiles.json', 'w'), indent=0)
for r in range(0, 16, 2):
    for c in range(0, 24, 2):
        V.save(V.sheet(a, r, c, (1, 8)), W / 'sheets' / ('s_r%02d_c%02d.png' % (r, c)))
        k = [t for t in tab if r <= t['r'] < r + 2 and c <= t['c'] < c + 2]
        if max(t['under_002'] for t in k) > .02:
            V.save(V.sheet(a, r, c, (64,)), W / 'sheets' / ('g_r%02d_c%02d.png' % (r, c)))
for r in range(0, 6, 2):
    for c in range(0, 8, 2):
        V.save(V.sheet(b, r, c, (1, 8)), W / 'web' / ('w_r%02d_c%02d.png' % (r, c)))
print('sheets', len(list((W / 'sheets').glob('s_*'))), 'ground sheets', len(list((W / 'sheets').glob('g_*'))))

import cv2  # noqa: E402

import detect as DT  # noqa: E402

rings, lone, nyq = [], [], []
for r in range(16):
    for c in range(24):
        y0, x0 = max(r * 400 - 14, 0), max(c * 400 - 14, 0)
        y = np.asarray(a[y0:(r + 1) * 400 + 14, x0:(c + 1) * 400 + 14]) @ V.LUM
        inside = lambda p: r * 400 <= p[1] + y0 < (r + 1) * 400 and c * 400 <= p[0] + x0 < (c + 1) * 400  # noqa: E731
        rings += [(p[0] + x0, p[1] + y0) + p[2:] for p in DT.peaks(y) if inside(p)]
        lone += [(p[0] + x0, p[1] + y0) + p[2:] for p in DT.lone(y) if inside(p)]
        if (y > .05).mean() > .8:
            nyq.append((r, c, DT.nyq(y)))
json.dump(dict(rings=rings, lone=lone, nyq=nyq), open(W / 'work' / 'detect.json', 'w'))
v = np.array([p[5] for p in rings])
print('points', len(rings), 'with a ring under half the surround', int((v < .5).sum()), 'under a fifth', int((v < .2).sum()), '; lone', len(lone))
# the ground: everything lit in the export, joined over 12 px; the largest piece is the animal
y = np.concatenate([np.asarray(a[i:i + 256]).max(-1) for i in range(0, 6336, 256)])
lit = (y > 0).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(lit, connectivity=8)
big = np.argsort(-st[1:, 4])[:12] + 1
print('largest lit pieces', [st[k].tolist() for k in big])
g = []
for k in range(1, n):
    if st[k, 4] >= 1 and k != big[0]:
        q = st[k]
        w = y[q[1]:q[1] + q[3], q[0]:q[0] + q[2]][lab[q[1]:q[1] + q[3], q[0]:q[0] + q[2]] == k]
        if w.max() > .02:
            g.append(q.tolist() + [float(w.max()), float(w.sum())])
json.dump(g, open(W / 'work' / 'ground.json', 'w'))
print('lit pieces off the largest one, over 0.02 nits', len(g), '; over 1 nit', sum(q[5] > 1 for q in g))
