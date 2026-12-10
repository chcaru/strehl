"""Reduced output: resize after the tone curve (the product's order) against resize in scene-linear light
before it. Same filter both ways (box over an integer factor), so only the order differs.

  python resize_order.py <name> <scene pickle> <factor> x,y[,s] ...

For each native region (s px, default 1520) reduced by the factor:
  D  develop at native size, then average the display-linear values (the product: develop -> resize)
  S  average the master in scene-linear light, then develop (what a coarser sensor would have recorded)
with the product default chain (A) and the proposed chain (C). Reported: mean display luminance, the share
of output pixels brighter than display 0.8, and the 99.9th percentile, per variant; strips AD AS CD CS.
"""
import json
import pathlib
import pickle
import sys
import numpy as np
import rl, matte, pipe

name, scp, f = sys.argv[1], sys.argv[2], int(sys.argv[3])
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
sc = pipe.Scene.__new__(pipe.Scene)
sc.m, sc.mt, sc.ped, sc.sy, sc.gain, sc.median, sc.top_master, sc.target, sc.lat, sc.shrink_k = m, mt, S['ped'], S['sy'], S['gain'], S['median'], S['top'], S['target'], None, 3.0


def box(a, f):
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    return a[:h, :w].reshape(h // f, f, w // f, f, -1).mean((1, 3))


res = {}
for spec in sys.argv[4:]:
    q = [int(t) for t in spec.split(',')]
    x, y, s = q[0], q[1], (q[2] if len(q) > 2 else 1520)
    v = m.crop(x, y, s, s)
    k = mt.rows(y, y + s, x, x + s)[..., None]
    A = lambda u, kk: m.display(m.place(u), placed=True) * kk
    C = lambda u, kk: sc.render(u, relief=False, style_on='oklab') * kk
    tiles, row = [], {}
    ks = box(k, f)
    for tag, fn in (('A', A), ('C', C)):
        dfull = rl.srgb_decode(np.clip(fn(v, k), 0, 1))
        D = rl.srgb_encode(box(dfull, f))
        Sx = fn(box(v, f).astype(np.float32), ks)
        for nm, im in ((tag + 'D', D), (tag + 'S', Sx)):
            yl = rl.luma(rl.srgb_decode(np.clip(im, 0, 1)))
            row[nm] = {'mean_luminance': float(yl.mean()), 'share_over_0.8': float((yl > 0.8).mean()), 'p99.9': float(np.percentile(yl, 99.9)),
                       'p99': float(np.percentile(yl, 99))}
            tiles.append(im.astype(np.float32))
    out = rl.SHARED / ('%s-resize-order-f%d-x%d-y%d-s%d-AD-AS-CD-CS.png' % (name, f, x, y, s))
    rl.strip(out, tiles)
    res[spec] = row
    print(spec, 'factor', f)
    for nm, r in row.items():
        print('   %s mean %.4f  p99 %.3f  p99.9 %.3f  share over 0.8: %.4f' % (nm, r['mean_luminance'], r['p99'], r['p99.9'], r['share_over_0.8']))
p = pathlib.Path(__file__).resolve().parent / 'results' / ('resize-order-%s-f%d.json' % (name, f))
p.write_text(json.dumps(res, indent=1))
