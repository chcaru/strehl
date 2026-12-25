"""Is the weave in the shots? weave.py's measure in 80 px round my glints and the thirteen's window: own sharp plane, today, round 4, form, both. A glint carries it: over 4 % of the light in 30 px or more, 2..16 px out of its own shape. WIN=<window> python weaveown.py"""
import os, numpy as np, weave as W; from judge import find; from scipy import ndimage as nd
w = os.environ['WIN']; P, own = find(w); O = f'../out/{w}-'; V = {n: np.load(O + f + '.npy', mmap_mode='r') for n, f in (('today', 'up-today'), ('round 4', 'up-r4'), ('form', 'up-form'), ('today + layer', 'lay-today'), ('round 4 + ring', 'lay-r4ring'), ('both + ring', 'lay-jointring'))}; R = {}
def one(c):                                                   # the signs of the pattern by the crop's own rows: its place in the picture does not matter, for the greatest modulus is taken
    import cv2; v = np.ascontiguousarray(c).astype('f4'); si = (-1.) ** np.arange(96)[:, None]; sj = (-1.) ** np.arange(96)[None]; G = lambda x: np.abs(cv2.GaussianBlur(x.astype('f4'), (0, 0), 2.5)); L = np.maximum(cv2.GaussianBlur(v, (0, 0), 2.5), 20); K, I = W.K, W.O
    return np.maximum.reduce([G(cv2.sepFilter2D(v, -1, I, K) * si), G(cv2.sepFilter2D(v, -1, K, I) * sj), 2 * G(cv2.sepFilter2D(v, -1, K, K) * si * sj)]) / L
D = []
for c in own[..., 1]: s = c[44:53, 44:53]; a, b = np.unravel_index(s.argmax(), s.shape); l, _ = nd.label(c > s.max() / 3); d = nd.distance_transform_edt(l != l[44 + a, 44 + b]); D.append((d >= 2) & (d <= 16))
f = lambda C: np.array([(one(c)[d] > .04).sum() for c, d in zip(C, D)]); s = f(own[..., 1]) >= 30; print(w, len(P), 'glints; the sharp plane itself carries it at', s.sum())
t = f([V['today'][i - 48:i + 48, j - 48:j + 48, 1] for i, j, _ in P]) >= 30
for n, v in V.items(): x = f([v[i - 48:i + 48, j - 48:j + 48, 1] for i, j, _ in P]) >= 30; print('  %-15s at %d; new against today %d, of these the sharp plane has it too %d' % (n, x.sum(), (x & ~t).sum(), (x & ~t & s).sum()))
