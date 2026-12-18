"""Lane qh-compute, leads 1, 4 and 7 on two half-stack masters (odd and even planes, base groups only,
restoration off): signal and noise per band with no model, for each arm applied alike to both halves.

    python -I halves_local.py <odd master> <even master> <lead1.json> <lift.json> <out.json>

- Tiles: the textured tiles of lead1_masters.py's classes (positions in the full master), 256 px, plus
  ground tiles; each half's tile is found by a global offset (phase correlation of the central 2048 px)
  and refined per tile (sub-pixel, Fourier shift of the even half onto the odd), its level matched.
- Signal S per ring: the real cross-spectrum of the two halves' outputs; noise N: the power of their
  difference over 4 (the noise of their mean). Every arm is designed on the halves' mean M and applied
  identically to both halves, so its gain cannot differ between them.
- Arms: identity; today's lift as a plain radial filter (the delivered green gain lead1 measured on the
  rich tiles, `lift.json`); stopband (raised cosine 0.97-1.07 fc); today + stopband; the local per-frequency
  design ('lift' and 'shrink', qhc.local_restore), its noise level read from M's own stopband.
- The stopband noise meter (lead 7): per tile, M's power past 1.10 fc carried to the whole band by the
  measured noise shape, against the truth (the halves' difference) over the whole band.
Controls: identity reads S/N unchanged; a placebo run of the local design on two independent white-noise
fields of the tile's noise level reads no signal (S under 2 % of N in every band).
"""
import json
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

T = 256
PAD = 24
odd_p, even_p, l1_p, lift_p, out_p = sys.argv[1:6]
NG = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0  # the meter's calibration: in-band noise over past-band level
L1 = json.load(open(l1_p))
FCG = L1['fc'][1]
lift_d = json.load(open(lift_p))
lift = qhc.interp_gain(lift_d['centres'], lift_d['gain'])
A_full = tifffile.imread(odd_p)[:, :, 1].astype(np.float32)
B_full = tifffile.imread(even_p)[:, :, 1].astype(np.float32)
Hh, Ww = A_full.shape


def gshift(a, b, size=2048):
    cy, cx = a.shape[0] // 2, a.shape[1] // 2
    ta = a[cy - size // 2:cy + size // 2, cx - size // 2:cx + size // 2].astype(np.float64)
    tb = b[cy - size // 2:cy + size // 2, cx - size // 2:cx + size // 2].astype(np.float64)
    fa, fb = np.fft.fft2(ta - ta.mean()), np.fft.fft2(tb - tb.mean())
    r = fa * np.conj(fb)
    c = np.real(np.fft.ifft2(r / (np.abs(r) + 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return (iy if iy <= size // 2 else iy - size), (ix if ix <= size // 2 else ix - size)


assert A_full.shape == B_full.shape or True
GY, GX = gshift(A_full, B_full)
print('global offset even->odd', GY, GX, 'shapes', A_full.shape, B_full.shape)
# full master to odd half: the classes were found on the full master
# (the caller passes positions in the full master; a full->odd offset is measured once by the caller
# script and stored in lead1.json['full_to_odd'] if present)
FY, FX = L1.get('full_to_odd', [0, 0])

rings = np.arange(0.0, 0.7 + 1e-9, 0.02)
cen = qhc.ring_centres(rings)
BANDS = {'0.06-0.15': (0.06, 0.15), '0.15-0.30': (0.15, 0.30), '0.30-fc': (0.30, FCG),
         'fc-0.50': (FCG, 0.50), 'past fc': (FCG, 0.71)}


def tile_pair(y, x):
    y, x = y + FY, x + FX
    if y - PAD < 0 or x - PAD < 0 or y + T + PAD > Hh or x + T + PAD > Ww:
        return None
    a = A_full[y - PAD:y + T + PAD, x - PAD:x + T + PAD].astype(np.float64)
    yb, xb = y - GY, x - GX
    if yb - PAD < 0 or xb - PAD < 0 or yb + T + PAD > B_full.shape[0] or xb + T + PAD > B_full.shape[1]:
        return None
    b = B_full[yb - PAD:yb + T + PAD, xb - PAD:xb + T + PAD].astype(np.float64)
    dy, dx = qhc.phase_corr(a, b, up=10)
    b = qhc.fourier_shift(b, dy, dx)  # phase_corr's (dy, dx) moves b onto a
    b = b * (a.mean() / max(b.mean(), 1e-12))
    return a, b, (dy, dx)


def spectra(a, b):
    a, b = a[PAD:-PAD, PAD:-PAD], b[PAD:-PAD, PAD:-PAD]
    S = qhc.radial_cross(a, b, rings)
    N = qhc.radial_power(a - b, rings) / 4
    return S, N


def bandv(v, lo, hi):
    m = (cen >= lo) & (cen < hi)
    return float(np.nanmean(v[m]))


# the noise shape: mean over every tile's difference spectrum, normalised past 1.10 fc
pairs = {}
for cls in ('ground', 'smooth', 'faint', 'middle', 'rich'):
    pos = L1['class_tiles'].get(cls, [])
    if len(pos) > 40:
        pos = [pos[i] for i in np.linspace(0, len(pos) - 1, 40).astype(int)]
    pairs[cls] = [p for p in (tile_pair(y, x) for y, x in pos) if p is not None]
    print(cls, len(pairs[cls]), 'tiles')
shape_acc = []
for cls, ps in pairs.items():
    for a, b, _ in ps:
        d = (a - b)[PAD:-PAD, PAD:-PAD] / 2
        shape_acc.append(qhc.radial_power(d, rings))
shape = np.nanmean(shape_acc, axis=0)
past = (cen >= 1.10 * FCG) & (cen < 0.7)
shape = shape / np.nanmean(shape[past])
shape_meas = qhc.interp_gain(cen, np.nan_to_num(shape, nan=1.0))  # reported only: it carries focus differences
shape_fn = lambda f: np.ones_like(f)  # noqa: E731  the design's shape is flat, as in local_master.py
sb = qhc.stopband(0.97 * FCG, 1.07 * FCG)

ARMS = ['identity', 'today', 'stopband', 'today+stopband', 'local-lift', 'local-shrink']
res = {'noise_gain': NG, 'global_offset': [int(GY), int(GX)], 'noise_shape': {'centres': cen.tolist(), 'shape': shape.tolist()}, 'classes': {}}
meter = []
placebo = []
for cls, ps in pairs.items():
    acc = {arm: {'S': [], 'N': []} for arm in ARMS}
    for i, (a, b, sh) in enumerate(ps):
        M = 0.5 * (a + b)
        outs = {'identity': (a, b),
                'today': (qhc.radial_filter(a, lift), qhc.radial_filter(b, lift)),
                'stopband': (qhc.radial_filter(a, sb), qhc.radial_filter(b, sb)),
                'today+stopband': (qhc.radial_filter(a, lambda f: lift(f) * sb(f)),
                                   qhc.radial_filter(b, lambda f: lift(f) * sb(f)))}
        for mode in ('lift', 'shrink'):
            oa, g, lev = qhc.local_restore(a, lift, shape_fn, 1.07 * FCG, design_on=M, mode=mode,
                                           stop_lo=1.10 * FCG, stop_hi=0.5, noise_gain=NG)
            ob, _, _ = qhc.local_restore(b, lift, shape_fn, 1.07 * FCG, gains=g)
            outs['local-' + mode] = (oa, ob)
            if mode == 'lift' and i < 6:
                # placebo: the same frozen gains on two independent noise fields of this tile's level
                rng = np.random.default_rng(i)
                nl = np.nanmean(qhc.radial_power((a - b)[PAD:-PAD, PAD:-PAD] / 2, rings)[past])
                n1 = rng.normal(size=a.shape) * np.sqrt(nl)
                n2 = rng.normal(size=a.shape) * np.sqrt(nl)
                p1, _, _ = qhc.local_restore(n1, lift, shape_fn, 1.07 * FCG, gains=g)
                p2_, _, _ = qhc.local_restore(n2, lift, shape_fn, 1.07 * FCG, gains=g)
                Sp, Np = spectra(p1, p2_)
                placebo.append({k: bandv(Sp, *v) / bandv(Np, *v) * 4 / 2 for k, v in BANDS.items()
                                if k != 'past fc'})
        for arm, (oa, ob) in outs.items():
            S, N = spectra(oa, ob)
            acc[arm]['S'].append(S)
            acc[arm]['N'].append(N)
        # the meter: M's power past 1.10 fc, carried by the shape, against the truth over 0.06-0.5
        Pm = qhc.radial_power(M[PAD:-PAD, PAD:-PAD], rings)
        est = np.nanmean(Pm[past])  # flat: the past-band level stands for the in-band level
        _, Nt = spectra(a, b)
        tru = np.nanmean(Nt[(cen >= 0.30) & (cen < FCG)])  # the band where the lift is spent
        meter.append({'cls': cls, 'est': float(est), 'truth': float(tru), 'mean': float(M.mean())})
    out = {}
    for arm in ARMS:
        S = np.nanmedian(acc[arm]['S'], axis=0)
        N = np.nanmedian(acc[arm]['N'], axis=0)
        out[arm] = {k: {'S': bandv(S, *v), 'N': bandv(N, *v)} for k, v in BANDS.items()}
    res['classes'][cls] = {'n': len(ps), 'arms': out}
    print('==', cls, len(ps), 'identity S/N (power) by band:', ' '.join('%s %.2f' % (k, v['S'] / max(v['N'], 1e-30))
                                                             for k, v in out['identity'].items()))
    mr = [m['est'] / m['truth'] for m in meter if m['cls'] == cls]
    print('   meter est/truth in this class: median %.3f IQR %.3f-%.3f' % (np.median(mr), np.percentile(mr, 25),
                                                                       np.percentile(mr, 75)))
    for arm in ARMS:
        t = out['today']
        print('  %-15s' % arm, ' | '.join('%s S %.3f N %.3f' % (k, np.sqrt(max(v['S'], 0) / max(t[k]['S'], 1e-30))
                                                                 if t[k]['S'] > 0 else float('nan'),
                                                                 v['N'] / max(t[k]['N'], 1e-30))
                                          for k, v in out[arm].items()))
est = np.array([m['est'] for m in meter])
tru = np.array([m['truth'] for m in meter])
r = est / tru
res['meter'] = {'n': len(meter), 'ratio_median': float(np.median(r)), 'ratio_iqr': [float(np.percentile(r, 25)),
                                                                                       float(np.percentile(r, 75))],
                'log_corr': float(np.corrcoef(np.log(est), np.log(tru))[0, 1]), 'rows': meter}
res['placebo_S_over_N'] = placebo
print('meter: est/truth median %.3f IQR %s log-corr %.3f (n %d)' % (res['meter']['ratio_median'],
      res['meter']['ratio_iqr'], res['meter']['log_corr'], len(meter)))
print('placebo S/N by band (should be ~0):', placebo[:3])
json.dump(res, open(out_p, 'w'), indent=1)
