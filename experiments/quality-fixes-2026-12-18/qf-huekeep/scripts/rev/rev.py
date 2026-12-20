"""Review qf-review-huekeep: my own whole-frame measures of the hue shoulder.

usage: python rev.py <pic> <dump prefix> <off.avif> <on.avif> [<hue.avif>]
(Lane qf-huekeep round 2 copy: 'on' is hue-light, the third file is hue; the dump is an r2-* dump,
whose arm 6 is the product's hue-light.)
The dump gives the above-white mask and `pre` (the developed colour before the HDR curve, BT.709,
white 1) for above-white pixels and every 32nd other; the decoded files give what the viewer gets.
Hue in three spaces: Oklab and u'v' (both scale-free) and ICtCp (absolute, PQ).
"""
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts/rev')
import col  # noqa: E402

pic, prefix, f_off, f_on = sys.argv[1:5]
f_lum = sys.argv[5] if len(sys.argv) > 5 else None
idx, rec, flg, meta = col.load_dump(prefix)
W, H, white, peak = meta['width'], meta['height'], meta['white'], meta['peak']
lin = (idx & 0x7FFFFFFF).astype(np.int64)
above = (idx & 0x80000000) != 0
pre709 = rec[:, 0:3].astype(np.float64)
un = {k: rec[:, 3 + 3 * a:6 + 3 * a].astype(np.float64) for k, a in (('today', 0), ('hue', 2), ('light', 6))}
pre = pre709 @ col.M709_2020.T * white  # scene light: no curve, no peak (nits, Rec.2020)
ys, xs = lin // W, lin % W
print(f'== {pic}: {W}x{H}, white {white}, peak {peak}; above-white {above.sum()} '
      f'({100 * above.mean() * len(idx) / (W * H):.3f} % of frame)')

codes = {'off': col.decode(f_off), 'on': col.decode(f_on)}
if f_lum:
    codes['hue'] = col.decode(f_lum)
for k, c in codes.items():
    assert c.shape == (H, W, 3), (k, c.shape)


def light(arm, sel_y, sel_x):
    return col.pq_eotf(codes[arm][sel_y, sel_x].astype(np.float64) / 1023)


A = above
Lab = {a: light(a, ys[A], xs[A]) for a in codes}
P = pre[A]
p709 = pre709[A]
Ypre = p709 @ col.Y709
mx = p709.max(1)

# ---- Controls -------------------------------------------------------------------------------
print('\n-- controls')
U = (~above)
Lu_off = light('off', ys[U], xs[U])
Lu_on = light('on', ys[U], xs[U])
lit = (Lu_off @ col.Y2020) > 20
for s in ('oklab', 'ictcp', 'uv'):
    h0, c0 = col.hue_of(s, Lu_off[lit])
    h1, c1 = col.hue_of(s, Lu_on[lit])
    ok = c0 > np.percentile(c0, 25)
    print(f'under white, lit over 20 nits (n={ok.sum()}), on vs off decoded, |turn| {s}: '
          f'p50 {np.median(np.abs(col.dh(h1, h0)[ok])):.3f} p99 {np.percentile(np.abs(col.dh(h1, h0)[ok]), 99):.3f}; '
          f'codes differ on {100 * np.mean((codes["on"][ys[U], xs[U]] != codes["off"][ys[U], xs[U]]).any(1)):.2f} % of these')
# uncoded under-white: zero by construction (dump arms equal under white?)
uu = (~above)
d = np.abs(un['light'][uu] - un['today'][uu]).max()
print(f'under white, uncoded hue-light vs today largest difference: {d}')

cyan = (p709[:, 0] < 0) & (p709[:, 1] > 0) & (p709[:, 2] > 0)
core = cyan & (Ypre >= 2)


def inv_oklab709(lab):
    lms_ = lab @ np.linalg.inv(col.OK2).T
    return (lms_ ** 3) @ np.linalg.inv(col.OK1).T


def planted(nits, deg):
    lab = col.oklab2020(nits)
    a = np.radians(deg)
    r = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    lab[:, 1:3] = lab[:, 1:3] @ r.T
    return inv_oklab709(lab) @ col.M709_2020.T


for s in ('oklab', 'ictcp', 'uv'):
    hp, _ = col.hue_of(s, P[core])
    hpl, _ = col.hue_of(s, planted(P[core], 10.0))
    print(f'planted 10-degree Oklab rotation of pre on the cores, read in {s}: p50 {np.median(col.dh(hpl, hp)):.2f}')

# ---- Headline: hue turn of the cores against pre --------------------------------------------
print('\n-- glint hue: cyan cores (pre R<0<G,B; Y709 of pre >= 2), n =', core.sum())


def turns(sel, label):
    for s in ('oklab', 'uv', 'ictcp'):
        hp, cp = col.hue_of(s, P[sel])
        cells = []
        for arm in Lab:
            h, c = col.hue_of(s, Lab[arm][sel])
            t = col.dh(h, hp)
            cells.append(f'{arm} |t| {np.median(np.abs(t)):.2f} (signed {np.median(t):+.2f}) C/Cpre {np.median(c / cp):.2f}')
        for arm in ('today', 'hue', 'light'):
            h, c = col.hue_of(s, un[arm][A][sel])
            cells.append(f'unc-{arm} {np.median(np.abs(col.dh(h, hp))):.2f}')
        print(f'{label} [{s} vs pre at scene light]: ' + ' | '.join(cells))
    # ICtCp against pre scaled to the arm's own luminance (the same light).
    cells = []
    for arm in Lab:
        L = Lab[arm][sel]
        k = (L @ col.Y2020) / np.maximum(P[sel] @ col.Y2020, 1e-9)
        hp, _ = col.hue_of('ictcp', P[sel] * k[:, None])
        h, _ = col.hue_of('ictcp', L)
        cells.append(f'{arm} {np.median(np.abs(col.dh(h, hp))):.2f}')
    print(f'{label} [ictcp vs pre at the arm\'s luminance]: ' + ' | '.join(cells))


if core.sum() > 50:
    turns(core, 'cores')
gl = cyan & (Ypre >= 1) & (Ypre < 2)
if gl.sum() > 50:
    turns(gl, 'glints Y1-2')
okp = col.oklab2020(P)
cpre = np.hypot(okp[:, 1], okp[:, 2]) / np.maximum(np.abs(okp[:, 0]), 1e-9)
colour = cpre > 0.08
turns(colour, 'all coloured above-white (Oklab C/L of pre > 0.08), n=%d' % colour.sum())
ingam = (p709.min(1) >= 0) & (Ypre >= 1) & colour
if ingam.sum() > 50:
    turns(ingam, 'in-sRGB coloured, Y>=1, n=%d' % ingam.sum())

# ---- The rim reference ----------------------------------------------------------------------
print('\n-- rim reference (pixels 3 to 8 px outside each above-white blob, under white, lit)')
mask = np.zeros((H, W), bool)
mask[ys[A], xs[A]] = True
lab_img, n = ndimage.label(mask)
d2 = ndimage.binary_dilation(mask, iterations=2)
d8 = ndimage.binary_dilation(mask, iterations=8)
ring = d8 & ~d2
del d2, d8
near = ndimage.maximum_filter(lab_img, size=17)
ry, rx = np.nonzero(ring)
rl = near[ry, rx]
Lr = (light('off', ry, rx) + light('on', ry, rx)) / 2
ok = (Lr @ col.Y2020 > 20) & (rl > 0)
ry, rx, rl, Lr = ry[ok], rx[ok], rl[ok], Lr[ok]
blob = lab_img[ys[A], xs[A]]
del near
for s in ('oklab', 'uv', 'ictcp'):
    hr, cr = col.hue_of(s, Lr)
    # Circular median per blob: mean of unit vectors weighted by chroma.
    cx = np.bincount(rl, weights=np.cos(np.radians(hr)), minlength=n + 1)
    cy = np.bincount(rl, weights=np.sin(np.radians(hr)), minlength=n + 1)
    cnt = np.bincount(rl, minlength=n + 1)
    ref = np.degrees(np.arctan2(cy, cx))
    R = np.hypot(cx, cy) / np.maximum(cnt, 1)  # concentration of the rim hue
    for sel, label in ((core, 'cores'), (colour, 'coloured above-white')):
        b = blob[sel]
        good = (cnt[b] >= 20) & (R[b] > 0.8)
        hp, _ = col.hue_of(s, P[sel][good])
        cells = [f'pre {np.median(np.abs(col.dh(hp, ref[b][good]))):.2f} (signed {np.median(col.dh(hp, ref[b][good])):+.2f})']
        for arm in Lab:
            h, _ = col.hue_of(s, Lab[arm][sel][good])
            t = col.dh(h, ref[b][good])
            cells.append(f'{arm} {np.median(np.abs(t)):.2f} (signed {np.median(t):+.2f})')
        print(f'{label} vs rim [{s}], n={good.sum()} of {sel.sum()} with a coherent rim: |turn| ' + ' | '.join(cells))

# ---- Hue against brightness through white (a jump or contour?) --------------------------------
print('\n-- median Oklab turn against pre by log2 of pre\'s largest channel (coloured, sampled under white)')
allpre = pre709
allmx = allpre.max(1)
okall = col.oklab709(allpre)
callpre = np.hypot(okall[:, 1], okall[:, 2]) / np.maximum(np.abs(okall[:, 0]), 1e-9)
colall = (callpre > 0.08) & (allmx > 0.35)
cy_all, cx_all = ys[colall], xs[colall]
Lall = {a: light(a, cy_all, cx_all) for a in ('off', 'on')}
Pall = allpre[colall] @ col.M709_2020.T * white
hp, _ = col.hue_of('oklab', Pall)
lm = np.log2(np.maximum(allmx[colall], 1e-9))
edges = np.array([-1.5, -1, -0.5, -0.25, -0.1, 0, 0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5])
print('bin log2(m)      n     off turn    on turn   on/off Y')
for lo, hi in zip(edges[:-1], edges[1:]):
    s_ = (lm >= lo) & (lm < hi)
    if s_.sum() < 30:
        continue
    t0 = col.dh(col.hue_of('oklab', Lall['off'][s_])[0], hp[s_])
    t1 = col.dh(col.hue_of('oklab', Lall['on'][s_])[0], hp[s_])
    yr = (Lall['on'][s_] @ col.Y2020) / np.maximum(Lall['off'][s_] @ col.Y2020, 1e-9)
    print(f'[{lo:+.2f},{hi:+.2f}) {s_.sum():8d}  {np.median(t0):+8.2f}  {np.median(t1):+8.2f}  {np.median(yr):8.3f}')

# ---- Costs ----------------------------------------------------------------------------------
print('\n-- costs')
for arm in [a for a in Lab if a != 'off']:
    yr = (Lab[arm] @ col.Y2020) / np.maximum(Lab['off'] @ col.Y2020, 1e-9)
    yu = (un['light' if arm == 'on' else 'hue'][A] @ col.Y2020) / np.maximum(un['today'][A] @ col.Y2020, 1e-9)
    print(f'light {arm}/off, above-white decoded p5/p50/p95: {col.pc(yr)}; coloured {col.pc(yr[colour])}; '
          f'cores {col.pc(yr[core]) if core.sum() else "n/a"}; uncoded {col.pc(yu)}; '
          f'share dimmer than 0.8: {100 * np.mean(yr < 0.8):.1f} %; stops p5 {np.log2(np.percentile(yr, 5)):+.2f}; '
          f'over 1.25 times: all {np.sum(yr > 1.25)}, cores {np.sum(yr[core] > 1.25) if core.sum() else 0}; '
          f'cores p99 {np.percentile(yr[core], 99) if core.sum() else 0:.2f}')
    ii0, _ = col.ictcp(Lab['off'])[:, 0], None
    ii1 = col.ictcp(Lab[arm])[:, 0]
    print(f'   ICtCp I change {arm}-off (x720 ~ JND units): p5/p50/p95 {col.pc(720 * (ii1 - ii0))}')
pk = int(np.ceil(col.pq_oetf(np.array([peak]))[0] * 1023 - 0.5))
for arm in codes:
    c = codes[arm]
    atpk = (c >= pk).any(2).sum()
    print(f'pixels with a channel at or over the peak code {pk}: {arm} {atpk}')
# Whitening: Oklab chroma against pre's at the same hue, coloured above-white and cores.
for sel, label in ((core, 'cores'), (colour, 'coloured above-white')):
    if sel.sum() == 0:
        continue
    _, cp = col.hue_of('oklab', P[sel])
    lp = col.oklab2020(P[sel])[:, 0]
    cells = []
    for arm in Lab:
        ok_ = col.oklab2020(Lab[arm][sel])
        rc = (np.hypot(ok_[:, 1], ok_[:, 2]) / np.maximum(ok_[:, 0], 1e-9)) / np.maximum(cp / np.maximum(lp, 1e-9), 1e-9)
        cells.append(f'{arm}: whitened (C/L under half of pre) {100 * np.mean(rc < 0.5):.1f} %, C/L ratio p50 {np.median(rc):.2f}')
    print(f'{label}: ' + ' | '.join(cells))

# Hue grain: neighbour pairs, both above white, both coloured.
print('\n-- hue steps between neighbours (both above white, both coloured), share over 10 degrees, Oklab')
pos = np.full((H, W), -1, np.int64)
ai = np.nonzero(A)[0]
pos[ys[A], xs[A]] = np.arange(ai.size)
hues = {'pre': col.hue_of('oklab', P)[0]}
for arm in Lab:
    hues[arm] = col.hue_of('oklab', Lab[arm])[0]
for arm in ('today', 'hue', 'light'):
    hues['unc-' + arm] = col.hue_of('oklab', un[arm][A])[0]
cl = colour
for dist in (1, 2):
    pa, pb = [], []
    for dy, dx in ((0, dist), (dist, 0)):
        a = pos[:H - dy, :W - dx]
        b = pos[dy:, dx:]
        m = (a >= 0) & (b >= 0)
        pa.append(a[m]); pb.append(b[m])
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    m = cl[pa] & cl[pb]
    wb = (mx[pa] < 2) | (mx[pb] < 2)
    for sub, lab_ in ((m, 'all'), (m & wb, 'first stop (a pixel under 2x white)'), (m & ~wb, 'both over 2x white')):
        cells = [f'{k} {100 * np.mean(np.abs(col.dh(v[pa[sub]], v[pb[sub]])) > 10):.2f}' for k, v in hues.items()]
        print(f'distance {dist}, {lab_} (n={sub.sum()}): ' + ' | '.join(cells))
del pos

# Ground.
for arm in codes:
    z = (codes[arm] == 0).all(2)
    print(f'pixels exactly black (codes 0,0,0): {arm} {z.sum()}')
zoff = (codes['off'] == 0).all(2)
for arm in [a for a in codes if a != 'off']:
    zon = (codes[arm] == 0).all(2)
    far = ~ndimage.binary_dilation(~zoff, iterations=16)
    print(f'{arm}: black off and not black on {np.sum(zoff & ~zon)}, of which open ground (over 16 px from '
          f'non-black) {np.sum(far & ~zon)} of {far.sum()}')
