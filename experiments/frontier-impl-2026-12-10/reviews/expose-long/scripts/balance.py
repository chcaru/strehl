"""Review of lane expose-long: smear along one axis, arm by arm. On textured tiles, the capture-level transfer of X
against the 1 s pair (B5, B6), split by direction: g_y from frequencies with |fy| > |fx| (detail along y), g_x from
|fx| > |fy|, in B2 and B3; amplitude sqrt(g). One-axis smear inside a frame lowers g on that axis only, so the
balance g_y / g_x falls below 1 (the furnace's shaken beetle stacks kept 0.63 to 0.68 of a still stack's balance in
B2, frame-blur round 2). Control that must fail: B7-nr blurred along y by [1 2 1] reads a balance far under 1.
Null: the 1 s pair against itself, B6-nr's transfer against B5-nr alone, C(B5, B6) / O(B5) by direction (textured
tiles carry over 10 times their noise, so O(B5) stands for B5's signal)."""
import json
import sys

import numpy as np

sys.path.insert(0, '.')
import measure as M

sel = json.loads((M.TIL / 'select.json').read_text())['tiles']
idx = np.array([i for i, r in enumerate(sel) if r['textured']])
WY = (np.abs(M.FY) > np.abs(M.FX))
WX = (np.abs(M.FX) > np.abs(M.FY))
BAND = {k: M.MASK[k] for k in ('B2', 'B3')}


def cross_dir(a, b):
    out = {}
    for i in range(a.shape[0]):
        Fa, Fb = M.spec(np.asarray(a[i], np.float64)), M.spec(np.asarray(b[i], np.float64))
        s, _, _ = M.phase_cross_correlation(Fa[1], Fb[1], space='fourier', upsample_factor=20, normalization=None)
        if np.hypot(*s) <= 1:
            Fb = Fb * np.exp(-2j * np.pi * (M.FY * s[0] + M.FX * s[1]))[None]
        P = (Fa * np.conj(Fb)).real.sum(0)
        for k, m in BAND.items():
            out.setdefault(k, []).append([P[m & WY].sum(), P[m & WX].sum()])
    return {k: np.array(v) for k, v in out.items()}


A = np.asarray(M.tiles('B5-nr')[idx], np.float64)
B = np.asarray(M.tiles('B6-nr')[idx], np.float64)
C0 = cross_dir(A, B)
H = (0.5 + 0.5 * np.cos(2 * np.pi * np.fft.fftfreq(M.T)))[:, None]
res = {}
for name in ('B7-nr', 'B7-nr blurred along y (must fail)', 'B6-nr against B5-nr alone'):
    if name.startswith('B6'):
        Ca = cross_dir(A, B)
        g = {k: Ca[k] / cross_dir(A, A)[k] for k in BAND}
    else:
        X = np.asarray(M.tiles('B7-nr')[idx], np.float64)
        if 'blurred' in name:
            X = np.stack([np.stack([np.fft.ifft2(np.fft.fft2(X[i][..., c]) * H).real for c in range(3)], -1)
                          for i in range(len(X))])
        Ca, Cb = cross_dir(A, X), cross_dir(B, X)
        g = {k: 0.5 * (Ca[k] + Cb[k]) / C0[k] for k in BAND}
    res[name] = {}
    for k in BAND:
        gy, gx = np.sqrt(np.clip(g[k][:, 0], 0, None)), np.sqrt(np.clip(g[k][:, 1], 0, None))
        res[name][k] = dict(y=M.stat(gy), x=M.stat(gx), balance=M.stat(gy / gx))
        print('%-36s %s  y %.3f  x %.3f  balance y/x %s' % (name, k, res[name][k]['y'][0], res[name][k]['x'][0],
                                                          M.fmt(res[name][k]['balance'])))
(M.RES / 'balance.json').write_text(json.dumps(res, indent=1) + '\n')
