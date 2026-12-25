"""12 planes -> upright picture, with and without the glint layer. python up.py <window> <name>=<file of 12 planes> ... -> out/<window>-up-<name>.npy, -lay-<name>.npy (and the mask of the layer)"""
import sys, pathlib, numpy as np; from orient import upright; from layer import apply
W = sys.argv[1]; O = 'G:/strehl-work/qf-review-pitfit/out/' + W
for a in sys.argv[2:]:
    n, f = a.split('='); kw = {}
    if ':' in f[3:]: f, r, R = f.rsplit(':', 2); kw = dict(ring=r, R=int(R))
    x = np.load(f); np.save(f'{O}-up-{n}.npy', upright(0, x)); p, m = apply(W, x, n, **kw); np.save(f'{O}-lay-{n}.npy', np.rot90(p)); np.save(f'{O}-laymask-{n}.npy', np.rot90(m))
