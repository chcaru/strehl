"""Lane qh-shadow, test 2: how many single groups' worth of averaging the finished stack holds at one depth.

    python neff.py <render dir> <out.json>

Inputs (renders of lane qh-shadow, restoration off, base groups only): t14-mean (the 14-group mean at the repeat
plane 60 680, the truth), p4a-mean / p4b-mean and p2a-mean / p2b-mean (disjoint pairs: the single group's noise,
P(a - b) x k / 2), pf-off (the whole product, step 17), ho-off and he-off (its odd and even planes, step 34; the odd
half holds plane 60 680 itself, the even half its neighbours 17 units either side). Tiles: 64 px where the pf
render's own depth map puts the surface within 1.5 planes of plane 40 (60 680), in the subject (truth luminance over
0.004). Every master is registered onto the truth (reg.fit). Per tile and band (luminance):
  var_single = mean of the two pairs' estimates; for X in pf, ho, he: P(X - truth) - var_single / 14 = what X adds
  (its noise, plus any real difference from the truth: focus blend, the 40 minutes between the stack and the repeat
  set); N_eff(X) = var_single / that. Real differences can only lower N_eff, so N_eff is a lower bound on the fold's
  averaging. Tiles are classed by the truth's texture (independent of the noise read).
"""
import json
import os
import sys

import numpy as np
import tifffile

import reg
import shadow as S

R = sys.argv[1]
out = sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
truth = mp('t14-mean')
arms = {t: mp(t) for t in ('p4a-mean', 'p4b-mean', 'p2a-mean', 'p2b-mean', 'pf-off', 'ho-off', 'he-off')}
# cu-def's depth map: the same capture and frames (a render with the restoration off writes none)
with tifffile.TiffFile('C:/strehl-scratch/impl/qh-compute/render/cu-def/result.depth.tif') as tf:
    foc = tf.pages[0].asarray().astype(float)
    con = tf.pages[1].asarray().astype(float)


def fit_near40(mov, blk=192):
    """The product renders and the repeat set's differ by the stack's own coverage scale (several px over the
    frame): an affine shift field fitted only on blocks in focus near plane 40 in both, rejection at 1 px then
    0.3 px."""
    pts = []
    for y in range(64, 6336 - blk - 64, 96):
        for x in range(64, 9504 - blk - 64, 96):
            fz = foc[y // 16:(y + blk) // 16, x // 16:(x + blk) // 16]
            cz = con[y // 16:(y + blk) // 16, x // 16:(x + blk) // 16]
            if (np.abs(fz - 40) < 3).mean() < 0.3 or (cz > 0).mean() < 0.5:
                continue
            a = S.lum(S.crop(truth, y, x, blk))
            if a.mean() < 0.01:
                continue
            b = S.lum(S.crop(mov, y, x, blk))
            dy, dx = S.phase_corr(a, b, up=10)
            pts.append((y + blk / 2, x + blk / 2, dy, dx))
    p = np.array(pts)
    A = np.c_[np.ones(len(p)), p[:, 0] / 1000, p[:, 1] / 1000]
    keep = np.ones(len(p), bool)
    for thr in (1.0, 0.3):
        cy = np.linalg.lstsq(A[keep], p[keep, 2], rcond=None)[0]
        cx = np.linalg.lstsq(A[keep], p[keep, 3], rcond=None)[0]
        r = np.hypot(A @ cy - p[:, 2], A @ cx - p[:, 3])
        keep = r < thr
    return dict(cy=cy.tolist(), cx=cx.tolist(), n=int(len(p)), kept=int(keep.sum()),
                rms=float(np.sqrt((r[keep] ** 2).mean())), mean_shift=[float(np.median(p[keep, 2])),
                                                                      float(np.median(p[keep, 3]))])


prev = out + '.fits.json'  # the registrations of an earlier run, reused (they depend only on the masters)
if os.path.exists(prev):
    fits = json.load(open(prev))
else:
    fits = {t: (reg.fit(truth, m) if t.startswith('p') and t != 'pf-off' else fit_near40(m)) for t, m in arms.items()}
    json.dump(fits, open(prev, 'w'))
for t, f in fits.items():
    print(t, 'reg rms %.3f kept %d/%d shift %s' % (f['rms'], f['kept'], f['n'], f['mean_shift']), flush=True)
T = 64
TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
rows = []
for y in range(128, 6336 - 192, 64):
    for x in range(128, 9504 - 192, 64):
        cy, cx = (y + 32) // 16, (x + 32) // 16
        # the pf map is in pf's own frame, the truth's within about 2 px: a 64 px tile is 4 cells
        fz = foc[cy - 2:cy + 2, cx - 2:cx + 2]
        cz = con[cy - 2:cy + 2, cx - 2:cx + 2]
        if (cz > 0).mean() < 0.75 or np.median(np.abs(fz - 40)) > TOL:
            continue
        t = S.crop(truth, y, x, T)
        tl = S.lum(t)
        if tl.mean() < 0.004:
            continue
        c = {k: S.lum(reg.aligned_crop(m, fits[k], y, x, T)) for k, m in arms.items()}
        r = dict(y=y, x=x, lev=float(tl.mean()), tex=S.band_power(tl, 0.06, 0.30) / tl.mean() ** 2)
        for lo, hi in S.BANDS:
            b = '%.2f' % lo
            vs = 0.5 * (S.band_power(c['p4a-mean'] - c['p4b-mean'], lo, hi) * 4 / 2 +
                        S.band_power(c['p2a-mean'] - c['p2b-mean'], lo, hi) * 2 / 2)
            r['single' + b] = vs
            for k in ('pf-off', 'ho-off', 'he-off'):
                r[k + b] = S.band_power(c[k] - tl, lo, hi)
        rows.append(r)
print('tiles', len(rows), flush=True)
tex = np.array([r['tex'] for r in rows])
cut = np.percentile(tex, 50)
summ = {}
for cls, sel in (('all', rows), ('flatter half', [r for r in rows if r['tex'] < cut]),
                 ('richer half', [r for r in rows if r['tex'] >= cut])):
    e = dict(n=len(sel), level=float(np.median([r['lev'] for r in sel])))
    for lo, hi in S.BANDS:
        b = '%.2f' % lo
        vs = np.array([r['single' + b] for r in sel])
        e['single' + b] = float(np.median(vs))
        for k in ('pf-off', 'ho-off', 'he-off'):
            add = np.array([r[k + b] for r in sel]) - vs / 14
            e['P_' + k + b] = float(np.median(add))
            e['Neff_' + k + b] = float(np.median(vs) / max(np.median(add), 1e-30))
    summ[cls] = e
    print(cls, json.dumps({k: (round(v, 3) if 'Neff' in k else v) for k, v in e.items() if 'Neff' in k or k in (
        'n', 'level')}), flush=True)
with open(out, 'w') as f:
    json.dump(dict(fits=fits, summary=summ, rows=rows), f)
