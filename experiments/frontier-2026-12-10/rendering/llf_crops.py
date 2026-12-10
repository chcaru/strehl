"""Native crops: the proposed global chain (P) beside the same with a local Laplacian step (E; sigma 1 stop,
beta as given), both with the OKLab finish. The Laplacian runs on a 1024 px window around the crop.
  python llf_crops.py <name> <scene pickle> <beta> x,y[,s] ...
"""
import pickle, sys
import numpy as np
import rl, tone, matte, pipe, llf

name, scp, beta = sys.argv[1], sys.argv[2], float(sys.argv[3])
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
gain, top, piv, sig = S['gain'], S['top'] * S['gain'], float(np.log2(S['target'])), 1.0
top_e = 2.0 ** (piv + sig + beta * max(np.log2(top) - piv - sig, 0))
for spec in sys.argv[4:]:
    q = [int(t) for t in spec.split(',')]
    x, y, s = q[0], q[1], (q[2] if len(q) > 2 else 380)
    T = 1024
    x0, y0 = max(0, min(m.W - T, x + s // 2 - T // 2)), max(0, min(m.H - T, y + s // 2 - T // 2))
    v = m.crop(x0, y0, T, T)
    k = mt.rows(y0, y0 + T, x0, x0 + T)
    pb = pipe.deveil(v, S['ped'], S['sy']) * np.float32(gain)
    l = tone.logl(pb)
    o = llf.llf(l, sigma=sig, alpha=1.0, beta=beta, step=0.5, pivot=piv, mask=(k > 0.5))
    pe = pb * np.exp2(o - l)[..., None].astype(np.float32)
    sl = (slice(y - y0, y - y0 + s), slice(x - x0, x - x0 + s))
    P = pipe.finish_ok(pb[sl], 0.5, top, m.contrast) * k[sl][..., None]
    E = pipe.finish_ok(pe[sl], 0.5, top_e, m.contrast) * k[sl][..., None]
    A = m.display(m.place(v[sl]), placed=True) * k[sl][..., None]
    out = rl.SHARED / ('%s-x%d-y%d-s%d-A-P-E%.1f.png' % (name, x, y, s, beta))
    rl.strip(out, [A, P, E])
    print(out)
