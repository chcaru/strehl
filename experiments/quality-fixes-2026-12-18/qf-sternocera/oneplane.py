"""One focus plane as a master of its own, so that it can be developed like the finished picture: no fold, no alignment solve, no restoration, no glint layer.

    python oneplane.py CAPTURE MAP.txt MASTER.tiff DEPTH.tif ORDINAL OUT.tiff OUT.json

First frames of the plane's base, 1/3 s and 1/30 s groups (a plane without its own rungs is refused), each a plain linear demosaic. Where the
base frame is over 80 % of its range the 1/3 s one stands in, and where that is over 80 % the 1/30 s one; the ratios are measured on this plane between 20 and 60 %.
Placed on the master's grid by the render's own map (truth.py), turned upright, and brought to the master's units by one factor a colour, the median over
blocks of 64 px that are sharp in this plane. OUT.json: the factors. A single first frame has more noise and less fine detail than four shots together."""
import importlib.util
import json
import os
import pathlib
import struct
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

import finer as fp

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from groups import groups  # noqa: E402

os.environ.setdefault('JAV_BASE', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/tmp')
sp = importlib.util.spec_from_file_location('look', str(pathlib.Path(__file__).with_name('peek-look.py')))
look = importlib.util.module_from_spec(sp)
sp.loader.exec_module(look)


def build(cap, mapfile, master, depth, o):
    cap = pathlib.Path(cap)
    g = [q for q in groups(cap.name) if q['o'] == o]
    b = [q for q in g if q['tier'] == 'base'][-1]
    hi = [q for q in g if q['tier'] == 'highlight']
    assert len(hi) == 2, 'plane %d has no rungs of its own' % o
    v, k1, k2 = (look.opened(cap / ('frame-%06d.ARW.straw' % q['first']), look.rgb).astype(np.float32) for q in (b, *hi))
    v, k1, k2 = (a[20:20 + 6336, 32:32 + 9504] for a in (v, k1, k2))      # the engine's active area
    ok = lambda a, c, r: (a[..., 1] > .2 * 65535) & (a[..., 1] < .6 * 65535) & (c[..., 1] > 100)      # noqa: E731
    w = ok(k1, k2, 0)
    r2 = np.median(k1[..., 1][w] / k2[..., 1][w])
    w = ok(v, k1, 0)
    r1 = np.median(v[..., 1][w] / k1[..., 1][w])
    mix = lambda a: np.clip((a.max(-1, keepdims=True) / 65535 - .7) / .1, 0, 1)      # noqa: E731
    short = k1 + (k2 * r2 - k1) * mix(k1)
    v = v + (short * r1 - v) * mix(v)
    t = {int(x[0]): [struct.unpack('>d', bytes.fromhex(q))[0] for q in x[2:6]] for x in (y.split() for y in open(mapfile) if y[0].isdigit())}
    ar, ai, br, bi = t[o]
    cover = json.load(open(depth.replace('.tif', '.json')))['cover']['k']
    c = (np.array(v.shape[:2]) - 1) / 2
    m = cover * np.array([[ar, ai], [-ai, ar]])
    v = np.stack([nd.affine_transform(v[..., i], m, offset=c - m @ c + 2 * np.array([bi, br]), order=3, mode='nearest') for i in range(3)], -1)
    M = tifffile.memmap(master)
    f = tifffile.imread(depth)[0]
    H, V = 99, 148
    q = np.abs(f[:H * 4, :V * 4].reshape(H, 4, V, 4).swapaxes(1, 2).reshape(H, V, 16) - o).max(-1) <= 2
    cell = lambda a: a[:H * 64, :V * 64].reshape(H, 64, V, 64, 3).mean((1, 3))      # noqa: E731
    cv, cm = cell(v), cell(np.array(M))
    q &= (cv.min(-1) > 60) & (cm.min(-1) > 0) & (cv.max(-1) < 40000)
    s = np.median(cm[q] / cv[q], 0)
    left = []
    for y in range(256, 6000, 256):
        for x in range(256, 9200, 256):
            if (np.abs(f[y // 16:y // 16 + 16, x // 16:x // 16 + 16] - o) <= 3).mean() > .7:
                left.append(fp.shift(*(np.sqrt(np.abs(fp.band(a[y:y + 256, x:x + 256]))) for a in (np.array(M[..., 1]), v[..., 1]))))
    info = {'plane': o, 'frames': [int(q_['first']) for q_ in (b, *hi)], 'ratio base over 1/3': float(r1), '1/3 over 1/30': float(r2), 'factors': s.tolist(), 'blocks': int(q.sum()),
            'shift left over': np.median(left, 0).round(3).tolist() if left else None}
    return v * s, info


if __name__ == '__main__':
    cap, mp, master, depth, o, out, js = sys.argv[1:]
    v, info = build(cap, mp, master, depth, int(o))
    print(info)
    with tifffile.TiffFile(master) as t:
        desc = t.pages[0].tags['ImageDescription'].value
    pathlib.Path(out).unlink(missing_ok=True)
    tifffile.imwrite(out, np.ascontiguousarray(np.rot90(v)).astype(np.float32), photometric='rgb', description=desc, metadata=None, rowsperstrip=16, software='Strehl scene-linear master v1')
    json.dump(info, open(js, 'w'), indent=1)
