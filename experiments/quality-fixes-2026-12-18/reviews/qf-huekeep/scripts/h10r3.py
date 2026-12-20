"""Review qf-huekeep round 3: untangle H10 on the decoded product files.

What each count counts, per pixel: over the peak before the map (numpy, hl-cap as built), at the peak
code after decoding (largest channel code >= 769), whitened (Oklab C/L under half of pre's). Then the
question the eye asks in a flip: at the same pixel, is the new form paler than today?

usage: python h10r3.py <dump prefix> <today.avif> <hue-light.avif>
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402
from forms import r2, today as today_f  # noqa: E402

WHITE, PEAK, PEAKCODE = 203.0, 1000.0, 769


def hue_light(v, cap):
    """The capped form as built in 0e4a76139 (k may fall under 1 at the cap); copy of h10.py's."""
    t = today_f(v)
    b = r2(v, 2.0)
    yt, yb = np.maximum(t, 0) @ col.Y709, np.maximum(b, 0) @ col.Y709
    k = np.where((yb > 0) & (yt > yb), yt / np.where(yb > 0, yb, 1), 1.0)
    lb = (b @ col.M709_2020.T * WHITE).max(-1)
    lt = (t @ col.M709_2020.T * WHITE).max(-1)
    kc = np.where(lb > 0, np.maximum(PEAK, lt) / np.where(lb > 0, lb, 1), np.inf)
    return b * np.minimum(k, kc)[..., None]

prefix, f_t, f_n = sys.argv[1:4]
idx, rec, flg, meta = col.load_dump(prefix)
W = meta['width']
A = (idx & 0x80000000) != 0
lin = (idx & 0x7FFFFFFF).astype(np.int64)[A]
ys, xs = lin // W, lin % W
pre = rec[A, 0:3].astype(np.float64)
Y = pre @ col.Y709
cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
core = cyan & (Y >= 2)

Lt_np = today_f(pre) @ col.M709_2020.T * WHITE
Ln_np = hue_light(pre, 'cap') @ col.M709_2020.T * WHITE
ovt = (Lt_np > PEAK * 1.0001).any(1)
ovn = (Ln_np > PEAK * 1.0001).any(1)
capped = (~ovn) & (Ln_np.max(1) >= PEAK * 0.9999)

ct = col.decode(f_t)[ys, xs].astype(np.float64)
cn = col.decode(f_n)[ys, xs].astype(np.float64)
pt, pn = ct.max(1) >= PEAKCODE, cn.max(1) >= PEAKCODE
Lt = col.pq_eotf(ct / 1023)
Ln = col.pq_eotf(cn / 1023)
print(f'above white {A.sum()}, cores {core.sum()}')
print(f'over the peak before the map (numpy): today {ovt.sum()}, capped hue-light {ovn.sum()}; '
      f'capped hue-light held exactly at the peak (not over, not mapped) {capped.sum()}')
print(f'at the peak code decoded: today {pt.sum()}, hue-light {pn.sum()}')
new = pn & ~pt
print(f'  at the peak code in hue-light but not today: {new.sum()}; of these over the peak before the map '
      f'{np.sum(new & ovn)}, held at the cap {np.sum(new & capped)}, other {np.sum(new & ~ovn & ~capped)}')
tt = Lt[new].max(1)
print(f'  there, today\'s largest channel (nits) p5/p50/p95: {col.pc(tt)}; codes below 769 p50 '
      f'{np.median(PEAKCODE - ct[new].max(1)):.0f}')
print(f'  there, light (Y2020) hue-light / today p5/p50/p95: {col.pc((Ln[new] @ col.Y2020) / np.maximum(Lt[new] @ col.Y2020, 1e-9))}')

# whitening: C/L in Oklab, scale-free
def cl(n):
    lab = col.oklab2020(n)
    return np.hypot(lab[:, 1], lab[:, 2]) / np.maximum(lab[:, 0], 1e-9)


Pn = pre @ col.M709_2020.T * WHITE
cp = cl(np.maximum(Pn, 0) + 0)  # pre's own colour with negative light (Oklab cube root is signed)
cp = cl(Pn)
ctl, cnl = cl(Lt), cl(Ln)
wt, wn = core & (ctl < 0.5 * cp), core & (cnl < 0.5 * cp)
print(f'cores whitened (C/L under half of pre\'s): today {100 * wt.mean() / core.mean():.1f} %, hue-light '
      f'{100 * wn.mean() / core.mean():.1f} %')
print(f'  whitened cores over the peak before the map: today {np.sum(wt & ovt)} of {wt.sum()}, hue-light '
      f'{np.sum(wn & ovn)} of {wn.sum()}')
r = cnl[core] / np.maximum(ctl[core], 1e-9)
print(f'cores, hue-light C/L against today\'s at the same pixel p1/p5/p50/p95: '
      f'{col.pc(r, (1, 5, 50, 95))}; paler than today (ratio < 0.95) {np.sum(r < 0.95)}, < 0.8 {np.sum(r < 0.8)}')
sel = wn[core] & ~wt[core]
print(f'  cores whitened only in hue-light ({sel.sum()}): ratio to today p5/p50/p95 {col.pc(r[sel])}')
oc = core & ovt
r2 = cnl[oc] / np.maximum(ctl[oc], 1e-9)
print(f'  cores over the peak in both ({oc.sum()}): ratio p5/p50/p95 {col.pc(r2)}; light ratio p5/p50/p95 '
      f'{col.pc((Ln[oc] @ col.Y2020) / np.maximum(Lt[oc] @ col.Y2020, 1e-9))}')
