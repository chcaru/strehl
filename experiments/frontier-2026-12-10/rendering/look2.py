"""Second look: the proposed chain against the product's, whole picture (box-6) and native crops.

  python look2.py <name> <target> <c> [x,y[,s] ...]
Variants (strip order):
  A product default
  B product, exposure raised so the body sits on the target (what the exposure slider does today)
  C de-veiled, body on target, luminance log shoulder, path to white, contrast on luminance (global)
  D C with the relief lattice (glint-to-body gap and large-scale range above the body compressed by c)
"""
import sys
import pickle
import numpy as np
import rl, tone, matte, pipe

name, target, c = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
sc = pipe.Scene(m, mt, target=target)
sc.build_relief(c=c)
pickle.dump({'lat': sc.lat, 'ped': sc.ped, 'sy': sc.sy, 'gain': sc.gain, 'median': sc.median, 'top': sc.top_master, 'target': target},
            open(rl.SCRATCH / ('%s-scene-t%.2f.pkl' % (name, target)), 'wb'))
# gain the product's placement needs for the same body level
prod_gain = target / (sc.median / (m.white - m.black))
print('product exposure for the same body level: +%.2f stops' % np.log2(prod_gain))


def variants(v, x0, y0, scale, k):
    p = m.place(v)
    return [m.display(p, placed=True) * k,
            m.display(p * np.float32(prod_gain), placed=True) * k,
            sc.render(v, x0, y0, scale, relief=False) * k,
            sc.render(v, x0, y0, scale, relief=True) * k]


small = np.load(rl.SCRATCH / ('%s-small6.npy' % name))
f = 6
mm = np.zeros(small.shape[:2], np.float32)
for y0 in range(0, small.shape[0] * f, f * 64):
    r = mt.rows(y0, min(small.shape[0] * f, y0 + f * 64), 0, small.shape[1] * f)
    hh = r.shape[0] // f
    mm[y0 // f:y0 // f + hh] = r[:hh * f].reshape(hh, f, small.shape[1], f).mean((1, 3))
tag = '%s-t%.2f-c%.2f' % (name, target, c)
for nm, im in zip('ABCD', variants(small, 0, 0, f, mm[..., None])):
    rl.png(rl.SHARED / ('%s-%s-overview-box6.png' % (tag, nm)), im)
for spec in sys.argv[4:]:
    q = [int(t) for t in spec.split(',')]
    x, y, s = q[0], q[1], (q[2] if len(q) > 2 else 380)
    k = mt.rows(y, y + s, x, x + s)[..., None]
    out = rl.SHARED / ('%s-x%d-y%d-s%d-ABCD.png' % (tag, x, y, s))
    rl.strip(out, variants(m.crop(x, y, s, s), x, y, 1, k))
    print(out)
