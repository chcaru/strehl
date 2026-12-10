"""Where, if anywhere, should the ground's light be subtracted? Three black points, side by side.

The veil lane measured (veil.md 1.2, 1.5, 1.7) that the ground's 7-12 DN is the velvet's own light and does
not lie under the subject, which occludes the velvet. So:

  C  the first proposal: the ground's per-channel median subtracted from every pixel, shrink below 3 sigma
  N  no pedestal: black point 0 everywhere; the ground is keyed by the matte alone
  K  the pedestal (and the shrink) only in the key's margin: matte pixels within 12 px of the matte's edge,
     where the key's widening lets velvet through; the interior of the subject is untouched

  python pedestal_ab.py <name> <scene pickle>

Reported: planted-texture visibility by zone (as measure_plant.py; codes per stop and log gain), and the band
beside the silhouette (as rim.py). Body gain: target over the subject's median (C: of de-veiled luminance;
N and K: of the master's luminance). Finish: luminance shoulder, contrast on luminance (as variant C before).
"""
import json
import pathlib
import pickle
import sys

import numpy as np
from scipy import ndimage as ndi

import rl
import matte
import pipe
import tone

name, scp = sys.argv[1], sys.argv[2]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
target = S['target']
# the subject's median of the master's own luminance (no pedestal)
ys = []
for y0 in range(0, m.H, 512):
    k = mt.rows(y0, min(m.H, y0 + 512))[::3, ::3]
    ys.append(rl.luma(np.asarray(m.px[y0:y0 + 512:3, ::3], np.float32))[k > 0.5])
med_n = float(np.median(np.concatenate(ys)))
gain_c, gain_n = S['gain'], target / med_n
print('%s: subject median %.5f de-veiled, %.5f as it is; body gain C %+.2f stops, N and K %+.2f stops'
      % (name, S['median'], med_n, np.log2(gain_c), np.log2(gain_n)))
MARGIN = 12


def margin_weight(k):
    inside = ndi.binary_erosion(k > 0.5, iterations=MARGIN, border_value=1)
    return ndi.gaussian_filter(1.0 - inside.astype(np.float32), 3)


def render(v, k, which):
    if which == 'C':
        p, g = pipe.deveil(v, S['ped'], S['sy']) * np.float32(gain_c), gain_c
    elif which == 'N':
        p, g = v * np.float32(gain_n), gain_n
    else:
        w = margin_weight(k)[..., None]
        p, g = (w * pipe.deveil(v, S['ped'], S['sy']) + (1 - w) * v) * np.float32(gain_n), gain_n
    return p, pipe.finish_lum(p, 0.5, S['top'] * g, m.limit(), m.contrast)


T = 1024
rng = np.random.default_rng(11)
ZONES = [('dark', 0, 0.02), ('mid', 0.02, 0.25), ('bright', 0.25, 1.0), ('glint', 1.0, 1e9)]
cands = []
for y in range(256, m.H - T - 255, 768):
    for x in range(256, m.W - T - 255, 768):
        kk = mt.rows(y, y + T, x, x + T)[::8, ::8]
        cands.append((float((kk > 0.99).mean()), x, y))
cands.sort(reverse=True)
good = [q for q in cands if q[0] > 0.3]
tiles = good[::max(1, len(good) // 6)][:6]
acc, dark_level = {}, {w: [] for w in 'CNK'}
for share, x, y in tiles:
    v = m.crop(x, y, T, T)
    k = mt.rows(y, y + T, x, x + T)
    t = ndi.gaussian_filter(rng.normal(0, 1, (T, T)), 1.0) - ndi.gaussian_filter(rng.normal(0, 1, (T, T)), 3.0)
    t = (t / t.std() * 0.05).astype(np.float32)
    subj = ndi.binary_erosion(k > 0.99, iterations=4)
    subj[:32] = subj[-32:] = False
    subj[:, :32] = subj[:, -32:] = False
    y0 = ndi.gaussian_filter(rl.luma(m.place(v)), 4)
    for which in 'CNK':
        a = render(v, k, which)
        b = render(v * np.exp2(t)[..., None], k, which)
        dl = tone.logl(b[0]) - tone.logl(a[0])
        dc = (rl.luma(b[1]) - rl.luma(a[1])) * 255.0
        for zn, lo, hi in ZONES:
            msk = subj & (y0 >= lo) & (y0 < hi)
            if msk.sum() < 2000:
                continue
            tt = t[msk].astype(np.float64)
            q = acc.setdefault((which, zn), np.zeros(4))
            q += (float((dl[msk] * tt).sum()), float((tt * tt).sum()), float((dc[msk].astype(np.float64) ** 2).sum()), int(msk.sum()))
            if zn == 'dark':
                dark_level[which].append(rl.luma(a[1])[msk] * 255)
res = {'name': name, 'gain_c_stops': float(np.log2(gain_c)), 'gain_n_stops': float(np.log2(gain_n)), 'plant': {}, 'band': {}}
print('planted texture, codes per stop (log gain):   dark          mid           bright        glint | dark zone median code')
for which in 'CNK':
    cells = []
    for zn, _, _ in ZONES:
        if (which, zn) not in acc:
            cells.append('      -      ')
            continue
        q = acc[(which, zn)]
        cps, lg = float(np.sqrt(q[2] / q[3]) / 0.05), q[0] / q[1]
        res['plant']['%s %s' % (which, zn)] = {'codes_per_stop': cps, 'log_gain': lg}
        cells.append('%5.1f (%.3f)' % (cps, lg))
    dm = float(np.median(np.concatenate(dark_level[which])))
    res['plant']['%s dark median code' % which] = dm
    print('   %s                                         %s | %.1f' % (which, '  '.join(cells), dm))
# the band beside the silhouette
bands = {w: [] for w in 'CNK'}
n = 0
for y in range(0, m.H - T + 1, T):
    for x in range(0, m.W - T + 1, T):
        k = mt.rows(y, y + T, x, x + T)
        if not (0.02 < (k > 0.5).mean() < 0.98):
            continue
        v = m.crop(x, y, T, T)
        solid = ndi.binary_opening(rl.luma(v - S['ped']) > 12 * S['sy'], iterations=2)
        dist = ndi.distance_transform_edt(~solid)
        band = (dist >= 3) & (dist <= 24) & (k > 0.5)
        if band.sum() < 500:
            continue
        for which in 'CNK':
            bands[which].append((rl.luma(render(v, k, which)[1]) * k)[band] * 255)
        n += 1
for which in 'CNK':
    a = np.concatenate(bands[which])
    res['band'][which] = {'median': float(np.median(a)), 'p90': float(np.percentile(a, 90)), 'share_over_4_codes': float((a > 4).mean())}
    print('band beside the silhouette, %s: median %.2f codes, p90 %.2f, over 4 codes %.3f  (%d tiles)' % (which, np.median(a), np.percentile(a, 90), (a > 4).mean(), n))
(pathlib.Path(__file__).resolve().parent / 'results' / ('pedestal-ab-%s.json' % name)).write_text(json.dumps(res, indent=1))
