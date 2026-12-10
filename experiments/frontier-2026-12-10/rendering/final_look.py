"""The recommended rendering as whole pictures (box-6 reductions, scene-linear first):
  P  Body placement (a gain; black point 0), log shoulder on luminance (knee 0.5, brightest sample on 1), OKLab finish
  E  P with a local Laplacian step (sigma 1 stop, beta 0.6) before the finish, subject-normalised
  python final_look.py <name> <scene pickle> [target]
"""
import pickle, sys
import numpy as np
import rl, tone, matte, pipe, llf

name, scp = sys.argv[1], sys.argv[2]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
target = float(sys.argv[3]) if len(sys.argv) > 3 else S['target']
# black point 0 on the subject (no pedestal: veil.md 1.2-1.7); Body gain from the subject's own median
ys = []
for y0 in range(0, m.H, 512):
    kk = mt.rows(y0, min(m.H, y0 + 512))[::3, ::3]
    ys.append(rl.luma(np.asarray(m.px[y0:y0 + 512:3, ::3], np.float32))[kk > 0.5])
gain = target / float(np.median(np.concatenate(ys)))
small = np.load(rl.SCRATCH / ('%s-small6.npy' % name))
f = 6
mm = np.zeros(small.shape[:2], np.float32)
for y0 in range(0, small.shape[0] * f, f * 64):
    r = mt.rows(y0, min(small.shape[0] * f, y0 + f * 64), 0, small.shape[1] * f)
    hh = r.shape[0] // f
    mm[y0 // f:y0 // f + hh] = r[:hh * f].reshape(hh, f, small.shape[1], f).mean((1, 3))
pb = small * np.float32(gain)
top = S['top'] * gain
P = pipe.finish_ok(pb, 0.5, top, m.contrast, limit=m.limit()) * mm[..., None]
tag = '%s-t%.2f' % (name, target)
rl.png(rl.SHARED / (tag + '-P-proposed-overview-box6.png'), P)
piv = float(np.log2(target))
l = tone.logl(pb)
beta, sig = 0.6, 1.0
o = llf.llf(l, sigma=sig, alpha=1.0, beta=beta, step=0.5, pivot=piv, mask=(mm > 0.5))
pe = pb * np.exp2(o - l)[..., None].astype(np.float32)
top_e = 2.0 ** (piv + sig + beta * max(np.log2(top) - piv - sig, 0))
E = pipe.finish_ok(pe, 0.5, top_e, m.contrast, limit=m.limit()) * mm[..., None]
rl.png(rl.SHARED / (tag + '-E-laplacian-overview-box6.png'), E)
print('wrote', tag)
