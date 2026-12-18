"""Review of qh-compute (band end, N1, and the repeat-set check): green's optical band from single RAWs,
with no engine in the path, and what frame-to-frame registration and averaging look like.

    python -I rawspec.py <crops.npz> <out.json> [--members-per-group 4] [--pairs a:b,...]

Input: uint16 CFA crops of one region from consecutive RAWs (rawcrop.py), black not removed.
Estimator (green only; red and blue sit on a pitch-2 lattice in one RAW and cannot be read past 0.25
cycles/px without assembling members):
- each RAW's green as a zero-filled mosaic (zeros on red and blue sites), black removed, its green mean
  removed on green sites, Hann window, 256 px tiles (a grid over the crop);
- for a pair of RAWs of the same scene (any members: on the axes the mosaic's replicas sit 0.5 or more
  from the origin, so a wedge of +-8 degrees about each axis carries no alias of anything under 0.5), the
  cross-spectrum Fa conj(Fb); the pair's translation d is fitted from the phase at |f| < 0.06 and removed
  (exp(+2 pi i f.d)); signal S = Re(.), noise per RAW N = (|Fa|^2 + |Fb|^2) / 2 - S;
- per ring of 0.01 in the axial wedge, summed over tiles that hold detail, S/N in power; the band end is
  where S/N first falls under 0.1 and 0.02 (the lane's two thresholds); the null is 0.55-0.70 on the axes
  where nothing can pass (blank by construction if the estimator is honest).
- Registration readings: the fitted d between members of a group and between groups (px).
- Coherence with time apart: S(f) for pairs a few seconds apart (members of a group) and minutes apart
  (groups 1 and 9) in 0.30-0.43; equal S means averaging frames adds signal-to-noise as 1 / k.
- Temporal noise on the same data: each pair's N (signal and translation removed) as a per-site variance,
  against the injected model 0.4040 x level + 1.334^2 DN^2 (strehl-core profile, ISO 100). A first version
  read pixel differences on "flat" sites; drift between groups leaked into it (removed).
- Placebo: tiles of one frame against different tiles of another (no common scene) must read S/N 0.
"""
import json
import sys

import numpy as np

d = np.load(sys.argv[1])
outp = sys.argv[2]
crops = d['crops'].astype(np.float32)
black = float(np.mean(d['black']))
pat = d['pat']
desc = str(d['desc'])
nf, S0, _ = crops.shape
crops -= black
gmask = np.zeros((S0, S0), bool)
for yy in (0, 1):
    for xx in (0, 1):
        if desc[pat[yy, xx]] == 'G':
            gmask[yy::2, xx::2] = True
T = int(__import__('os').environ.get('RAWSPEC_TILE', '256'))
# clipped tiles out (added after the first run: pinned glints read as signal past any cutoff)
hot = crops.max(0) >= 15000 - black
tiles = [(y, x) for y in range(0, S0 - T + 1, T) for x in range(0, S0 - T + 1, T) if not hot[y:y + T, x:x + T].any()]
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
f = np.hypot(fx, fy)
ang = np.degrees(np.arctan2(np.abs(fy), np.abs(fx)))
# bins on the axes whose every mosaic replica centre (+-0.5, +-0.5) lies 0.5 or more away: on the axes
# themselves (|fy| or |fx| under one bin); a +-8 degree wedge was tried first and its edge near 0.48
# cycles/px sits 0.43 from a replica centre (signal folded in), so it is not used.
rep = np.min([np.hypot(fx - a, fy - b) for a in (-0.5, 0.5) for b in (-0.5, 0.5)], axis=0)
axial = ((np.abs(fy) <= 1.0 / T) | (np.abs(fx) <= 1.0 / T)) & (rep >= 0.499)
win = np.outer(np.hanning(T), np.hanning(T))
rings = np.arange(0.0, 0.71, 0.01)
ridx = np.digitize(f, rings) - 1
cent = 0.5 * (rings[1:] + rings[:-1])


def mosaic_fft(img):
    out = {}
    for (y, x) in tiles:
        t = img[y:y + T, x:x + T].copy()
        m = gmask[y:y + T, x:x + T]
        t[m] -= t[m].mean()
        t[~m] = 0
        out[(y, x)] = np.fft.fft2(t * win)
    return out


low = (f > 0) & (f < 0.06)


def fit_shift(c):
    """Translation (dy, dx) with c ~ |c| exp(-2 pi i f.d): weighted least squares on the unwrapped phase of
    the low band, after a coarse integer search."""
    lp = np.where(f < 0.2, c, 0)  # coarse: the cross-correlation peak of the band under 0.2 (no replicas)
    cc = np.real(np.fft.ifft2(lp))
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    dy = float(iy if iy <= T // 2 else iy - T)
    dx = float(ix if ix <= T // 2 else ix - T)
    # the sign convention of the peak is checked against the phase fit below (both signs tried)
    cands = []
    for sy, sx in ((dy, dx), (-dy, -dx)):
        v = np.real((c[low] * np.exp(2j * np.pi * (fy * sy + fx * sx)[low])).sum())
        cands.append((v, sy, sx))
    _, dy, dx = max(cands)
    for step in (0.5, 0.25):
        for _ in range(3):
            cand = [(np.real((c[low] * np.exp(2j * np.pi * (fy * (dy + a) + fx * (dx + b))[low])).sum()), dy + a, dx + b)
                    for a in (-step, 0, step) for b in (-step, 0, step)]
            _, dy, dx = max(cand)
    for step in (0.1, 0.03, 0.01):
        for _ in range(3):
            cand = [(np.real((c[low] * np.exp(2j * np.pi * (fy * (dy + a) + fx * (dx + b))[low])).sum()), dy + a, dx + b)
                    for a in (-step, 0, step) for b in (-step, 0, step)]
            _, dy, dx = max(cand)
    return dy, dx


fft_cache = {}


def F(i):
    if i not in fft_cache:
        if len(fft_cache) > 24:
            fft_cache.pop(next(iter(fft_cache)))
        fft_cache[i] = mosaic_fft(crops[i])
    return fft_cache[i]


def pair(i, j, sel=None):
    A, B = F(i), F(j)
    Ssum = np.zeros(len(cent))
    Nsum = np.zeros(len(cent))
    Sall = np.zeros(len(cent))
    Nall = np.zeros(len(cent))
    shifts = []
    for k in (sel if sel is not None else tiles):
        c = A[k] * np.conj(B[k])
        dy, dx = fit_shift(c)
        shifts.append((dy, dx))
        s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
        n = 0.5 * (np.abs(A[k]) ** 2 + np.abs(B[k]) ** 2) - s
        for arr, msk in ((Ssum, axial), (Sall, np.ones_like(axial))):
            pass
        Ssum += np.bincount(ridx[axial], s[axial], len(rings))[:len(cent)]
        Nsum += np.bincount(ridx[axial], n[axial], len(rings))[:len(cent)]
        Sall += np.bincount(ridx.ravel(), s.ravel(), len(rings))[:len(cent)]
        Nall += np.bincount(ridx.ravel(), n.ravel(), len(rings))[:len(cent)]
    return Ssum, Nsum, Sall, Nall, np.array(shifts)


def band_end(snr, thr):
    for c, v in zip(cent, snr):
        if c > 0.15 and v < thr:
            return round(float(c), 3)
    return None


res = {'frames': int(nf), 'tile': T}
G = 4
ng = nf // G
# 1. which tiles hold detail: green power 0.15-0.30 over 0.55-0.70 in the first pair, top half
S1, N1, _, _, _ = pair(0, G * (ng // 2))
det = []
for k in tiles:
    a = F(0)[k]
    p = np.abs(a) ** 2
    det.append(p[(f >= 0.15) & (f < 0.30)].mean() / p[(f >= 0.55) & (f < 0.70) & axial].mean())
order = np.argsort(det)[::-1]
sel = [tiles[i] for i in order[:len(tiles) // 2]]
res['detail_tiles'] = [list(map(int, t)) for t in sel]

# 2. band end from many pairs, each member position against the same position half a run later
Ss = np.zeros(len(cent)); Ns = np.zeros(len(cent)); Sa = np.zeros(len(cent)); Na = np.zeros(len(cent))
across = []
for g in range(ng // 2):
    for m in range(G):
        i, j = g * G + m, (g + ng // 2) * G + m
        s, n, sa, na, sh = pair(i, j, sel)
        Ss += s; Ns += n; Sa += sa; Na += na
        across.append(np.median(sh, 0).tolist())
snr = Ss / Ns
res['green_axial_snr_by_ring'] = {('%.3f' % c): round(float(v), 4) for c, v in zip(cent, snr)}
res['green_band_end_snr_0.1'] = band_end(snr, 0.1)
res['green_band_end_snr_0.02'] = band_end(snr, 0.02)
null = snr[(cent >= 0.55) & (cent < 0.70)]
res['null_0.55_0.70_mean_sd'] = [float(null.mean()), float(null.std())]
nyq = snr[(cent >= 0.47) & (cent < 0.50)]
res['snr_0.47_0.50'] = float(nyq.mean())
res['pairs_used'] = len(across)
res['across_group_shift_px_median_per_pair'] = across[:12]
print('green axial S/N band end 0.1:', res['green_band_end_snr_0.1'], '0.02:', res['green_band_end_snr_0.02'],
      'null mean/sd', np.round(res['null_0.55_0.70_mean_sd'], 4), 'S/N 0.47-0.50', round(res['snr_0.47_0.50'], 4))
print(' S/N by ring 0.30-0.60:', ' '.join('%.2f:%.3f' % (c, v) for c, v in zip(cent, snr) if 0.30 <= c <= 0.60))

# 3. registration: members within each group against member 1; groups against group 1 (member 1)
within = []
for g in range(ng):
    row = []
    for m in range(1, G):
        _, _, _, _, sh = pair(g * G, g * G + m, sel[:6])
        row.append(np.median(sh, 0).round(3).tolist())
    within.append(row)
res['member_offsets_vs_member1_px'] = within
grp = []
for g in range(1, ng):
    _, _, _, _, sh = pair(0, g * G, sel[:6])
    grp.append(np.median(sh, 0).round(3).tolist())
res['group_offsets_vs_group1_member1_px'] = grp
print('member offsets, group 1:', within[0], 'group 2:', within[1])
print('group drift vs group 1 (dy, dx):', grp)

# 4. coherence against time apart, in 0.30-0.43 (axial): members of one group vs groups far apart
def sband(s, n, lo, hi):
    m = (cent >= lo) & (cent < hi)
    return float(s[m].sum()), float(n[m].sum())


co = {}
for name, prs in (('members_1_3_same_group', [(g * G, g * G + 2) for g in range(ng)]),
                  ('same_member_adjacent_groups', [(g * G, (g + 1) * G) for g in range(ng - 1)]),
                  ('same_member_groups_half_run_apart', [(g * G, (g + ng // 2) * G) for g in range(ng // 2)])):
    st = []
    for i, j in prs:
        s, n, _, _, _ = pair(i, j, sel)
        st.append([sband(s, n, 0.30, 0.43)[0] / sband(s, n, 0.10, 0.20)[0], sband(s, n, 0.30, 0.43)[0] / sband(s, n, 0.30, 0.43)[1]])
    st = np.array(st)
    co[name] = {'n': len(prs), 'S(0.30-0.43)/S(0.10-0.20) median': float(np.median(st[:, 0])),
                'S/N(0.30-0.43) median': float(np.median(st[:, 1]))}
res['coherence'] = co
print('coherence:', json.dumps(co))

# 6. placebo: each tile of frame i against a DIFFERENT tile of frame j (no common scene): S/N must read 0
Sp = np.zeros(len(cent)); Np = np.zeros(len(cent))
for g in range(ng // 2):
    A, B = F(g * G), F((g + ng // 2) * G)
    for a_, b_ in zip(sel, sel[1:] + sel[:1]):
        c = A[a_] * np.conj(B[b_])
        dy, dx = fit_shift(c)
        s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
        n = 0.5 * (np.abs(A[a_]) ** 2 + np.abs(B[b_]) ** 2) - s
        Sp += np.bincount(ridx[axial], s[axial], len(rings))[:len(cent)]
        Np += np.bincount(ridx[axial], n[axial], len(rings))[:len(cent)]
pl = Sp / Np
res['placebo_snr_by_band'] = {b: float(np.nanmean(pl[(cent >= lo) & (cent < hi)])) for b, (lo, hi) in
                              {'0.10-0.20': (0.10, 0.20), '0.20-0.30': (0.20, 0.30), '0.30-0.43': (0.30, 0.43),
                               '0.43-0.50': (0.43, 0.50)}.items()}
print('placebo S/N by band (must be ~0):', {k: round(v, 4) for k, v in res['placebo_snr_by_band'].items()})

# 7. temporal noise per green site against the injected model, from N (signal removed by the pair's own
# cross-spectrum, misregistration removed by the fitted translation): white noise of variance v on the
# green sites reads E|F|^2 = v x sum(w^2 on green sites), all frequencies 0.15-0.50 (any direction).
wg = {k: (win ** 2)[gmask[k[0]:k[0] + T, k[1]:k[1] + T]].sum() for k in tiles}
band = (f >= 0.15) & (f <= 0.5)
rows = []
for g in range(ng - 1):
    i, j = g * G, (g + 1) * G
    A, B = F(i), F(j)
    for k in tiles:
        c = A[k] * np.conj(B[k])
        dy, dx = fit_shift(c)
        s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
        n = 0.5 * (np.abs(A[k]) ** 2 + np.abs(B[k]) ** 2) - s
        v = float(n[band].mean() / wg[k])
        lev = float(0.5 * (crops[i][k[0]:k[0] + T, k[1]:k[1] + T][gmask[k[0]:k[0] + T, k[1]:k[1] + T]].mean()
                           + crops[j][k[0]:k[0] + T, k[1]:k[1] + T][gmask[k[0]:k[0] + T, k[1]:k[1] + T]].mean()))
        rows.append((lev, v, k in sel))
rows = np.array(rows, float)
model = 0.4040 * rows[:, 0] + 1.334 ** 2
ratio = rows[:, 1] / model
sl, ic = np.polyfit(rows[:, 0], rows[:, 1], 1)
res['temporal_noise'] = {'tiles_x_pairs': int(len(rows)), 'level_range_dn': [float(rows[:, 0].min()), float(rows[:, 0].max())],
                         'var_over_model_median_all': float(np.median(ratio)),
                         'var_over_model_median_detail_tiles': float(np.median(ratio[rows[:, 2] == 1])),
                         'var_over_model_median_other_tiles': float(np.median(ratio[rows[:, 2] == 0])),
                         'fit_slope_dn_per_e': float(sl), 'fit_intercept_dn2': float(ic)}
print('temporal noise vs model (0.4040 x level + 1.334^2):', json.dumps(res['temporal_noise']))
json.dump(res, open(outp, 'w'), indent=1)
