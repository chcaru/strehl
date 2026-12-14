"""Review of lane expose-long, night 5: what the owner sees, A2 (1 s, step 9) against B2 (3.2 s, step 20) as
installed, and B2 restored at A2's cutoff (n5-B2c), from the product's own display rendering (the --srgb
result.tiff the desktop shows), at full size and at an emulation of the owner's Web preset.

  python n5_crops.py places      choose the places by rule (written to results/night5/places.json)
  python n5_crops.py crops       native crops, full size and Web, one transform for all

Places, by rule on the reference grid (A2-nr), before any crop was looked at:
- mid: the textured tile at the median level of the textured tiles;
- shadow: the subject tile at the 3rd percentile of subject level (deep shadow on the subject);
- glint: the brightest green site of B2's linear master inside the subject (the hottest glint at 3.2 s);
- depth: the textured tile farthest in focus from B2's planes (A2's depth map, B2's 15 planes at step 20).
Full size: 384 px crops of result.tiff, cut at each render's affine placement rounded to whole pixels, shown as
written (16-bit sRGB to 8-bit). Web: an SDR emulation of the owner's Web preset (the desktop's export stages in
order: resize to 2546 px long edge with Mitchell-Netravali B = C = 1/3 in linear light, then output sharpening on
sRGB-coded luminance, gaussian radius 0.8 px, amount 0.5, threshold 0.016, gain clamped to 0.5..2), then 384 px
crops around the same places. The owner's preset writes HDR PQ AVIF in Rec.2020: coding and threshold differ, so
this is an approximation of the look, not the file.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parent / 'results' / 'night5'
PIC = HERE.parent / 'pictures' / 'night5'
MINE = pathlib.Path('C:/strehl-scratch/impl/review-expose/out')
LANE = pathlib.Path('C:/strehl-scratch/impl/expose-long/n5/out')
TIL = pathlib.Path('C:/strehl-scratch/impl/review-expose/tiles-n5')
TAGS = {'n5-A2': 'A2', 'n5-B2': 'B2', 'n5-B2c': 'n5-B2c'}  # render -> geometry tag
S = 384
WEB = 2546


def geom(tag):
    return json.loads((TIL / ('%s.geom.json' % tag)).read_text())


def shift(g, y, x):
    p = np.array([1.0, y, x])
    return float(p @ g['cy']), float(p @ g['cx'])


def places():
    sel = json.loads((TIL / 'select.json').read_text())['tiles']
    tex = [r for r in sel if r['textured']]
    lv = np.array([r['level'][1] for r in tex])
    mid = tex[int(np.argsort(lv)[len(lv) // 2])]
    subj = [r for r in sel if r['subject']]
    sl = np.array([r['level'][1] for r in subj])
    shadow = subj[int(np.argsort(sl)[int(0.03 * len(sl))])]
    # the hottest glint of B2 (linear master, green), within the subject tiles' extent, mapped to the A2-nr grid
    b2 = tifffile.imread(str(LANE / 'B2' / 'master.tiff'))[..., 1]
    gB = geom('B2')
    best = (-1, None)
    for r in subj:
        sy, sx = shift(gB, r['y'] + 128, r['x'] + 128)
        y0, x0 = r['y'] + int(round(sy)), r['x'] + int(round(sx))
        t = b2[y0:y0 + 256, x0:x0 + 256]
        if t.size and t.max() > best[0]:
            iy, ix = np.unravel_index(int(np.argmax(t)), t.shape)
            best = (float(t.max()), (r['y'] + int(iy), r['x'] + int(ix)))
    del b2
    # depth: A2's depth map (plane index per 8 px cell) against B2's planes
    dm = tifffile.imread(str(LANE / 'A2' / 'result.depth.tif'))[0].astype(np.float64)  # page 0: focus index
    dj = json.loads((LANE / 'A2' / 'result.depth.json').read_text())
    cell = dj['cell_plane_px'] * dj['plane_px_sensor_px']  # master px per cell
    a_pos = 62599 + 9 * np.arange(32)
    b_pos = 62599 + 20 * np.arange(15)
    far = (-1, None)
    for r in tex:
        c = dm[r['y'] // cell:(r['y'] + 256) // cell, r['x'] // cell:(r['x'] + 256) // cell]
        c = c[np.isfinite(c) & (c >= 0)]
        if c.size < 100:
            continue
        f = 62599 + 9 * float(np.median(c))
        d = float(np.min(np.abs(b_pos - f)))
        if d > far[0]:
            far = (d, r, f)
    out = dict(mid=[mid['y'] + 128, mid['x'] + 128], shadow=[shadow['y'] + 128, shadow['x'] + 128],
               glint=list(best[1]), glint_level=best[0],
               depth=[far[1]['y'] + 128, far[1]['x'] + 128], depth_distance_units=far[0], depth_focus=far[2],
               depth_map_meta={k: dj[k] for k in list(dj)[:6] if k != 'frames'},
               mid_level=mid['level'], shadow_level=shadow['level'])
    RES.mkdir(parents=True, exist_ok=True)
    (RES / 'places.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


def srgb_to_lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def mitchell(x):
    x = np.abs(x)
    B = C = 1.0 / 3.0
    return np.where(x < 1, ((12 - 9 * B - 6 * C) * x ** 3 + (-18 + 12 * B + 6 * C) * x ** 2 + (6 - 2 * B)) / 6,
                    np.where(x < 2, ((-B - 6 * C) * x ** 3 + (6 * B + 30 * C) * x ** 2 + (-12 * B - 48 * C) * x
                                     + (8 * B + 24 * C)) / 6, 0.0))


def resize_axis(a, n_out, axis):
    n_in = a.shape[axis]
    scale = n_in / n_out
    support = 2.0 * scale
    centres = (np.arange(n_out) + 0.5) * scale - 0.5
    k = int(np.ceil(support)) * 2 + 1
    left = np.floor(centres - support).astype(int) + 1
    idx = left[:, None] + np.arange(k)[None, :]
    w = mitchell((idx - centres[:, None]) / scale)
    w /= w.sum(1, keepdims=True)
    idx = np.clip(idx, 0, n_in - 1)
    a = np.moveaxis(a, axis, 0)
    out = np.zeros((n_out,) + a.shape[1:], np.float32)
    for j in range(k):
        out += w[:, j].reshape((-1,) + (1,) * (a.ndim - 1)).astype(np.float32) * a[idx[:, j]]
    return np.moveaxis(out, 0, axis)


def gaussian(radius):
    sigma = radius
    r = int(np.ceil(3 * sigma))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def blur(img, k):
    r = len(k) // 2
    p = np.pad(img, r, mode='edge')
    rows = sum(k[i] * p[r:-r, i:i + img.shape[1]] for i in range(len(k)))
    p2 = np.pad(rows, ((r, r), (0, 0)), mode='edge')
    return sum(k[i] * p2[i:i + img.shape[0], :] for i in range(len(k)))


def web(tag):
    m = tifffile.imread(str(MINE / tag / 'result.tiff'))[..., :3].astype(np.float32) / 65535.0
    lin = srgb_to_lin(m).astype(np.float32)
    del m
    h, w = lin.shape[:2]
    nw = WEB
    nh = int(round(h * WEB / w))
    small = resize_axis(resize_axis(lin, nw, 1), nh, 0)
    del lin
    Y = small @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    coded = lin_to_srgb(np.maximum(Y, 0))
    b = blur(coded, gaussian(0.8))
    detail = coded - b
    cored = np.sign(detail) * np.maximum(np.abs(detail) - 0.016, 0)
    target = srgb_to_lin(np.clip(coded + 0.5 * cored, 0, None))
    gain = np.where(Y > 1e-6, np.clip(target / np.maximum(Y, 1e-6), 0.5, 2.0), 1.0)
    gain = np.where(cored == 0, 1.0, gain)
    out = lin_to_srgb(small * gain[..., None])
    return out, WEB / w


def crops():
    pl = json.loads((RES / 'places.json').read_text())
    PIC.mkdir(parents=True, exist_ok=True)
    meta = {}
    full = {t: tifffile.imread(str(MINE / t / 'result.tiff'))[..., :3] for t in TAGS}
    for name in ('mid', 'shadow', 'glint', 'depth'):
        cy, cx = pl[name]
        ims, m = [], {}
        for t, g in TAGS.items():
            sy, sx = shift(geom(g), cy, cx)
            y0, x0 = cy - S // 2 + int(round(sy)), cx - S // 2 + int(round(sx))
            c = full[t][y0:y0 + S, x0:x0 + S]
            ims.append((c.astype(np.float64) / 65535 * 255 + 0.5).astype(np.uint8))
            m[t] = dict(origin_yx=[y0, x0], size=S, mean=float(c.mean() / 65535),
                        share_at_top=float((c >= 65535).any(-1).mean()))
        gap = np.zeros((S, 4, 3), np.uint8)
        Image.fromarray(np.concatenate([ims[0], gap, ims[1], gap, ims[2]], 1)).save(PIC / ('full-%s.png' % name))
        meta['full-' + name] = dict(centre_ref=[cy, cx], renders=list(TAGS), crops=m)
        print('full', name, m, flush=True)
    del full
    W = {}
    for t in TAGS:
        W[t], f = web(t)
    for name in ('mid', 'shadow', 'glint', 'depth'):
        cy, cx = pl[name]
        ims, m = [], {}
        for t, g in TAGS.items():
            sy, sx = shift(geom(g), cy, cx)
            wy, wx = int(round((cy + sy) * f)), int(round((cx + sx) * f))
            y0, x0 = max(0, wy - S // 2), max(0, wx - S // 2)
            c = W[t][y0:y0 + S, x0:x0 + S]
            ims.append((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8))
            m[t] = dict(origin_yx_web=[y0, x0], size=list(c.shape[:2]), scale=f)
        gap = np.zeros((ims[0].shape[0], 4, 3), np.uint8)
        Image.fromarray(np.concatenate([ims[0], gap, ims[1], gap, ims[2]], 1)).save(PIC / ('web-%s.png' % name))
        meta['web-' + name] = dict(centre_ref=[cy, cx], renders=list(TAGS), crops=m)
        print('web', name, m, flush=True)
    (PIC / 'crops.json').write_text(json.dumps(meta, indent=1) + '\n')


if __name__ == '__main__':
    {'places': places, 'crops': crops}[sys.argv[1]]()
