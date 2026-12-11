"""Criterion 0b of fold.md F2 on a dense stack: sub-stacks at four times the step, offset by 1 to 3 dense planes.

    python -I zerob.py <out.json> <b3 top> <A0 masters 4:0,4:1,4:2,4:3> <arm masters 4:0,...,4:3> [--tiles N]

Each master is the engine's fold of one sub-stack (STREHL_FRAME_PARITY=4:R, restoration off): independent noise
and independent weights at the shipping step, with a focus offset of d dense planes between two sub-stacks
(d = 1, 2, 3; pairs (0,1), (1,2), (2,3) / (0,2), (1,3) / (0,3)). Green; tiles and unit as halves.py (384 px
crops, central 256 px, Hann, contrast units of A0's tile mean, 0.02 cy/px rings, axes left out); tiles ranked
by A0's B3 cross signal of the pair (0,2), none reaching 0.9 of the masters' maximum, above the 60th
percentile of tile means.

Per offset and band: noise at matched transfer of the arm against A0 (as halves.py), and the part of the two
estimators' difference that is not noise, per ring 1 - X(arm_A, A0_B)^2 / (X(A0_A, A0_B) X(arm_A, arm_B)) with
X the real cross spectrum summed over tiles (A = the lower sub-stack of the pair, B the higher), weighted to a
band by the arm's signal X(arm_A, arm_B). The fold.md requirement: in a band where the arm acts, that part
times the arm's signal power, charged in full to the arm, is smaller than the noise power the arm removes
(A0's noise less the arm's at matched transfer). Both are given in A0's noise units, with a linear
extrapolation to offset 0.

How it can be fooled: the focus offset itself makes two sub-stacks differ, alike for both arms, and its
share grows with d (the extrapolation); a repeatable error common to both arms cancels in the ratio.
"""
import json
import sys

import numpy as np
import tifffile

T, C = 256, 384
M = (C - T) // 2
EDGES = np.round(np.arange(0.02, 0.5001, 0.02), 4)
NR = len(EDGES) - 1
RING_F = 0.5 * (EDGES[:-1] + EDGES[1:])
args = sys.argv[1:]
ntiles = 48
if '--tiles' in args:
    i = args.index('--tiles')
    ntiles = int(args[i + 1])
    del args[i:i + 2]
out_path, b3top = args[0], float(args[1])
A0p, ARp = args[2].split(','), args[3].split(',')
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, b3top))
BOR = np.array([next((b for b, (lo, hi) in enumerate(BANDS) if lo <= f < hi), -1) for f in RING_F])
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / T) | (np.abs(fx) < 1.5 / T)
prof = np.digitize(fr, EDGES) - 1
prof[(fr < EDGES[0]) | (fr >= EDGES[-1]) | axis] = -1
HANN = np.outer(np.hanning(T), np.hanning(T))
WE = float((HANN ** 2).sum())
LBL = prof.ravel()
OK = LBL >= 0


def green(path):
    a = tifffile.imread(path)
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4):
        a = np.moveaxis(a, 0, -1)
    return np.ascontiguousarray(a[..., 1]).astype(np.float32)


def rings(v):
    return np.bincount(LBL[OK], v.ravel()[OK], minlength=NR)[:NR]


def spec(img, level):
    a = img[M:M + T, M:M + T].astype(np.float64)
    return np.fft.fft2((a - a.mean()) * HANN) / (level * np.sqrt(WE) * T)


# tiles from A0's pair (0, 2)
E, O = green(A0p[0]), green(A0p[2])
H, W = E.shape
mean = 0.5 * (E + O)
top = float(max(E.max(), O.max()))
info = []
for y in range(C, H - 2 * C, C):
    for x in range(C, W - 2 * C, C):
        e, o = E[y:y + C, x:x + C], O[y:y + C, x:x + C]
        info.append(dict(y=y, x=x, level=float(mean[y + M:y + M + T, x + M:x + M + T].mean()),
                         peak=float(max(e.max(), o.max()))))
lv60 = float(np.percentile([t['level'] for t in info], 60))
cand = [t for t in info if t['level'] > lv60 and t['peak'] < 0.9 * top and t['level'] > 0]
for t in cand:
    y, x = t['y'], t['x']
    c = rings((spec(E[y:y + C, x:x + C], t['level']) * np.conj(spec(O[y:y + C, x:x + C], t['level']))).real)
    t['b3'] = float(c[BOR == 2].sum())
cand.sort(key=lambda t: -t['b3'])
tiles = cand[:ntiles]
del E, O, mean

# per-tile spectra of every master
S = {}
for name, paths in (('A0', A0p), ('arm', ARp)):
    for r, p in enumerate(paths):
        g = green(p)
        S[(name, r)] = [spec(g[t['y']:t['y'] + C, t['x']:t['x'] + C], t['level']) for t in tiles]
        del g


def X(a, b):
    return sum(rings((fa * np.conj(fb)).real) for fa, fb in zip(S[a], S[b]))


def A(a):
    return sum(rings(np.abs(f) ** 2) for f in S[a])


res = {'tiles': len(tiles), 'b3_top': b3top, 'tile_origins': [(t['y'], t['x']) for t in tiles], 'offsets': {}}
for d in (1, 2, 3):
    rows = []
    for r in range(4 - d):
        a, b = r, r + d
        s0, sa = X(('A0', a), ('A0', b)), X(('arm', a), ('arm', b))
        n0 = 0.5 * (A(('A0', a)) + A(('A0', b))) - s0
        na = 0.5 * (A(('arm', a)) + A(('arm', b))) - sa
        xm = X(('arm', a), ('A0', b))
        rows.append((s0, sa, n0, na, xm))
    s0, sa, n0, na, xm = (sum(r[i] for r in rows) for i in range(5))
    out = {}
    for bnd in range(3):
        sel = (BOR == bnd) & (s0 > 0) & (sa > 0)
        nmt = float((na[sel] * s0[sel] / sa[sel]).sum() / n0[sel].sum())
        notnoise = 1.0 - xm[sel] ** 2 / (s0[sel] * sa[sel])
        # in A0 noise units: the repeatable difference power (arm's signal times the not-noise part, scaled to
        # A0's transfer) against the noise the arm removes at matched transfer
        diff_power = float((notnoise * sa[sel] * s0[sel] / sa[sel]).sum() / n0[sel].sum())
        out['B%d' % (bnd + 1)] = {'noise_at_matched_transfer': nmt, 'noise_removed': 1.0 - nmt,
                                  'not_noise_part': diff_power,
                                  'signal_rel': float(sa[sel].sum() / s0[sel].sum())}
    res['offsets'][d] = out
for bnd in ('B1', 'B2', 'B3'):
    ds = np.array([1.0, 2.0, 3.0])
    for key in ('noise_at_matched_transfer', 'not_noise_part'):
        ys = np.array([res['offsets'][d][bnd][key] for d in (1, 2, 3)])
        c = np.polyfit(ds, ys, 1)
        res.setdefault('extrapolated', {}).setdefault(bnd, {})[key] = float(np.polyval(c, 0.0))
json.dump(res, open(out_path, 'w'), indent=1)
print('%d tiles; B3 0.30-%.2f' % (len(tiles), b3top))
print('| offset (dense planes) | noise at matched transfer B1 / B2 / B3 | not-noise difference (A0 noise units) | signal B1 / B2 / B3 |')
print('| --- | --- | --- | --- |')
for d in (1, 2, 3):
    o = res['offsets'][d]
    f = lambda k: ' / '.join('%.3f' % o['B%d' % b][k] for b in (1, 2, 3))
    print('| %d | %s | %s | %s |' % (d, f('noise_at_matched_transfer'), f('not_noise_part'), f('signal_rel')))
e = res['extrapolated']
print('| 0 (extrapolated) | %s | %s | |' % (' / '.join('%.3f' % e['B%d' % b]['noise_at_matched_transfer'] for b in (1, 2, 3)),
                                          ' / '.join('%.3f' % e['B%d' % b]['not_noise_part'] for b in (1, 2, 3))))
