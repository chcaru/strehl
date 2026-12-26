"""Point D: every shot (plane) of a window through the same restoration and colour, without a layer; crops kept at the places.
planes.py scarab|dragonfly [FROM TO STEP]"""
import sys; from w import *
name = sys.argv[1]; P = {'scarab': [(3960,4561),(4137,4517),(3889,5698),(4143,4786),(4240,4515),(4266,4286),(4263,5029),(4100,4904),(4595,4212),(3835,5157)], 'dragonfly': [(1820,5552),(3155,4707)]}[name]
d = WIN[name]; h = head(d); X, Y = corner(d); ks = range(len(h['frames'])); ks = ks[slice(*map(int, sys.argv[2:5]))] if len(sys.argv) > 2 else ks
Q = 40; out = {f'{x}-{y}': [] for x, y in P}
for k in ks:
    a, _, _ = finish(d, f'plane-{name}', LAYEROFF, REC(name), light=plane(d, h, k)[:12]); a = up(a)
    for x, y in P: out[f'{x}-{y}'].append(a[y-Y-Q:y-Y+Q+1, x-X-Q:x-X+Q+1].copy())
    if k % 20 == 0: print(k, flush=True)
np.savez(G/'cols'/f'stackcrops-{name}.npz', ks=np.array(list(ks)), **{k: np.array(v) for k, v in out.items()})
