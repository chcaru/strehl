"""A plane's four shots gathered onto the picture's grid, per colour (camera colours over the pin, no white balance): Gaussian of
sigma 0.45 photosite over the same-colour samples of all four shots. Positions of the shots from the stack's own report."""
import json
import numpy as np
from rawcut import to_sensor, N
D = np.load('C:/strehl-scratch/impl/qf-glintsquares/flakes/raws.npz')
P = D['planes']; W = D['placements']
G = {g['frame']: g for g in json.load(open('C:/strehl-scratch/impl/qf-javanicafinish/runs/p1/result.four-shot-groups.json'))['groups']}
_c = {}
def get(k):
    if k not in _c: _c[k] = D[k]
    return _c[k]
def pos(plane):
    return [(0., 0.)] + [tuple(m['position']) for m in G[plane]['members']]
def gather(n, tier, plane, x0, y0, w, h, sign=1, only=None, s=.45):
    i = list(P).index(plane); q = get(f'{n}-{tier}')[i].astype(float); cx, cy = get(n + '-corner')[i]
    xx, yy = np.meshgrid(np.arange(x0, x0 + w), np.arange(y0, y0 + h))
    a, b = to_sensor(xx, yy, W[i]); a = a - cx; b = b - cy
    num = np.zeros((h, w, 3)); den = np.zeros((h, w, 3)); top = np.zeros((h, w))
    for m, (px, py) in enumerate(pos(plane)):
        if only is not None and m not in only: continue
        u = a + sign * px; v = b + sign * py; ui = np.rint(u).astype(int); vi = np.rint(v).astype(int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                X = np.clip(ui + dx, 0, N - 1); Y = np.clip(vi + dy, 0, N - 1); c = (X % 2) + (Y % 2)
                k = np.exp(-((X - u) ** 2 + (Y - v) ** 2) / (2 * s * s)); val = q[m, Y, X]
                top = np.maximum(top, val)
                for z in range(3):
                    num[..., z] += k * val * (c == z); den[..., z] += k * (c == z)
    return num / np.maximum(den, 1e-9) / 15872, top / 15872
if __name__ == '__main__':
    for pl in (72, 76, 78):
        for s in (1, -1):
            A = gather('flakes', 'base', pl, 3230, 5020, 110, 150, s, (0,))[0]; B = gather('flakes', 'base', pl, 3230, 5020, 110, 150, s, (2,))[0]
            print(pl, s, 'green mismatch member 1 and 3', np.abs(A[..., 1] - B[..., 1]).mean())
