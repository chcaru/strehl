"""Lane relief: measure what Relief does on one photograph, from relief-measure's renditions.

  python analyse.py <tag> [ref_x ref_y]

Reads C:/strehl-scratch/impl/relief/m/<tag>/ (strengths 0.00, 1.00, 1.25). Writes results/<tag>.json and the
crop panels (native, 8-bit by rounding the 16-bit sRGB codes; one transform for every panel).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SCR = pathlib.Path('C:/strehl-scratch/impl/relief')
tag = sys.argv[1]
ref = tuple(map(int, sys.argv[2:4])) if len(sys.argv) > 3 else None
M = SCR / 'm' / tag
OUT = SCR / 'results'
OUT.mkdir(exist_ok=True)
PICS = SCR / 'pictures'
PICS.mkdir(exist_ok=True)
rep = {s: json.loads((M / f'report-{s}.json').read_text()) for s in ('0.00', '1.00', '1.25')}
W, H = rep['0.00']['size_full']
WW, WH = rep['0.00']['size_web']
FW, FH = rep['0.00']['size_fit']
VW, VH = rep['0.00']['size_view']


def u16(name, w, h):
    return np.fromfile(M / name, np.uint16).reshape(h, w, 3)


def to8(a):
    return ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)


def lin(a16):
    a = a16.astype(np.float32) / 65535.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)


def light(a16):
    v = lin(a16)
    return (0.2126 * v[..., 0] + 0.7152 * v[..., 1] + 0.0722 * v[..., 2]).astype(np.float32)


res = {'tag': tag, 'reports': {s: rep[s]['report'] for s in rep}, 'overview_reports': {s: rep[s]['overview_report'] for s in rep}}
off16 = u16('sdr-full-0.00.u16', W, H)
off8 = to8(off16)
L0 = light(off16)
matte = L0 > 1e-3
res['subject_px'] = int(matte.sum())
zero0 = (off8 == 0).all(-1)
res['ground'] = {}
lights = {}
eights = {'0.00': off8}
for s in ('1.00', '1.25'):
    a16 = u16(f'sdr-full-{s}.u16', W, H)
    a8 = to8(a16)
    eights[s] = a8
    L = light(a16)
    lights[s] = L
    z = (a8 == 0).all(-1)
    lifted = zero0 & ~z
    outside_changed = (~matte & (a16 != off16).any(-1)).sum()
    res['ground'][f'full-sdr-{s}'] = {
        'code0_off_px': int(zero0.sum()), 'code0_on_px': int(z.sum()),
        'code0_share_off': float(zero0.mean()), 'code0_share_on': float(z.mean()),
        'off_zero_now_lit_px': int(lifted.sum()),
        'pixels_outside_matte_changed_16bit': int(outside_changed),
        'subject_mean_light_off': float(L0[matte].mean()), 'subject_mean_light_on': float(L[matte].mean()),
    }
    del a16
# Web, SDR and HDR (before the codec).
w0 = to8(u16('sdr-web-0.00.u16', WW, WH))
h0 = np.fromfile(M / 'hdr-web-0.00.f32', np.float32).reshape(WH, WW, 3)
z0 = (w0 == 0).all(-1)
hz0 = (h0 == 0).all(-1)
web_light0 = light(u16('sdr-web-0.00.u16', WW, WH))
for s in ('1.00', '1.25'):
    w = to8(u16(f'sdr-web-{s}.u16', WW, WH))
    h = np.fromfile(M / f'hdr-web-{s}.f32', np.float32).reshape(WH, WW, 3)
    z = (w == 0).all(-1)
    hz = (h == 0).all(-1)
    # The band beside the silhouette at Web size: ground pixels (off at code 0) within 4 px of the subject.
    near = ndi.binary_dilation(web_light0 > 1e-3, iterations=4) & z0
    band_off = float(lin(u16('sdr-web-0.00.u16', WW, WH))[near].mean()) if near.any() else 0.0
    band_on = float(lin(u16(f'sdr-web-{s}.u16', WW, WH))[near].mean()) if near.any() else 0.0
    res['ground'][f'web-sdr-{s}'] = {
        'code0_off_px': int(z0.sum()), 'code0_on_px': int(z.sum()),
        'code0_share_off': float(z0.mean()), 'code0_share_on': float(z.mean()),
        'off_zero_now_lit_px': int((z0 & ~z).sum()), 'on_zero_was_lit_px': int((~z0 & z).sum()),
        'band_px': int(near.sum()), 'band_mean_linear_off': band_off, 'band_mean_linear_on': band_on,
        'off_zero_now_lit_max_code': int(w[z0 & ~z].max()) if (z0 & ~z).any() else 0,
    }
    res['ground'][f'web-hdr-{s}'] = {
        'zero_off_px': int(hz0.sum()), 'zero_on_px': int(hz.sum()),
        'off_zero_now_lit_px': int((hz0 & ~hz).sum()),
        'off_zero_now_lit_max_nits': float(h[hz0 & ~hz].max()) if (hz0 & ~hz).any() else 0.0,
        'full_zero_off_px': rep['0.00']['hdr_full_zero_px'], 'full_zero_on_px': rep[s]['hdr_full_zero_px'],
        'full_pq0_off_px': rep['0.00']['hdr_full_pq0_px'], 'full_pq0_on_px': rep[s]['hdr_full_pq0_px'],
    }
# The body's darks: the darkest tenth of the subject by today's light.
q10 = np.percentile(L0[matte], 10)
dark = matte & (L0 <= q10)
res['darks'] = {'today_p10_light': float(q10)}
grey0 = off8.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
hp = lambda g: g - ndi.gaussian_filter(g, 1.0)
noise0 = hp(grey0)
for s in ('1.00', '1.25'):
    ch = np.log2(np.maximum(lights[s], 1e-7) / np.maximum(L0, 1e-7))
    grey = eights[s].astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    noise = hp(grey)
    res['darks'][s] = {
        'dark_change_stops_p10_p50_p90': [float(np.percentile(ch[dark], q)) for q in (10, 50, 90)],
        'subject_change_stops_p5_p50_p95': [float(np.percentile(ch[matte], q)) for q in (5, 50, 95)],
        'brightest_tenth_change_stops_p50': float(np.median(ch[matte & (L0 >= np.percentile(L0[matte], 90))])),
        'dark_fine_noise_rms_codes_off_on': [float(np.sqrt((noise0[dark] ** 2).mean())), float(np.sqrt((noise[dark] ** 2).mean()))],
        'dark_mean_code_off_on': [float(grey0[dark].mean()), float(grey[dark].mean())],
    }
    if s == '1.00':
        ch1, noise1, grey1 = ch, noise, grey
# Tiles of 400 px: worst (dark noise rise) and best (form opened in the mid tones, over half the tile).
q40, q90 = np.percentile(L0[matte], 40), np.percentile(L0[matte], 90)
T = 400
rows = []
for ty in range(0, H - T + 1, T // 2):
    for tx in range(0, W - T + 1, T // 2):
        m = matte[ty:ty + T, tx:tx + T]
        if m.mean() < 0.6:
            continue
        d = dark[ty:ty + T, tx:tx + T]
        n0 = noise0[ty:ty + T, tx:tx + T]
        n1 = noise1[ty:ty + T, tx:tx + T]
        rise = float(np.sqrt((n1[d] ** 2).mean()) - np.sqrt((n0[d] ** 2).mean())) if d.sum() > 2000 else -1
        # form: band-pass contrast of light (2 to 16 px) over subject pixels, on against off
        g0 = np.log2(np.maximum(L0[ty:ty + T, tx:tx + T], 1e-5))
        g1 = np.log2(np.maximum(lights['1.00'][ty:ty + T, tx:tx + T], 1e-5))
        b0 = ndi.gaussian_filter(g0, 2) - ndi.gaussian_filter(g0, 16)
        b1 = ndi.gaussian_filter(g1, 2) - ndi.gaussian_filter(g1, 16)
        # form in the mid tones (today's light between the subject's 40th and 90th percentiles)
        mid = m & (L0[ty:ty + T, tx:tx + T] >= q40) & (L0[ty:ty + T, tx:tx + T] <= q90)
        form = float(b1[mid].std() / max(b0[mid].std(), 1e-6)) if mid.mean() > 0.5 else 0.0
        darkness = float(np.median(ch1[ty:ty + T, tx:tx + T][d])) if d.sum() > 2000 else 0.0
        rows.append((tx, ty, rise, form, darkness, float(m.mean())))
worst = max(rows, key=lambda r: r[2])
best = max(rows, key=lambda r: r[3])
res['tiles'] = {'count': len(rows), 'worst': {'x': worst[0], 'y': worst[1], 'dark_noise_rise_codes': worst[2], 'form_ratio': worst[3], 'dark_lift_stops_p50': worst[4]},
                'best': {'x': best[0], 'y': best[1], 'dark_noise_rise_codes': best[2], 'form_ratio': best[3], 'dark_lift_stops_p50': best[4]}}
# Halos: the silhouette's edge (subject pixels within 4 px of the outer ground; holes inside the body are not
# ground) against 12 to 30 px inside; glint rings.
outer = ~ndi.binary_fill_holes(matte)
dist = ndi.distance_transform_edt(~outer).astype(np.float32)
edge = matte & (dist <= 4)
inner = matte & (dist >= 12) & (dist <= 30)
for s in ('1.00', '1.25'):
    ch = np.log2(np.maximum(lights[s], 1e-7) / np.maximum(L0, 1e-7))
    res.setdefault('halo', {})[s] = {'edge_change_stops_median': float(np.median(ch[edge])),
                                     'inner_change_stops_median': float(np.median(ch[inner])),
                                     'edge_px': int(edge.sum())}
    gl = matte & (L0 >= np.percentile(L0[matte], 99.95))
    if gl.any():
        dg = ndi.distance_transform_edt(~gl)
        ring = matte & (dg >= 2) & (dg <= 8)
        far = matte & (dg >= 16) & (dg <= 32)
        res['halo'][s].update({'glint_ring_2_8_change_median': float(np.median(ch[ring])),
                               'glint_far_16_32_change_median': float(np.median(ch[far])),
                               'glint_core_change_median': float(np.median(ch[gl]))})
# The edge tile: a third or more of it outer ground and of it subject, the most change on its edge pixels.
best_edge, ex, ey = -1.0, 0, 0
for ty in range(0, H - T + 1, T // 2):
    for tx in range(0, W - T + 1, T // 2):
        o = outer[ty:ty + T, tx:tx + T].mean()
        e = edge[ty:ty + T, tx:tx + T]
        if o < 0.33 or matte[ty:ty + T, tx:tx + T].mean() < 0.33 or e.sum() < 200:
            continue
        v = float(np.median(np.abs(ch1[ty:ty + T, tx:tx + T][e])))
        if v > best_edge:
            best_edge, ex, ey = v, tx, ty
res['edge_tile_change_stops_median'] = best_edge
gy, gx = np.unravel_index(np.argmax(np.where(matte, L0, 0)), L0.shape)
gx0, gy0 = int(np.clip(gx - T // 2, 0, W - T)), int(np.clip(gy - T // 2, 0, H - T))
res['places'] = {'edge': [ex, ey], 'glint': [gx0, gy0], 'best': [best[0], best[1]], 'worst': [worst[0], worst[1]]}
if ref:
    res['places']['reference'] = list(ref)


def panel(name, parts, labels):
    h = max(p.shape[0] for p in parts)
    w = sum(p.shape[1] for p in parts) + 6 * (len(parts) - 1)
    canvas = Image.new('RGB', (w, h + 16), (90, 90, 90))
    d = ImageDraw.Draw(canvas)
    x = 0
    for p, lab in zip(parts, labels):
        canvas.paste(Image.fromarray(np.ascontiguousarray(p)), (x, 0))
        d.text((x + 2, h + 2), lab, fill=(255, 255, 0))
        x += p.shape[1] + 6
    path = PICS / f'{name}.png'
    canvas.save(path)
    return str(path.name)


pics = {}
for place, (x, y) in res['places'].items():
    parts = [eights[s][y:y + T, x:x + T] for s in ('0.00', '1.00', '1.25')]
    pics[place] = panel(f'relief-{tag}-full-{place}-x{x}-y{y}-s{T}-today-vs-relief1.00-vs-relief1.25', parts,
                        ['today', 'Relief 1.00', 'Relief 1.25 (max)'])
# Web size, the same places (Web coordinates), 400 px windows of the Web picture where they fit.
scale = W / WW
webs = {s: to8(u16(f'sdr-web-{s}.u16', WW, WH)) for s in ('0.00', '1.00', '1.25')}
for place in ('best', 'worst'):
    x, y = res['places'][place]
    wx = int(np.clip(round((x + T / 2) / scale) - T // 2, 0, WW - T))
    wy = int(np.clip(round((y + T / 2) / scale) - T // 2, 0, WH - T))
    parts = [webs[s][wy:wy + T, wx:wx + T] for s in ('0.00', '1.00')]
    pics[f'web-{place}'] = panel(f'relief-{tag}-web-{place}-x{wx}-y{wy}-s{T}-today-vs-relief1.00', parts,
                                 ['today (Web, SDR)', 'Relief 1.00 (Web, SDR)'])
res['pictures'] = pics
# Preview at fit against the export reduced to the same size.
fit = {}
for s in ('0.00', '1.00', '1.25'):
    v = np.fromfile(M / f'view-fit-{s}.u8', np.uint8).reshape(VH, VW, 3).astype(np.int16)
    e = np.fromfile(M / f'export-fit-{s}.u8', np.uint8).reshape(FH, FW, 3).astype(np.int16)
    d = np.abs(v - e).max(-1)
    fit[s] = {'mean_abs_codes': float(d.mean()), 'p99_codes': float(np.percentile(d, 99)), 'max_codes': int(d.max())}
    if s != '0.00':
        v0 = np.fromfile(M / 'view-fit-0.00.u8', np.uint8).reshape(VH, VW, 3).astype(np.int16)
        e0 = np.fromfile(M / 'export-fit-0.00.u8', np.uint8).reshape(FH, FW, 3).astype(np.int16)
        dd = np.abs((v - v0) - (e - e0)).max(-1)
        fit[s]['relief_effect_diff_mean_codes'] = float(dd.mean())
        fit[s]['relief_effect_diff_p99_codes'] = float(np.percentile(dd, 99))
res['preview_fit'] = fit
(OUT / f'{tag}.json').write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
