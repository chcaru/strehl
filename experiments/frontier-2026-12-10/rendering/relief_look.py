"""First look: the relief operator on the whole picture (box-6 reductions), beside the default view.

  python relief_look.py <name> [c] [target]
"""
import sys
import pickle
import numpy as np
import rl, tone, matte

name = sys.argv[1]
c = float(sys.argv[2]) if len(sys.argv) > 2 else 0.55
target = float(sys.argv[3]) if len(sys.argv) > 3 else 0.10
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
lat = tone.build(m, mt.rows, c=c, target=target)
pickle.dump(lat, open(rl.SCRATCH / ('%s-lat-c%.2f-t%.2f.pkl' % (name, c, target)), 'wb'))
small = np.load(rl.SCRATCH / ('%s-small6.npy' % name))
p = m.place(small)
# matte at the reduced size
f = 6
mm = np.zeros(small.shape[:2], np.float32)
for y0 in range(0, small.shape[0] * f, f * 64):
    r = mt.rows(y0, min(small.shape[0] * f, y0 + f * 64), 0, small.shape[1] * f)
    hh = r.shape[0] // f
    mm[y0 // f:y0 // f + hh] = r[:hh * f].reshape(hh, f, small.shape[1], f).mean((1, 3))
out = tone.apply(lat, p, scale=f)
tag = '%s-relief-c%.2f-t%.2f' % (name, c, target)
rl.png(rl.SHARED / (tag + '-overview-box6.png'), m.display(out, placed=True) * mm[..., None])
g = tone.global_curve(p, lat['pivot_in'], lat['pivot_out'], c)
rl.png(rl.SHARED / ('%s-globalgamma-c%.2f-t%.2f-overview-box6.png' % (name, c, target)), m.display(g, placed=True) * mm[..., None])
e = tone.gain_only(p, lat['pivot_in'], lat['pivot_out'])
rl.png(rl.SHARED / ('%s-exposure-only-t%.2f-overview-box6.png' % (name, target)), m.display(e, placed=True) * mm[..., None])
print('wrote', tag)
