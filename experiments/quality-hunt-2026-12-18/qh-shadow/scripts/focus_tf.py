"""Lane qh-shadow, tests 3 and 4: the through-focus curves of every colour lattice, from the RAWs.

    python focus_tf.py <capture run> <out.npz> [--every K]

Base member 1 of every plane (restored by the codec's own tool into scratch, read by a direct TIFF walk, deleted at
once). On each CFA lattice (R, G1, G2, B; 4752 x 3168, 2 sensor px pitch) two bands by differences of Gaussians:
B1 (sigma 1.4 and 2.8 lattice px, about 0.03-0.11 cycles per lattice px), B2 (sigma 0.7 and 1.4, about 0.06-0.22)
and B3 (sigma 0.45 and 0.8, about 0.12-0.35 cycles per lattice px, 0.06-0.17 per sensor px).
Band energy per 64 x 64 lattice tile, with the noise bias removed under the profile's model (g 0.404 DN/e-, read
noise 1.334 DN at ISO 100: qh-raw's constants) times the band kernel's sum of squared taps. Saves E[plane, lattice,
band, ty, tx] and each tile's mean level; the fits are in focus_fit.py. Nothing is written into the capture.
"""
import argparse
import os
import sys
import time

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio  # noqa: E402

G, RN = 0.4040, 1.334
T = 64
SIG = {'B1': (1.4, 2.8), 'B2': (0.7, 1.4), 'B3': (0.45, 0.8)}

ap = argparse.ArgumentParser()
ap.add_argument('run')
ap.add_argument('out')
ap.add_argument('--every', type=int, default=1)
ap.add_argument('--tier', default='base')
a = ap.parse_args()
fi = rawio.frame_index(a.run)
pick = {}
for n, d in fi.items():
    if d['tier'] == a.tier and d['member'] == 1:
        if d['plane'] not in pick or n > pick[d['plane']]:
            pick[d['plane']] = n
planes = sorted(pick)[::a.every]


def dog(x, s1, s2):
    return ndi.gaussian_filter(x, s1, mode='reflect') - ndi.gaussian_filter(x, s2, mode='reflect')


def taps2(s1, s2):
    z = np.zeros((41, 41))
    z[20, 20] = 1
    return float((dog(z, s1, s2) ** 2).sum())


T2 = {b: taps2(*s) for b, s in SIG.items()}
E = None
L = None
foci = []
t0 = time.time()
for i, p in enumerate(planes):
    name = pick[p]
    arw = rawio.restore(os.path.join(a.run, name + '.straw'))
    try:
        raw, info = rawio.read_tiff(arw)
    finally:
        os.remove(arw)
    act, (x0, y0) = rawio.active(raw, info)
    cfa = list(info['cfa'])
    black = float(np.mean(info['black'])) if info['black'] else 512.0
    lat = {}
    # CFA pattern [c00, c01, c10, c11] in the active area's parity (crop origin even: checked below)
    assert x0 % 2 == 0 and y0 % 2 == 0, (x0, y0)
    names = {0: 'R', 1: 'G', 2: 'B'}
    gcount = 0
    for k, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        c = names[cfa[k]]
        if c == 'G':
            gcount += 1
            c = 'G%d' % gcount
        lat[c] = act[dy::2, dx::2].astype(np.float32) - black
    order = ['R', 'G1', 'G2', 'B']
    h, w = lat['R'].shape
    th, tw = h // T, w // T
    if E is None:
        E = np.zeros((len(planes), 4, len(SIG), th, tw), np.float32)
        L = np.zeros((len(planes), 4, th, tw), np.float32)
    for ci, c in enumerate(order):
        x = lat[c][:th * T, :tw * T]
        lev = x.reshape(th, T, tw, T).mean(axis=(1, 3))
        L[i, ci] = lev
        var_noise = G * np.maximum(lev, 0) + RN * RN
        for bi, b in enumerate(SIG):
            y = dog(x, *SIG[b])
            e = (y * y).reshape(th, T, tw, T).mean(axis=(1, 3))
            E[i, ci, bi] = e - T2[b] * var_noise
    foci.append(fi[name]['focus'])
    print('plane %d (%s) focus %s %.0f s' % (p, name, fi[name]['focus'], time.time() - t0), flush=True)
np.savez_compressed(a.out, E=E, L=L, planes=np.array(planes), focus=np.array(foci, dtype=float),
                    order=np.array(['R', 'G1', 'G2', 'B']), bands=np.array(list(SIG)), tile=T, taps2=np.array(
                        [T2[b] for b in SIG]))
print('saved', a.out, E.shape)
