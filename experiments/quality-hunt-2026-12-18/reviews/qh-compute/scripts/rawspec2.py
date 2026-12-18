"""Review of qh-compute, band end: two controls for rawspec.py's single-RAW green reading.

    python -I rawspec2.py <crops.npz> <out.json> [tile px]

Clipping (the failure input found first): a glint pinned at the RAW ceiling has harmonics past any optical
cutoff, the same in every RAW, so it reads as signal. Every tile with a sample at or over 15 000 DN in any
RAW of the run is dropped before anything is read (the first run of rawspec.py kept them; superseded).

1. Fixed pattern (the failure input for a same-pixel pair): pixel-tied structure (PRNU, column or row
   patterns) is coherent between two RAWs read at the same sensor position and sits on the axes. Estimate
   it directly: for each member position, the mean of its RAWs over groups 1-8 and over groups 9-16 (sensor
   coordinates, no alignment, exposure matched), their zero-lag cross-spectrum on the axes. The scene in each
   mean is smeared by the drift within the half run (about 1.5 to 2 px), so above 0.40 cycles/px it is mostly
   pixel-tied pattern. Compared with the scene signal S per RAW from rawspec.py's pairs.
2. Pairs with different sensor positions (member 1 of group g against member 2, 3 or 4 of group g + 8):
   the pixel-tied pattern is then not coherent at the scene's lag; their S/N on the axes must match the
   same-member pairs' if the reading is the scene's.
"""
import json
import sys

import numpy as np

d = np.load(sys.argv[1])
outp = sys.argv[2]
crops = d['crops'].astype(np.float32) - float(np.mean(d['black']))
pat, desc = d['pat'], str(d['desc'])
nf, S0, _ = crops.shape
G = 4
ng = nf // G
gmask = np.zeros((S0, S0), bool)
for yy in (0, 1):
    for xx in (0, 1):
        if desc[pat[yy, xx]] == 'G':
            gmask[yy::2, xx::2] = True
T = int(sys.argv[3]) if len(sys.argv) > 3 else 256
prev = json.load(open(outp.replace('rawspec2', 'rawspec'))) if False else None
tiles = [(y, x) for y in range(0, S0 - T + 1, T) for x in range(0, S0 - T + 1, T)]
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
f = np.hypot(fx, fy)
rep = np.min([np.hypot(fx - a, fy - b) for a in (-0.5, 0.5) for b in (-0.5, 0.5)], axis=0)
axial = ((np.abs(fy) <= 1.0 / T) | (np.abs(fx) <= 1.0 / T)) & (rep >= 0.499)
win = np.outer(np.hanning(T), np.hanning(T))
rings = np.arange(0.0, 0.51, 0.01)
ridx = np.digitize(f, rings) - 1
cent = 0.5 * (rings[1:] + rings[:-1])
low = (f > 0) & (f < 0.06)


def mf(img, k):
    y, x = k
    t = img[y:y + T, x:x + T].copy()
    m = gmask[y:y + T, x:x + T]
    t[m] -= t[m].mean()
    t[~m] = 0
    return np.fft.fft2(t * win)


def fit_shift(c):
    lp = np.where(f < 0.2, c, 0)
    cc = np.real(np.fft.ifft2(lp))
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    dy = float(iy if iy <= T // 2 else iy - T)
    dx = float(ix if ix <= T // 2 else ix - T)
    cands = [(np.real((c[low] * np.exp(2j * np.pi * (fy * sy + fx * sx)[low])).sum()), sy, sx)
             for sy, sx in ((dy, dx), (-dy, -dx))]
    _, dy, dx = max(cands)
    for step in (0.5, 0.25, 0.1, 0.03, 0.01):
        for _ in range(3):
            cand = [(np.real((c[low] * np.exp(2j * np.pi * (fy * (dy + a) + fx * (dx + b))[low])).sum()), dy + a, dx + b)
                    for a in (-step, 0, step) for b in (-step, 0, step)]
            _, dy, dx = max(cand)
    return dy, dx


def rb(v, m=axial):
    return np.bincount(ridx[m], v[m], len(rings))[:len(cent)]


# clipped tiles out (any RAW of the run), then detail tiles: green power 0.15-0.30 in the first RAW, top half
hot = crops.max(0) >= 15000 - float(np.mean(d['black']))
tiles = [k for k in tiles if not hot[k[0]:k[0] + T, k[1]:k[1] + T].any()]
print('unclipped tiles', len(tiles))
det = [np.abs(mf(crops[0], k)) ** 2 for k in tiles]
score = [p[(f >= 0.15) & (f < 0.30)].mean() for p in det]
sel = [tiles[i] for i in np.argsort(score)[::-1][:len(tiles) // 2]]
res = {'tile': T, 'unclipped_tiles': len(tiles), 'detail_tiles_used': len(sel)}
# 1. the pixel-tied pattern
Pf = np.zeros(len(cent)); Nf = np.zeros(len(cent))
for m in range(G):
    ia = [g * G + m for g in range(ng // 2)]
    ib = [g * G + m for g in range(ng // 2, ng)]
    ref = crops[ia[0]][gmask].mean()
    Ma = np.mean([crops[i] * (ref / crops[i][gmask].mean()) for i in ia], 0)
    Mb = np.mean([crops[i] * (ref / crops[i][gmask].mean()) for i in ib], 0)
    for k in sel:
        A, B = mf(Ma, k), mf(Mb, k)
        Pf += rb(np.real(A * np.conj(B)))
# 2. scene pairs: same member (sensor position equal) and different members (sensor positions differ)
out = {}
for name, prs in (('same member, groups g and g+8', [(g * G + m, (g + ng // 2) * G + m) for g in range(ng // 2) for m in range(G)]),
                  ('member 1 of g against members 2-4 of g+8', [(g * G, (g + ng // 2) * G + m) for g in range(ng // 2) for m in (1, 2, 3)])):
    S = np.zeros(len(cent)); N = np.zeros(len(cent))
    for i, j in prs:
        for k in sel:
            A, B = mf(crops[i], k), mf(crops[j], k)
            c = A * np.conj(B)
            dy, dx = fit_shift(c)
            s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
            S += rb(s)
            N += rb(0.5 * (np.abs(A) ** 2 + np.abs(B) ** 2) - s)
    S /= len(prs); N /= len(prs)
    out[name] = {'pairs': len(prs), 'snr_by_ring': {('%.3f' % c): round(float(v), 4) for c, v in zip(cent, S / N)},
                 'S': S.tolist(), 'N': N.tolist()}
    print(name, 'S/N 0.30-0.50:', ' '.join('%.2f:%.3f' % (c, v) for c, v in zip(cent, S / N) if c >= 0.30))
Pf /= G  # per member position, the pattern's power in a mean of 8 RAWs (pattern does not average down)
S_same = np.array(out['same member, groups g and g+8']['S'])
N_same = np.array(out['same member, groups g and g+8']['N'])
res['pattern_power_over_scene_S_by_ring'] = {('%.3f' % c): round(float(p / s), 4) if s > 0 else None
                                             for c, p, s in zip(cent, Pf, S_same)}
res['pattern_power_over_noise_by_ring'] = {('%.3f' % c): round(float(p / n), 4) for c, p, n in zip(cent, Pf, N_same)}
res['pairs'] = {k: {kk: vv for kk, vv in v.items() if kk in ('pairs', 'snr_by_ring')} for k, v in out.items()}
print('pixel-tied pattern power / scene S, 0.30-0.50:', ' '.join('%.2f:%.3f' % (c, p / s) for c, p, s in zip(cent, Pf, S_same) if c >= 0.30))
print('pixel-tied pattern power / noise N per RAW, 0.30-0.50:', ' '.join('%.2f:%.3f' % (c, p / n) for c, p, n in zip(cent, Pf, N_same) if c >= 0.30))
json.dump(res, open(outp, 'w'), indent=1)
