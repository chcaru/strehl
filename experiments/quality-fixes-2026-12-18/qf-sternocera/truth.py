"""Item 5: which arm is nearer to the light the camera saw? Single frames of the sharp plane against both masters.

    python truth.py CAPTURE DEPTH.tif BODY.npy OUT.json BASE.tiff ARM.tiff ORDINAL,ORDINAL,... MAP.txt

For each plane one base frame (member 1, plain linear demosaic, no fold) is placed on the baseline by the render's own solved map; the shift
left over is read on tiles that are sharp there and printed. Blocks of 64 px whose best focus
lies within 3 planes of 8 units all over, with no clipped site. Light: log(master / frame), its median over the blocks of that plane where the arms agree within 1 %
taken off (the scale of light). Error: its absolute value. Detail: how well the band of finer.py correlates with the frame's, at the peak.
Changed blocks: the arms differ by more than 3 % in light. Controls: the same figures on blocks the switch leaves alone, and against the frame of a plane 40
planes away (a wrong truth), where the arm must not win."""
import importlib.util
import json
import os
import pathlib
import sys

import numpy as np
import tifffile

import finer as fp

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from groups import groups  # noqa: E402

os.environ.setdefault('JAV_BASE', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/tmp')
sp = importlib.util.spec_from_file_location('look', str(pathlib.Path(__file__).with_name('peek-look.py')))
look = importlib.util.module_from_spec(sp)
sp.loader.exec_module(look)

cap, depth, body, out, *ms = sys.argv[1:7]
ords = list(map(int, sys.argv[7].split(',')))
cap = pathlib.Path(cap)
M = [np.array(tifffile.memmap(f)[..., 1]) for f in ms]
f, con = tifffile.imread(depth)
s, k = 64, 4
H, V = 99, 148
cut = lambda v: v[:H * s, :V * s].reshape(H, s, V, s).swapaxes(1, 2).reshape(-1, s, s)      # noqa: E731
q = f[:H * k, :V * k].reshape(H, k, V, k).swapaxes(1, 2).reshape(H * V, -1)
ins = np.load(body)[:H * 8, :V * 8].reshape(H, 8, V, 8).mean((1, 3)).ravel() == 1
base = {g['o']: g['first'] for g in groups(cap.name) if g['tier'] == 'base'}
L = [cut(m).mean((1, 2)) for m in M]
B = [cut(fp.band(m)) for m in M]
win = np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
import struct  # noqa: E402

from scipy import ndimage as nd  # noqa: E402
warp = {int(t[0]): [struct.unpack('>d', bytes.fromhex(v))[0] for v in t[2:6]] for t in (x.split() for x in open(sys.argv[8]) if x[0].isdigit())}
cover = json.load(open(depth.replace('.tif', '.json')))['cover']['k']


def placed(g, o):
    """The frame on the master's grid: reference = centre + cover (result - centre), frame = centre + a (reference - centre) + b, plane px.
    Two px more across: rawpy's visible area starts two columns before the engine's (read on sharp tiles, the same in every plane)."""
    ar, ai, br, bi = warp[o]
    cy, cx = (g.shape[0] - 1) / 2, (g.shape[1] - 1) / 2
    m = cover * np.array([[ar, ai], [-ai, ar]])      # rows (y, x); the image's y runs down
    return nd.affine_transform(g, m, offset=np.array([cy, cx]) - m @ [cy, cx] + 2 * np.array([bi, br]) + [0, 2], order=3, mode='nearest')


rows = []
for o in ords:
    g = look.opened(cap / ('frame-%06d.ARW.straw' % base[o]), look.rgb)[..., 1].astype(np.float32)
    y0, x0 = (g.shape[0] - M[0].shape[0]) // 2, (g.shape[1] - M[0].shape[1]) // 2
    g = g[y0:y0 + M[0].shape[0], x0:x0 + M[0].shape[1]]
    g = placed(g, o)
    left = [fp.shift(np.sqrt(np.abs(fp.band(M[0][y:y + 256, x:x + 256]))), np.sqrt(np.abs(fp.band(g[y:y + 256, x:x + 256])))) for y in range(256, 6000, 256)
            for x in range(256, 9200, 256) if (np.abs(f[y // 16:y // 16 + 16, x // 16:x // 16 + 16] - o) <= 3).mean() > .8]
    print(o, 'sharp tiles', len(left), 'shift left over, median, and its spread', np.median(left, 0).round(2), np.median(np.abs(np.array(left) - np.median(left, 0)), 0).round(2)) if left else None
    c = cut(g)
    lg, clip = c.mean((1, 2)), c.max((1, 2)) > 60000
    bg = cut(fp.band(g))
    for name, near in (('sharp', np.abs(q - o).max(1) <= 3), ('wrong plane', np.abs(np.abs(q - o) - 40).max(1) <= 3)):
        i = np.where(near & ins & ~clip & (lg > 20))[0]
        if len(i) < 30:
            continue
        r = [np.log(l[i] / lg[i]) for l in L]
        same = np.abs(r[1] - r[0]) < .01
        if same.sum() < 15:
            continue
        r = [v - np.median(v[same]) for v in r]
        d = []
        for b in B:
            p = fp.peak(b[i] * win, bg[i] * win)
            d.append(p / np.sqrt(((b[i] * win) ** 2).mean((1, 2)) * ((bg[i] * win) ** 2).mean((1, 2))))
        rows += [(name, o, int(j), float(a), float(z), float(da), float(dz)) for j, a, z, da, dz in zip(i, r[0], r[1], *d)]
res = {}
for name in ('sharp', 'wrong plane'):
    R = np.array([x[1:] for x in rows if x[0] == name])
    if not len(R):
        continue
    ch = np.abs(R[:, 3] - R[:, 2]) > .03
    for t, w in (('changed', ch), ('left alone', ~ch)):
        if w.sum():
            v = R[w]
            res[name + ', ' + t] = {'blocks': int(w.sum()), 'light off, median, base and arm': np.median(np.abs(v[:, 2:4]), 0).round(4).tolist(),
                                    'light, signed median': np.median(v[:, 2:4], 0).round(4).tolist(), 'arm nearer in light': round(float((np.abs(v[:, 3]) < np.abs(v[:, 2])).mean()), 3),
                                    'detail shared, median': np.median(v[:, 4:6], 0).round(4).tolist(), 'arm shares more': round(float((v[:, 5] > v[:, 4]).mean()), 3)}
print(json.dumps(res, indent=1))
json.dump({'summary': res, 'rows': rows}, open(out, 'w'))
