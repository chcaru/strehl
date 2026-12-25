"""The glint layer over pictures with made hairs: the lane's planted windows, the layer made from the planted planes by my layer.py. python plantlayer.py eighteen|nine|cross <name>=<upright file> ... -> out/<set>-<name>-{lowpass4,layer4,layer8}.npy"""
import sys, pathlib, numpy as np, layer, bench; from orient import SITES; from plant import planted
S = sys.argv[1]; w = planted(S)
class W2: Window = staticmethod(lambda *a: type('x', (), dict(wide=w))())
layer.bench = W2; layer.make(S)
for a in sys.argv[2:]:
    n, f = a.split('='); v = np.rot90(np.load(f), -1); x = np.stack([v[dy::2, dx::2, c] for dx, dy, c in SITES])
    for r, R in (('lowpass', 4), ('layer', 4), ('layer', 8)): p, m = layer.apply(S, x, f'{n} {r} {R}', ring=r, R=R); np.save(f'../out/{S}-{n}-{r}{R}.npy', np.rot90(p))
