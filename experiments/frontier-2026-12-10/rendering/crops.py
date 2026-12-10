"""Native crops, one display transform per strip: default | exposure only | global gamma | relief.

  python crops.py <name> <lattice pickle> x,y[,size] [x,y ...]
"""
import sys
import pickle
import numpy as np
import rl, tone, matte

name, latp = sys.argv[1], sys.argv[2]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
lat = pickle.load(open(latp, 'rb'))
for spec in sys.argv[3:]:
    v = [int(t) for t in spec.split(',')]
    x, y, s = v[0], v[1], (v[2] if len(v) > 2 else 380)
    p = m.place(m.crop(x, y, s, s))
    k = mt.rows(y, y + s, x, x + s)[..., None]
    tiles = [m.display(p, placed=True) * k,
             m.display(tone.gain_only(p, lat['pivot_in'], lat['pivot_out']), placed=True) * k,
             m.display(tone.global_curve(p, lat['pivot_in'], lat['pivot_out'], lat['c']), placed=True) * k,
             m.display(tone.apply(lat, p, x, y), placed=True) * k]
    out = rl.SHARED / ('%s-x%d-y%d-s%d-default-exposure-gamma-relief.png' % (name, x, y, s))
    rl.strip(out, tiles)
    print(out)
