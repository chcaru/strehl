"""Lane qf-huekeep: whole-frame audit of two decoded full-size HDR exports, off against on (P1, P3,
P4, P5), with the masks of a dump of the same master and recipe.

usage: python audit.py <tag> <off.avif> <on.avif> <dump name> [<prod arm index, default 6>]
Writes tables/<tag>-audit.txt (stdout) and heat/<tag>-heat.png (mean dE ITP per 32 px block,
scaled 0..8).
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from decode import codes_of  # noqa: E402
from hk import Y709, Y2020, de_itp, itp, load, pc, pq, pq_inv, sat, turn, uv709, uv2020  # noqa: E402

tag, f_off, f_on, dname = sys.argv[1:5]
prod = int(sys.argv[5]) if len(sys.argv) > 5 else 6
idx, pre, light, flg, meta = load(dname)
W, H = meta['width'], meta['height']
peak = meta['peak']


def light_and_codes(path):
    """An HDR AVIF (decoded: codes and light) or a dump's whole-frame .f32 (uncoded light; codes
    are the light's PQ code, unrounded, for the same tests)."""
    if path.endswith('.f32'):
        L = np.fromfile(path, dtype=np.float32).reshape(H, W, 3)
        return L, (pq(L.astype(np.float64)) * 1023).astype(np.float32)
    c = codes_of(path)
    return pq_inv(c.astype(np.float32) / 1023).astype(np.float32), c


Loff, c_off = light_and_codes(f_off)
Lon, c_on = light_and_codes(f_on)
assert c_off.shape == (H, W, 3) and c_on.shape == (H, W, 3), (c_off.shape, W, H)
print(f'{tag}: off {f_off}\n  on {f_on}\n  dump {dname} ({W}x{H}, peak {peak})')
lin = np.int64(idx & 0x7FFFFFFF)
above = (idx & 0x80000000) != 0
ys, xs = lin // W, lin % W

# P4: the peak.
peak_code = pq(np.array([peak]))[0] * 1023
print(f'P4 peak: largest code off {c_off.max()} on {c_on.max()}; the peak ({peak} nits) is code '
      f'{peak_code:.1f}; uncoded light max today {light[0].max():.3f} prod {light[prod].max():.3f} nits')
d = light[prod] - light[0]
print(f'P4 rise of a Rec.2020 channel, prod - today (uncoded, dumped pixels): max {d.max():.3f} nits; '
      f'pixels with a rise over 1 nit {100 * np.mean(d.max(1) > 1):.4f} % of above-white '
      f'{100 * np.mean(d[above].max(1) > 1):.3f} %; rise over 5 % of today {100 * np.mean((d > 0.05 * np.maximum(light[0], 1e-3)).any(1)[above]):.3f} % of above-white')
for k, lab in ((0, 'R'), (1, 'G'), (2, 'B')):
    r = d[:, k]
    i = np.argmax(r)
    print(f'   channel {lab}: largest rise {r[i]:.3f} nits at today {light[0][i].round(2)} -> {light[prod][i].round(2)} (pre {pre[i].round(3)})')
g0, gp = (flg >> 0) & 1, (flg >> prod) & 1
print(f'P4 gamut map acted on above-white pixels: today {g0[above].sum()} prod {gp[above].sum()} '
      f'(prod only {np.sum((gp == 1) & (g0 == 0) & above)}, today only {np.sum((gp == 0) & (g0 == 1) & above)})')

# P1 on the decoded export.
y = pre @ Y709
cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
up = uv709(pre)
for lab, m in (('P1 cores Y>=2', cyan & (y >= 2)), ('glints Y 1..2', cyan & (y >= 1) & (y < 2)),
               ('in-gamut highlights Y>=1', (pre.min(1) >= 0) & (y >= 1))):
    m = m & (sat(up) > 0.005)
    if m.sum() < 10:
        print(f'{lab}: n={m.sum()}')
        continue
    cells = []
    for nm, c in (('off', c_off), ('on', c_on)):
        L = (Loff if nm == 'off' else Lon)[ys[m], xs[m]].astype(np.float64)
        t = turn(uv2020(L), up[m])
        s = sat(uv2020(L)) / sat(up[m])
        cells.append(f'{nm} |turn| p50 {np.median(np.abs(t)):.2f} signed {np.median(t):+.2f} sat {np.median(s):.3f}')
    print(f'{lab} in the files, n={m.sum()}: ' + ' | '.join(cells))

# Whole-frame change.
mask_above = np.zeros((H, W), bool)
mask_above[ys[above], xs[above]] = True
mw = np.zeros((H, W), bool)
sel = above & (pre.max(1) <= 1.5)
mw[ys[sel], xs[sel]] = True
mg = np.zeros((H, W), bool)
sel = ((g0 | gp) == 1) & above
mg[ys[sel], xs[sel]] = True
dE = np.zeros((H, W), np.float32)
for r0 in range(0, H, 512):
    a = itp(Loff[r0:r0 + 512].reshape(-1, 3).astype(np.float64))
    b = itp(Lon[r0:r0 + 512].reshape(-1, 3).astype(np.float64))
    dE[r0:r0 + 512] = de_itp(a, b).reshape(-1, W)
dcode = np.abs(c_on.astype(np.float32) - c_off.astype(np.float32)).max(2)
print(f'change: above-white pixels {mask_above.mean() * 100:.3f} % of the frame; dE ITP inside p50/p95/p99 '
      f'{pc(dE[mask_above], (50, 95, 99))}, outside (codec floor) p95/p99 {pc(dE[~mask_above], (95, 99))}; '
      f'largest code change inside {dcode[mask_above].max()} outside {dcode[~mask_above].max()}')
moved = dE > 1.0
print(f'moved (dE ITP > 1): inside {100 * moved[mask_above].mean():.2f} % of above-white, outside '
      f'{100 * moved[~mask_above].mean():.4f} % of the rest')

# P5 (a): hue steps between neighbours.
Yoff = (Loff @ Y2020.astype(np.float32))
Yon = (Lon @ Y2020.astype(np.float32))


def hue_steps(L, Y, near):
    c = uv2020(L.reshape(-1, 3).astype(np.float64)).reshape(H, W, 2)
    h = np.degrees(np.arctan2(c[..., 1], c[..., 0]))
    s = np.hypot(c[..., 0], c[..., 1])
    out = []
    for ax in (0, 1):
        a = [slice(None)] * 2
        b = [slice(None)] * 2
        a[ax] = slice(0, -1)
        b[ax] = slice(1, None)
        a, b = tuple(a), tuple(b)
        pair = (near[a] | near[b]) & (Y[a] > 20) & (Y[b] > 20) & (s[a] > 0.01) & (s[b] > 0.01)
        dh = np.abs((h[a] - h[b] + 180) % 360 - 180)
        out.append((pair.sum(), (pair & (dh > 10)).sum()))
    n = sum(o[0] for o in out)
    k = sum(o[1] for o in out)
    return n, k


for lab, near in (('white boundary (max pre 1..1.5)', mw), ('gamut boundary (hdr_gamut acted)', mg),
                  ('all above white', mask_above)):
    near = ndimage.binary_dilation(near)
    n0, k0 = hue_steps(Loff, Yoff, near)
    n1, k1 = hue_steps(Lon, Yon, near)
    r0 = k0 / max(n0, 1)
    r1 = k1 / max(n1, 1)
    print(f'P5a hue steps > 10 deg, {lab}: off {k0}/{n0} = {100 * r0:.3f} %, on {k1}/{n1} = {100 * r1:.3f} %; '
          f'ratio {r1 / max(r0, 1e-12):.3f} (line: 1.10 or less)')

# P5 (b): Laplacian of PQ intensity over moved pixels.
Ioff = np.zeros((H, W), np.float32)
Ion = np.zeros((H, W), np.float32)
for r0 in range(0, H, 512):
    Ioff[r0:r0 + 512] = itp(Loff[r0:r0 + 512].reshape(-1, 3).astype(np.float64))[:, 0].reshape(-1, W)
    Ion[r0:r0 + 512] = itp(Lon[r0:r0 + 512].reshape(-1, 3).astype(np.float64))[:, 0].reshape(-1, W)
lap_off = ndimage.laplace(Ioff)
lap_on = ndimage.laplace(Ion)
for lab, m in (('moved', moved), ('white boundary moved', moved & ndimage.binary_dilation(mw))):
    if m.sum() == 0:
        print(f'P5b {lab}: none')
        continue
    a = np.sqrt(np.mean(lap_off[m] ** 2))
    b = np.sqrt(np.mean(lap_on[m] ** 2))
    print(f'P5b Laplacian rms of PQ I over {lab} ({m.sum()} px): off {a:.5f} on {b:.5f} ratio {b / a:.3f} '
          f'(line: 1.05 or less)')

# P5 (c): clipped colour.
lit_off = Yoff > 1.0
lit_on = Yon > 1.0
for lab, c, lit in (('off', c_off, lit_off), ('on', c_on, lit_on)):
    zero = ((c <= 0).any(2) & lit).sum()
    top = (c >= np.floor(peak_code)).any(2).sum()
    print(f'P5c {lab}: lit pixels (over 1 nit) with a channel at code 0: {zero}; pixels with a channel at the '
          f'peak code: {top}')
u0 = (light[0] == 0).any(1) & ((light[0] @ Y2020) > 1)
u1 = (light[prod] == 0).any(1) & ((light[prod] @ Y2020) > 1)
t0 = (light[0] >= 0.9999 * peak).any(1)
t1 = (light[prod] >= 0.9999 * peak).any(1)
print(f'P5c uncoded, dumped pixels: a channel at 0 while lit today {u0.sum()} prod {u1.sum()}; '
      f'a channel at the peak today {t0.sum()} prod {t1.sum()}')

# P3: ground.
black_off = (c_off <= 0).all(2)
black_on = (c_on <= 0).all(2)
dist = ndimage.distance_transform_edt(black_off)
open_ground = black_off & (dist > 16)
print(f'P3 ground: open ground (black off, > 16 px from lit) {open_ground.sum()} px; not black on: '
      f'{(open_ground & ~black_on).sum()}; black pixels off {black_off.sum()} on {black_on.sum()}; '
      f'corner 64 px blocks mean code off/on '
      f'{[int(c_off[s].mean()) for s in ((slice(0, 64), slice(0, 64)), (slice(-64, None), slice(-64, None)))]} '
      f'{[int(c_on[s].mean()) for s in ((slice(0, 64), slice(0, 64)), (slice(-64, None), slice(-64, None)))]}')

# Tiles.
T = 256
tiles = []
for ty in range(0, H - T + 1, T):
    for tx in range(0, W - T + 1, T):
        tiles.append((float(dE[ty:ty + T, tx:tx + T].mean()), tx, ty,
                      float(np.percentile(dE[ty:ty + T, tx:tx + T], 99))))
tiles.sort(reverse=True)
print('tiles with the most change (mean dE ITP, x, y, p99):')
for t in tiles[:10]:
    print(f'   {t[0]:.3f} at ({t[1]}, {t[2]}), p99 {t[3]:.2f}')
B = 32
hb = dE[:H // B * B, :W // B * B].reshape(H // B, B, W // B, B).mean(axis=(1, 3))
img = np.clip(hb / 8.0 * 255, 0, 255).astype(np.uint8)
import os
os.makedirs('C:/strehl-scratch/impl/qf-huekeep/heat', exist_ok=True)
Image.fromarray(img).save(f'C:/strehl-scratch/impl/qf-huekeep/heat/{tag}-heat.png')
print(f'heat map heat/{tag}-heat.png ({img.shape[1]}x{img.shape[0]}, 32 px blocks, white = mean dE ITP 8)')
