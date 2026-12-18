"""Review of qh-compute (band end, and a computation the lane did not test): what the engine's unrestored
master keeps of the fine band that single RAWs of the same scene hold.

    python -I engine_transfer.py <crops.npz> <master.tiff> <out.json> [tile]

The repeat set (one focus position, 60 680) and the close-up product stack (60 000 to 61 071) show the same
subject; the master is the product stack rendered with the restoration off (cu-off). Per tile of the RAW crop
(green as a zero-filled mosaic, as rawspec.py; master green as is, Hann window):
- S_RR(f): the RAWs' own signal, from pairs of different member positions half a run apart (rawspec2.py);
- X(f) = Re(M conj(R)) with the pair translation fitted and removed: the signal the master shares with a RAW;
- the master's own power P_M(f) and its noise past 0.55 cycles/px (any direction, where no optics pass);
- T(f) = X / S_RR, normalised to 1 at 0.05-0.10 cycles/px: the master's amplitude transfer relative to a
  single in-focus RAW of the same place (1 = keeps what one RAW holds; < 1 = the engine's assembly, gather
  and fusion lose it, or the master is less in focus there; > 1 = the master is sharper).
- the master's S/N per ring: X^2 / S_RR over (P_M - X^2 / S_RR), i.e. its signal power over its noise power.
Independence: RAWs that went into the master are not used against it (G0, the first group read, default 3,
for a master made of groups 1-2). Clipping: tiles with any RAW sample at or over 15 000 DN in the run are
dropped first (pinned glints read as signal past any cutoff; found on the RAWs).
Placement: each tile's master position is found by phase correlation of a 512 px search window about the
crop's own active-area coordinates (the master's frame), then the translation fit. The spread of fitted
translations across tiles is reported (a scale difference between the frames shows as a gradient).
"""
import json
import sys

import numpy as np
import tifffile

d = np.load(sys.argv[1])
M = tifffile.memmap(sys.argv[2])
outp = sys.argv[3]
T = int(sys.argv[4]) if len(sys.argv) > 4 else 128
crops = d['crops'].astype(np.float32) - float(np.mean(d['black']))
pat, desc = d['pat'], str(d['desc'])
oy, ox = (int(v) for v in d['origin'])
nf, S0, _ = crops.shape
G = 4
ng = nf // G
gmask = np.zeros((S0, S0), bool)
for yy in (0, 1):
    for xx in (0, 1):
        if desc[pat[yy, xx]] == 'G':
            gmask[yy::2, xx::2] = True
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
f = np.hypot(fx, fy)
rep = np.min([np.hypot(fx - a, fy - b) for a in (-0.5, 0.5) for b in (-0.5, 0.5)], axis=0)
axial = ((np.abs(fy) <= 1.0 / T) | (np.abs(fx) <= 1.0 / T)) & (rep >= 0.499)
win = np.outer(np.hanning(T), np.hanning(T))
rings = np.arange(0.0, 0.51, 0.02)
ridx = np.digitize(f, rings) - 1
cent = 0.5 * (rings[1:] + rings[:-1])
low = (f > 0) & (f < 0.08)


def rb(v, m=axial):
    return np.bincount(ridx[m], v[m], len(rings))[:len(cent)]


def mos(img, y, x):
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


# global placement: half-res green of RAW 1 against the master's green about the same coordinates
P = 256
g0 = crops[G0 * G] if False else crops[2 * 4]
gh = 0.5 * (g0[0::2, 1::2] + g0[1::2, 0::2])  # half-res green (pattern RGGB-like; both greens)
Mg = np.asarray(M[oy - P:oy + S0 + P, ox - P:ox + S0 + P, 1], np.float64)
Mh = Mg.reshape(Mg.shape[0] // 2, 2, Mg.shape[1] // 2, 2).mean((1, 3))
a = gh - gh.mean()
b = Mh[P // 2:P // 2 + a.shape[0], P // 2:P // 2 + a.shape[1]]
best = None
for sy in range(-P // 2 + 8, P // 2 - 8, 2):
    pass
# phase correlation over the padded master window
A = np.zeros_like(Mh)
A[:a.shape[0], :a.shape[1]] = a
Fa = np.fft.fft2(A)
Fb = np.fft.fft2(Mh - Mh.mean())
r = Fb * np.conj(Fa)
cc = np.real(np.fft.ifft2(r / (np.abs(r) + 1e-9)))
iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
GY, GX = 2 * iy - P, 2 * ix - P  # master row = raw row + GY (full res, even)
print('global placement: master = raw + (%d, %d) px' % (GY, GX), 'peak', float(cc.max()))
G0 = int(__import__('os').environ.get('G0', '3')) - 1
hot = crops.max(0) >= 15000 - float(np.mean(d['black']))
tiles = [(y, x) for y in range(16, S0 - T - 16, T) for x in range(16, S0 - T - 16, T)
         if not hot[y:y + T, x:x + T].any()]
print('unclipped tiles', len(tiles))
# detail tiles: top half by green power 0.15-0.30 in RAW 1
score = [np.abs(mos(crops[G0 * G], y, x))[(f >= 0.15) & (f < 0.30)].mean() for y, x in tiles]
sel = [tiles[i] for i in np.argsort(score)[::-1][:len(tiles) // 2]]
Srr = np.zeros(len(cent)); Nrr = np.zeros(len(cent)); X = np.zeros(len(cent)); Pm = np.zeros(len(cent))
Pm_null = 0.0
shifts = []
mwin = (win ** 2).sum()
for (y, x) in sel:
    my, mx = oy + y + GY, ox + x + GX
    mt = np.asarray(M[my:my + T, mx:mx + T, 1], np.float64)
    FM = np.fft.fft2((mt - mt.mean()) * win)
    xs = np.zeros(len(cent))
    for g in range(G0, ng):
        Fr = mos(crops[g * G], y, x)
        c = FM * np.conj(Fr)
        dy, dx = fit_shift(c)
        if g == G0:
            shifts.append((y, x, dy, dx))
        xs += rb(np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx))))
    X += xs / (ng - G0)
    Pm += rb(np.abs(FM) ** 2)
    half = (ng - G0) // 2
    for g in range(G0, G0 + half):
        for m in (1, 2, 3):
            A_, B_ = mos(crops[g * G], y, x), mos(crops[(g + half) * G + m], y, x)
            c = A_ * np.conj(B_)
            dy, dx = fit_shift(c)
            s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
            Srr += rb(s) / (3 * half)
            Nrr += rb(0.5 * (np.abs(A_) ** 2 + np.abs(B_) ** 2) - s) / (3 * half)
nb = (cent >= 0.05) & (cent < 0.10)
# amplitude transfer: X = H_M |R|^2-like; S_RR = |R|^2-like -> X / S_RR = H_M (master per RAW scale)
Tf = (X / Srr) / np.mean((X / Srr)[nb])
sigM = X ** 2 / Srr                       # the master's signal power on the same scale as Pm
snrM = sigM / np.maximum(Pm - sigM, 1e-30)
res = {'tile': T, 'tiles': len(sel), 'global_master_minus_raw_px': [int(GY), int(GX)],
       'tile_shift_spread_px': {'dy_p5_p95': np.percentile([s[2] for s in shifts], [5, 95]).tolist(),
                                'dx_p5_p95': np.percentile([s[3] for s in shifts], [5, 95]).tolist()},
       'transfer_master_over_raw_by_ring': {('%.2f' % c): round(float(v), 4) for c, v in zip(cent, Tf)},
       'raw_snr_by_ring': {('%.2f' % c): round(float(v), 4) for c, v in zip(cent, Srr / Nrr)},
       'master_snr_by_ring': {('%.2f' % c): round(float(v), 4) for c, v in zip(cent, snrM)},
       'shifts': [list(map(float, s)) for s in shifts]}
print('tile translation spread dy p5-p95', res['tile_shift_spread_px']['dy_p5_p95'], 'dx', res['tile_shift_spread_px']['dx_p5_p95'])
print('ring  T(master/raw)  S/N one RAW  S/N master')
for c, t_, s1, sm in zip(cent, Tf, Srr / Nrr, snrM):
    if c >= 0.05:
        print('%.2f  %.3f  %.3f  %.3f' % (c, t_, s1, sm))
json.dump(res, open(outp, 'w'), indent=1)
