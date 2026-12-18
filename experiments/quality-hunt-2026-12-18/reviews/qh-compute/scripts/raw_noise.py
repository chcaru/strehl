"""Review of qh-compute, repeat set: temporal noise per green site of single RAWs against the injected model
(strehl-core profile, ISO 100: variance = 0.4040 DN/e x level + 1.334^2 DN^2), like for like (a per-site
temporal variance in RAW DN against the model's per-site variance at the same level).

    python -I raw_noise.py <crops.npz> <out.json> [tile]

Per unclipped tile (no RAW sample of the run at or over 15 000 DN) and pair of RAWs of the same scene, the
cross-spectrum with its fitted translation removed gives the scene S; N = (|A|^2 + |B|^2) / 2 - S is one RAW's
noise, white on the green sites: per-site variance v = mean of N over 0.15-0.50 cycles/px / sum(w^2 on green
sites). Pair kinds: the same member position of groups g and g + n/2 (pixel-tied pattern coherent: it counts
as signal, at the wrong lag, so v is biased up by its decorrelated part) and member 1 against member 3 of
groups g + n/2 (the pattern sits a photosite away). Flat tiles first (the control: little scene, so any
excess is not scene decorrelation): the half of tiles with the least green power in 0.15-0.30.
"""
import json
import sys

import numpy as np

d = np.load(sys.argv[1])
outp = sys.argv[2]
T = int(sys.argv[3]) if len(sys.argv) > 3 else 128
black = float(np.mean(d['black']))
crops = d['crops'].astype(np.float32) - black
pat, desc = d['pat'], str(d['desc'])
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
win = np.outer(np.hanning(T), np.hanning(T))
low = (f > 0) & (f < 0.06)
band = (f >= 0.15) & (f <= 0.5)
hot = crops.max(0) >= 15000 - black
tiles = [(y, x) for y in range(0, S0 - T + 1, T) for x in range(0, S0 - T + 1, T) if not hot[y:y + T, x:x + T].any()]


def mos(img, k):
    y, x = k
    t = img[y:y + T, x:x + T].copy()
    m = gmask[y:y + T, x:x + T]
    lev = float(t[m].mean())
    t[m] -= lev
    t[~m] = 0
    return np.fft.fft2(t * win), lev


def fit_shift(c):
    lp = np.where(f < 0.2, c, 0)
    cc = np.real(np.fft.ifft2(lp))
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    dy = float(iy if iy <= T // 2 else iy - T)
    dx = float(ix if ix <= T // 2 else ix - T)
    cands = [(np.real((c[low] * np.exp(2j * np.pi * (fy * sy + fx * sx)[low])).sum()), sy, sx)
             for sy, sx in ((dy, dx), (-dy, -dx))]
    _, dy, dx = max(cands)
    for step in (0.5, 0.25, 0.1, 0.03):
        for _ in range(3):
            cand = [(np.real((c[low] * np.exp(2j * np.pi * (fy * (dy + a) + fx * (dx + b))[low])).sum()), dy + a, dx + b)
                    for a in (-step, 0, step) for b in (-step, 0, step)]
            _, dy, dx = max(cand)
    return dy, dx


flat_score = {k: float((np.abs(mos(crops[0], k)[0]) ** 2)[(f >= 0.15) & (f < 0.30)].mean()) for k in tiles}
order = sorted(tiles, key=lambda k: flat_score[k])
flat = set(order[:len(order) // 2])
res = {'tile': T, 'unclipped_tiles': len(tiles)}
for name, prs in (('same member, g vs g+n/2', [(g * G, (g + ng // 2) * G) for g in range(ng // 2)]),
                  ('member 1 of g vs member 3 of g+n/2', [(g * G, (g + ng // 2) * G + 2) for g in range(ng // 2)])):
    rows = []
    for i, j in prs:
        for k in tiles:
            A, la = mos(crops[i], k)
            B, lb = mos(crops[j], k)
            wg = (win ** 2)[gmask[k[0]:k[0] + T, k[1]:k[1] + T]].sum()
            c = A * np.conj(B)
            dy, dx = fit_shift(c)
            s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
            n = 0.5 * (np.abs(A) ** 2 + np.abs(B) ** 2) - s
            v = float(n[band].mean() / wg)
            lev = 0.5 * (la + lb)
            rows.append((lev, v, k in flat))
    rows = np.array(rows, float)
    model = 0.4040 * rows[:, 0] + 1.334 ** 2
    r = rows[:, 1] / model
    fl = rows[:, 2] == 1
    sl, ic = np.polyfit(rows[fl, 0], rows[fl, 1], 1)
    res[name] = {'n': int(len(rows)), 'level_dn_p5_p95': np.percentile(rows[:, 0], [5, 95]).tolist(),
                 'var_over_model_median_flat_tiles': float(np.median(r[fl])),
                 'var_over_model_median_detail_tiles': float(np.median(r[~fl])),
                 'flat_fit_slope_dn_per_e': float(sl), 'flat_fit_intercept_dn2': float(ic)}
    print(name, json.dumps(res[name]))
json.dump(res, open(outp, 'w'), indent=1)
