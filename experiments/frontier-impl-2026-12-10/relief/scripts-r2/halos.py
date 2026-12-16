"""Review of lane relief, point 4: halos, rings and reversals.

1. Glints: the brightest 0.05 % of the subject, grouped; for the 300 brightest groups, the median change (stops,
   Relief over today, display light) in rings round the group (0-2, 2-4, 4-8, 8-16, 16-32, 32-64 px from it). A
   dark ring shows as the 2-8 px rings falling below both the core and the 16-32 px ring.
2. Reversals: neighbouring pixel pairs (horizontal and vertical) whose order of light today differs by over a
   quarter stop and is reversed with Relief by over 0.05 stop.
3. The silhouette: median change by distance inside the subject from the outer ground (1 to 40 px), and the
   contrast across the outline (light 1-2 px inside over 6-10 px inside), today and with Relief.

  python halos.py <tag>
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import rr

tag = sys.argv[1]
sz = rr.sizes(tag)
W, H = sz['full']
off16 = np.asarray(rr.u16(tag, 'sdr-full-0.00.u16', (W, H)))
L0 = rr.light16(off16)
del off16
matte = L0 > 1e-3
res = {'tag': tag}
thr = np.quantile(L0[matte][::5], 0.9995)
core = matte & (L0 >= thr)
lab, nlab = ndi.label(ndi.binary_dilation(core, iterations=1))
peaks = ndi.maximum(L0, lab, index=np.arange(1, nlab + 1))
keep = np.argsort(peaks)[::-1][:300] + 1
# Outer ground: the non-subject component(s) touching the border; holes in the body are not ground.
glab, _ = ndi.label(~matte)
border = np.unique(np.concatenate([glab[0], glab[-1], glab[:, 0], glab[:, -1]]))
outer = np.isin(glab, border[border > 0])
del glab
din = ndi.distance_transform_edt(~outer).astype(np.float32)   # inside distance from the outer ground
rings = [(0, 2), (2, 4), (4, 8), (8, 16), (16, 32), (32, 64)]
for s in ('1.00', '1.25'):
    L1 = rr.light16(rr.u16(tag, f'sdr-full-{s}.u16', (W, H)))
    ch = np.log2(np.maximum(L1, 1e-6) / np.maximum(L0, 1e-6))
    # Ring statistics per glint group, in a window round it.
    objs = ndi.find_objects(lab)
    out = []
    for k in keep:
        sl = objs[k - 1]
        y0, y1 = max(0, sl[0].start - 70), min(H, sl[0].stop + 70)
        x0, x1 = max(0, sl[1].start - 70), min(W, sl[1].stop + 70)
        g = lab[y0:y1, x0:x1] == k
        d = ndi.distance_transform_edt(~g)
        sub = matte[y0:y1, x0:x1]
        c = ch[y0:y1, x0:x1]
        prof = []
        for a, b in rings:
            sel = sub & (d >= a) & (d < b) if a > 0 else g
            prof.append(float(np.median(c[sel])) if sel.sum() > 3 else None)
        dip = None
        if None not in prof[:5]:
            dip = min(prof[1], prof[2]) - max(prof[0], prof[4])
        out.append({'x': int((x0 + x1) // 2), 'y': int((y0 + y1) // 2), 'peak_light': float(peaks[k - 1]),
                    'surround_light_16_32': float(np.median(L0[y0:y1, x0:x1][sub & (d >= 16) & (d < 32)]))
                    if (sub & (d >= 16) & (d < 32)).any() else None,
                    'rings': prof, 'dip': dip})
    dips = [o for o in out if o['dip'] is not None]
    dips.sort(key=lambda o: o['dip'])
    res[f'glints_{s}'] = {'groups': len(out), 'median_rings': [float(np.median([o['rings'][i] for o in out
                                                                                   if o['rings'][i] is not None]))
                                                                for i in range(len(rings))],
                          'worst_dips': dips[:6],
                          'dip_under_minus_0.1': int(sum(o['dip'] < -0.1 for o in dips)),
                          'dip_under_minus_0.2': int(sum(o['dip'] < -0.2 for o in dips))}
    # Reversals.
    lg0 = np.log2(np.maximum(L0, 1e-6))
    lg1 = np.log2(np.maximum(L1, 1e-6))
    rev = 0
    pairs = 0
    rev_at = []
    for ax in (0, 1):
        d0 = np.diff(lg0, axis=ax)
        d1 = np.diff(lg1, axis=ax)
        both = matte[1:, :] & matte[:-1, :] if ax == 0 else matte[:, 1:] & matte[:, :-1]
        big = both & (np.abs(d0) > 0.25)
        r = big & (np.sign(d1) != np.sign(d0)) & (np.abs(d1) > 0.05)
        rev += int(r.sum())
        pairs += int(big.sum())
        if r.any():
            rev_at += np.argwhere(r)[:5].tolist()
    res[f'reversals_{s}'] = {'pairs_over_quarter_stop': pairs, 'reversed': rev, 'first': rev_at[:10]}
    # Silhouette profile.
    prof = []
    for a in list(range(1, 13)) + [16, 20, 30, 40]:
        sel = matte & (din >= a) & (din < a + 1)
        if sel.sum() > 100:
            prof.append([a, int(sel.sum()), round(float(np.median(L0[sel])), 5), round(float(np.median(ch[sel])), 3)])
    res[f'silhouette_{s}'] = prof
    near = matte & (din >= 1) & (din < 3)
    mid = matte & (din >= 6) & (din < 10)
    res[f'outline_contrast_{s}'] = {
        'today_log2_inner_over_rim': round(float(np.median(lg0[mid]) - np.median(lg0[near])), 3),
        'relief_log2_inner_over_rim': round(float(np.median(lg1[mid]) - np.median(lg1[near])), 3)}
    del L1, ch, lg1
print(json.dumps(res, indent=1, default=str))
(rr.RES / f'halos-{tag}.json').write_text(json.dumps(res, indent=1, default=str))
