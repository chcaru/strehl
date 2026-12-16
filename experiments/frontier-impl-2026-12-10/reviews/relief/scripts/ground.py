"""Review of lane relief, point 2: the ground, at full size and at the Web size, SDR and HDR (before any codec).

A Web pixel is "ground by footprint" when no subject pixel (today's light over 1e-3 at full size) lies in the
full-size box it covers, grown by 1 px. That is stricter than the lane's rule (no subject within 18 px of its
centre), which excludes the whole band where resize and sharpening spill light onto the ground.

  python ground.py <tag>
Controls first: the metric on off against off (must be 0) and on off against off with +1 code planted on a
ground patch (must count the patch).
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import rr

tag = sys.argv[1]
sz = rr.sizes(tag)
W, H = sz['full']
WW, WH = sz['web']
strengths = [s for s in ('1.00', '1.25') if (rr.M / tag / f'sdr-full-{s}.u16').exists()]
res = {'tag': tag, 'full': [W, H], 'web': [WW, WH]}

off16 = np.asarray(rr.u16(tag, 'sdr-full-0.00.u16', (W, H)))
L0 = rr.light16(off16)
matte = L0 > 1e-3
outside = L0 < 0.9e-3            # surely outside the product's matte (16-bit rounding margin)
zero0 = (rr.to8(off16) == 0).all(-1)
res['subject_px'] = int(matte.sum())
res['code0_px_today'] = int(zero0.sum())
dist = ndi.distance_transform_edt(~matte).astype(np.float32)   # full px to the nearest subject pixel


def lit_full(a16):
    on8 = rr.to8(a16)
    lit = zero0 & (on8 > 0).any(-1)
    return lit, on8


# Control at full size: off against off, and a +1 code patch on the ground far from the subject.
far = np.argwhere(dist > 200)
cy, cx = far[len(far) // 2]
planted = off16.copy()
planted[cy:cy + 50, cx:cx + 50] = np.minimum(planted[cy:cy + 50, cx:cx + 50].astype(np.uint32) + 257, 65535)
res['control_full'] = {'off_vs_off_lit': int(lit_full(off16)[0].sum()),
                       'planted_patch_px': 2500, 'planted_patch_code0_today': int(zero0[cy:cy + 50, cx:cx + 50].sum()),
                       'planted_lit_counted': int(lit_full(planted)[0].sum()), 'patch_at': [int(cx), int(cy)]}
del planted

for s in strengths:
    a16 = np.asarray(rr.u16(tag, f'sdr-full-{s}.u16', (W, H)))
    lit, on8 = lit_full(a16)
    changed = (a16 != off16).any(-1)
    r = {'code0_today_lit': int(lit.sum()),
         'code0_today_lit_max_distance_px': float(dist[lit].max()) if lit.any() else 0.0,
         'code0_today_lit_outside_matte': int((lit & ~matte).sum()),
         'changed_outside_matte_margin': int((changed & outside).sum()),
         'changed_near_threshold': int((changed & ~outside & ~matte).sum()),
         'code0_px_on': int((on8 == 0).all(-1).sum())}
    res[f'full_sdr_{s}'] = r
    del a16, on8, lit, changed

# HDR at full size (written for some photographs only).
if (rr.M / tag / 'hdr-full-0.00.f32').exists():
    h0 = np.asarray(rr.f32(tag, 'hdr-full-0.00.f32', (W, H)))
    hz0 = (h0 == 0).all(-1)
    res['hdr_full_zero_today'] = int(hz0.sum())
    for s in strengths:
        p = rr.M / tag / f'hdr-full-{s}.f32'
        if not p.exists():
            continue
        h1 = np.asarray(rr.f32(tag, f'hdr-full-{s}.f32', (W, H)))
        lit = hz0 & (h1 > 0).any(-1)
        changed = (h1 != h0).any(-1)
        res[f'full_hdr_{s}'] = {'zero_today_lit': int(lit.sum()),
                                'zero_today_lit_in_matte': int((lit & matte).sum()),
                                'zero_today_lit_max_distance_px': float(dist[lit].max()) if lit.any() else 0.0,
                                'zero_today_lit_max_nits': float(h1[lit].max()) if lit.any() else 0.0,
                                'changed_outside_matte_margin': int((changed & outside).sum()),
                                'zero_on': int((h1 == 0).all(-1).sum())}
        del h1, lit, changed
    del h0, hz0

# Web size: footprint classes.
scale_x, scale_y = W / WW, H / WH
ii = np.zeros((H + 1, W + 1), np.int64)
ii[1:, 1:] = np.cumsum(np.cumsum(matte, 0, dtype=np.int64), 1)
u = np.arange(WW)
v = np.arange(WH)
x0 = np.clip(np.floor(u * scale_x).astype(int) - 1, 0, W)
x1 = np.clip(np.ceil((u + 1) * scale_x).astype(int) + 1, 0, W)
y0 = np.clip(np.floor(v * scale_y).astype(int) - 1, 0, H)
y1 = np.clip(np.ceil((v + 1) * scale_y).astype(int) + 1, 0, H)
foot = (ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)] - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)])
ground_fp = foot == 0
cyf = np.clip(((v + 0.5) * scale_y).astype(int), 0, H - 1)
cxf = np.clip(((u + 0.5) * scale_x).astype(int), 0, W - 1)
dweb = dist[np.ix_(cyf, cxf)]                  # full px from the Web pixel's centre to the subject
del ii, foot
res['web_ground_by_footprint_px'] = int(ground_fp.sum())
w0 = np.asarray(rr.u16(tag, 'sdr-web-0.00.u16', (WW, WH)))
w08 = rr.to8(w0)
wz0 = (w08 == 0).all(-1)
hw0 = np.asarray(rr.f32(tag, 'hdr-web-0.00.f32', (WW, WH)))
hwz0 = (hw0 == 0).all(-1)
res['web_sdr_code0_today'] = int(wz0.sum())
res['web_hdr_zero_today'] = int(hwz0.sum())
res['web_sdr_code0_today_on_ground_fp'] = int((wz0 & ground_fp).sum())
res['web_ground_fp_lit_today_max_code'] = int(w08[ground_fp].max())

# Control at Web size.
far = np.argwhere(ground_fp & (dweb > 300))
if len(far):
    cy, cx = far[len(far) // 2]
    planted = w0.copy()
    planted[cy:cy + 30, cx:cx + 30] = np.minimum(planted[cy:cy + 30, cx:cx + 30].astype(np.uint32) + 257, 65535)
    p8 = rr.to8(planted)
    res['control_web'] = {'off_vs_off_lit': int((wz0 & (w08 > 0).any(-1)).sum()),
                          'planted_code0_today': int(wz0[cy:cy + 30, cx:cx + 30].sum()),
                          'planted_lit_counted': int((wz0 & (p8 > 0).any(-1)).sum())}

for s in strengths:
    w1 = np.asarray(rr.u16(tag, f'sdr-web-{s}.u16', (WW, WH)))
    w18 = rr.to8(w1)
    lit = wz0 & (w18 > 0).any(-1)
    gl = lit & ground_fp
    changed_ground = ground_fp & (w18 != w08).any(-1)
    hw1 = np.asarray(rr.f32(tag, f'hdr-web-{s}.f32', (WW, WH)))
    hlit = hwz0 & (hw1 > 0).any(-1)
    hgl = hlit & ground_fp
    hchanged_ground = ground_fp & (hw1 != hw0).any(-1)
    d = dweb[gl]
    r = {'sdr_code0_today_lit': int(lit.sum()),
         'sdr_lit_on_ground_fp': int(gl.sum()),
         'sdr_lit_on_ground_fp_max_code': int(w18[gl].max()) if gl.any() else 0,
         'sdr_lit_on_ground_fp_codes_hist': np.bincount(w18[gl].max(-1), minlength=1).tolist()[:40] if gl.any() else [],
         'sdr_lit_on_ground_fp_distance_px_p50_max': [float(np.median(d)), float(d.max())] if gl.any() else [],
         'sdr_ground_fp_changed': int(changed_ground.sum()),
         'sdr_ground_fp_changed_beyond_18px': int((changed_ground & (dweb > 18)).sum()),
         'sdr_ground_fp_max_abs_change_codes': int(np.abs(w18.astype(int) - w08.astype(int))[ground_fp].max()),
         'sdr_ground_fp_changed_up_down': [int((ground_fp & (w18.astype(int) > w08).any(-1)).sum()),
                                           int((ground_fp & (w18.astype(int) < w08).any(-1)).sum())],
         'hdr_zero_today_lit': int(hlit.sum()),
         'hdr_lit_on_ground_fp': int(hgl.sum()),
         'hdr_lit_on_ground_fp_max_nits': float(hw1[hgl].max()) if hgl.any() else 0.0,
         'hdr_ground_fp_changed': int(hchanged_ground.sum()),
         'hdr_ground_fp_changed_beyond_18px': int((hchanged_ground & (dweb > 18)).sum())}
    res[f'web_{s}'] = r
    if gl.any():
        # Where the lit ground clusters: the 200 x 200 Web window holding most of them.
        cnt = ndi.uniform_filter(gl.astype(np.float32), 200, mode='constant')
        cy, cx = np.unravel_index(np.argmax(cnt), cnt.shape)
        r['densest_window_web_xy'] = [int(max(0, cx - 100)), int(max(0, cy - 100))]
    np.save(rr.M / tag / f'web-lit-ground-{s}.npy', np.argwhere(gl))

print(json.dumps(res, indent=1))
(rr.RES / f'ground-{tag}.json').write_text(json.dumps(res, indent=1))
