"""Half-stack score of engine arms (the protocol's unit, plan section 7.2 item 5).

    python -I halves.py <out.json> <b3 top, cy/px> <ref>=<even master>,<odd master> <arm>=<even>,<odd> ...
        [--tiles N] [--misregister PX]

Each master is the engine's linear master (BT.709) of the even or the odd planes of one stack
(STREHL_FRAME_PARITY), so the two halves of an arm have independent noise and independent weights. Green
channel. Tiles: 384 px crops on a grid, scored on the central 256 px (Hann window, contrast units: divided by
the reference's tile mean, the same divisor for every arm). Signal per 0.02 cy/px ring is the real cross
spectrum of the two halves, noise the mean auto spectrum minus it; rings within 1.5 bins of either axis are
left out. Bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-<b3 top> (the protocol reads B3 below the aperture's
diffraction cutoff only).

Tiles chosen on the reference alone: subject tiles are the N with the largest B2 signal (B3 with --rank-b3)
among those whose mean is above the 60th percentile of tile means and whose maximum (either half) stays under
half the master's 99.99th percentile (--peak-frac F: F times it; F above 1: (F - 1) times the halves'
maximum, so 1.9 is 0.9 of the maximum); ground tiles are the 12 tiles with the lowest mean.

Per arm against the reference: delivered signal per band (sum over tiles), noise as delivered, and noise at
matched transfer: per ring the arm's noise times (reference signal / arm signal), summed over the band, over
the reference's noise; rings where either signal is not positive are left out and counted. Dark level: the
mean of the pixels the reference's half-mean puts under its 10th percentile in each subject tile, arm minus
reference, over the tile median (median and worst tile). Ground: signal over noise per band (must be about 0).

--misregister PX shifts every arm's odd half by PX pixels before scoring: the planted failing input (the
score must collapse: signal down, noise up).

How it can be fooled: the half-stack split counts the halves' disagreement as noise (below 0.30 cy/px it is
mostly not sensor noise: the review), and it rewards any averaging of planes; a repeatable error common to
both halves (a local gain that follows texture) counts as signal. Read B3 as the noise statement and the
delivered signal and the crops for detail.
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
mis = 0
rank = 1
peak_frac = 0.5
if '--rank-b3' in args:
    rank = 2
    args.remove('--rank-b3')
if '--peak-frac' in args:
    i = args.index('--peak-frac')
    peak_frac = float(args[i + 1])
    del args[i:i + 2]
if '--tiles' in args:
    i = args.index('--tiles')
    ntiles = int(args[i + 1])
    del args[i:i + 2]
if '--misregister' in args:
    i = args.index('--misregister')
    mis = int(args[i + 1])
    del args[i:i + 2]
out_path, b3top = args[0], float(args[1])
arms = []
for spec in args[2:]:
    name, paths = spec.split('=', 1)
    e, o = paths.split(',')
    arms.append((name, e, o))
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, b3top))
BAND_OF_RING = np.array([next((b for b, (lo, hi) in enumerate(BANDS) if lo <= f < hi), -1) for f in RING_F])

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


def spec(img, level):
    a = img[M:M + T, M:M + T].astype(np.float64)
    return np.fft.fft2((a - a.mean()) * HANN) / (level * np.sqrt(WE) * T)


def rings(v):
    return np.bincount(LBL[OK], v.ravel()[OK], minlength=NR)[:NR]


ref_name, ref_e, ref_o = arms[0]
E, O = green(ref_e), green(ref_o)
H, W = E.shape
mean = 0.5 * (E + O)
scale = float(np.percentile(mean, 99.99))
top = float(max(E.max(), O.max()))
cells = [(y, x) for y in range(C, H - 2 * C, C) for x in range(C, W - 2 * C, C)]
info = []
for (y, x) in cells:
    e, o = E[y:y + C, x:x + C], O[y:y + C, x:x + C]
    lv = float(mean[y + M:y + M + T, x + M:x + M + T].mean())
    peak = float(max(e.max(), o.max()))
    info.append(dict(y=y, x=x, level=lv, peak=peak))
levels = np.array([t['level'] for t in info])
lv60 = float(np.percentile(levels, 60))
limit = peak_frac * scale if peak_frac <= 1.0 else (peak_frac - 1.0) * top
cand = [t for t in info if t['level'] > lv60 and t['peak'] < limit and t['level'] > 0]
for t in cand:
    y, x = t['y'], t['x']
    c = rings((spec(E[y:y + C, x:x + C], t['level']) * np.conj(spec(O[y:y + C, x:x + C], t['level']))).real)
    t['b2'] = float(c[BAND_OF_RING == rank].sum())
cand.sort(key=lambda t: -t['b2'])
subject = cand[:ntiles]
ground = sorted(info, key=lambda t: t['level'])[:12]
del E, O, mean


def score(e_path, o_path, tiles, ref_levels, shift=0):
    E, O = green(e_path), green(o_path)
    if shift:
        O = np.roll(O, shift, axis=1)
    sig = np.zeros(NR)
    noi = np.zeros(NR)
    crops = []
    for t, lvl in zip(tiles, ref_levels):
        y, x = t['y'], t['x']
        e, o = E[y:y + C, x:x + C], O[y:y + C, x:x + C]
        Fa, Fb = spec(e, lvl), spec(o, lvl)
        c = rings((Fa * np.conj(Fb)).real)
        a = 0.5 * (rings(np.abs(Fa) ** 2) + rings(np.abs(Fb) ** 2))
        sig += c
        noi += a - c
        crops.append(0.5 * (e + o)[M:M + T, M:M + T].astype(np.float64))
    return sig, noi, crops


def bands(v):
    return [float(v[BAND_OF_RING == b].sum()) for b in range(3)]


res = {'rank_band': rank + 1, 'peak_limit': limit, 'b3_top': b3top, 'tiles': len(subject), 'ground_tiles': len(ground), 'misregister_px': mis,
       'subject_tiles': [(t['y'], t['x']) for t in subject], 'arms': {}}
ref_levels = [t['level'] for t in subject]
gref_levels = [max(t['level'], 1e-9) for t in ground]
R = {}
for name, e, o in arms:
    sh = mis if name != ref_name else 0
    s, n, crops = score(e, o, subject, ref_levels, sh)
    gs, gn, _ = score(e, o, ground, gref_levels, sh)
    R[name] = (s, n, crops)
    res['arms'][name] = {'signal': bands(s), 'noise': bands(n), 'ground_signal': bands(gs),
                         'ground_noise': bands(gn), 'signal_rings': s.tolist(), 'noise_rings': n.tolist()}
sr, nr, cref = R[ref_name]
for name, (s, n, crops) in R.items():
    row = res['arms'][name]
    row['signal_rel'] = [a / b for a, b in zip(bands(s), bands(sr))]
    row['noise_rel'] = [a / b for a, b in zip(bands(n), bands(nr))]
    nm, skipped = [], []
    for b in range(3):
        sel = (BAND_OF_RING == b)
        good = sel & (s > 0) & (sr > 0)
        nm.append(float((n[good] * sr[good] / s[good]).sum() / nr[good].sum()))
        skipped.append(int(sel.sum() - good.sum()))
    row['noise_at_matched_transfer'] = nm
    row['rings_skipped'] = skipped
    dark = []
    for a, r in zip(crops, cref):
        dk = r <= np.percentile(r, 10)
        dark.append((a[dk].mean() - r[dk].mean()) / np.median(r))
    row['dark_shift_median'] = float(np.median(dark))
    row['dark_shift_worst'] = float(dark[int(np.argmax(np.abs(dark)))])
    row['ground_snr'] = [a / b if b > 0 else None for a, b in zip(row['ground_signal'], row['ground_noise'])]

json.dump(res, open(out_path, 'w'), indent=1)
f3 = lambda v: ' / '.join('%.3f' % x for x in v)
print('%d subject tiles, %d ground tiles, B3 0.30-%.2f, misregister %d px, reference %s' % (
    len(subject), len(ground), b3top, mis, ref_name))
print('| arm | signal B1 / B2 / B3 | noise as delivered | noise at matched transfer | dark shift median, worst | ground signal/noise |')
print('| --- | --- | --- | --- | --- | --- |')
for name in R:
    r = res['arms'][name]
    print('| %s | %s | %s | %s | %+.4f, %+.4f | %s |' % (
        name, f3(r['signal_rel']), f3(r['noise_rel']), f3(r['noise_at_matched_transfer']),
        r['dark_shift_median'], r['dark_shift_worst'],
        ' / '.join('%.3f' % x if x is not None else '-' for x in r['ground_snr'])))
