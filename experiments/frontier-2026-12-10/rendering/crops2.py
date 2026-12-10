"""Native crops of chosen variants from a saved scene.  python crops2.py <name> <scene pkl> <variants e.g. ABC> x,y[,s] ..."""
import sys, pickle
import numpy as np
import rl, tone, matte, pipe

name, scp, which = sys.argv[1], sys.argv[2], sys.argv[3]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
sc = pipe.Scene.__new__(pipe.Scene)
sc.m, sc.mt, sc.ped, sc.sy, sc.gain, sc.median, sc.top_master, sc.target, sc.lat, sc.shrink_k = m, mt, S['ped'], S['sy'], S['gain'], S['median'], S['top'], S['target'], S['lat'], 3.0
prod_gain = sc.target / (sc.median / (m.white - m.black))
for spec in sys.argv[4:]:
    q = [int(t) for t in spec.split(',')]
    x, y, s = q[0], q[1], (q[2] if len(q) > 2 else 380)
    v = m.crop(x, y, s, s)
    k = mt.rows(y, y + s, x, x + s)[..., None]
    p = m.place(v)
    V = {'A': lambda: m.display(p, placed=True) * k,
         'B': lambda: m.display(p * np.float32(prod_gain), placed=True) * k,
         'C': lambda: sc.render(v, x, y, 1, relief=False) * k,
         'M': lambda: sc.render(v, x, y, 1, relief=False, white_mix=0.0) * k,      # shoulder on the largest channel (colour kept)
         'H': lambda: sc.render(v, x, y, 1, relief=False, white_mix=0.5) * k,
         'K': lambda: sc.render(v, x, y, 1, relief=False, knee=0.8) * k,
         'S': lambda: sc.render(v, x, y, 1, relief=False, style_on='channel') * k,
         'R': lambda: sc.render(v, x, y, 1, relief=False, style_on='ratio') * k,
         'O': lambda: sc.render(v, x, y, 1, relief=False, style_on='oklab') * k}
    out = rl.SHARED / ('%s-t%.2f-x%d-y%d-s%d-%s.png' % (name, sc.target, x, y, s, which))
    rl.strip(out, [V[c]() for c in which])
    print(out)
