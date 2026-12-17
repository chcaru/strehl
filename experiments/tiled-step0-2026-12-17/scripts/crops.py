"""Lane step0-analysis: native crops for the owner, places chosen by rule before looking.

    python -I crops.py <config.json> <out dir>

config: {"ref": {"master": ..., "photo": result.tiff, "depth": ..., "depth_json": ..., "label": "close-up"},
         "others": [{"master": ..., "photo": ..., "M_ref_to_this": 2x3 affine (ref px -> this px) or null for
                     whole-pixel placement by phase correlation, "label": ..., "depth": optional}],
         "size": 384, "places": {"detail-both": 2, "detail-ref": 1, "glint": 1}, "name": "tile-vs-1x"}

Panels per place, left to right: the reference at native scale, then each other picture brought onto the reference's
pixel grid (Lanczos, cv2.INTER_LANCZOS4, through the fitted similarity; whole-pixel crops without resampling when the
scale is 1). Two renditions of every strip:
- `lin`: ONE display transform for every panel. Each panel's linear master is first scaled by one gain so that its
  median luma over the place equals the reference's (the level match; the gains are recorded), then the reference
  place's 99.5th-percentile luma maps to 0.9, the sRGB curve, 8 bits.
- `photo`: each picture's own finished `result.tiff` (the product's defaults, its own tone), cut at the same place, the
  others brought to the reference's grid the same way. This is what the product makes.
Places (rule, on the reference only, before any panel is looked at): `detail-both` = the 384 px windows with the most
0.25 to 0.45 cycles/px power in the reference master among windows where every picture's depth map has a confident
in-band focus over at least half the cells, 1200 px apart or more; `detail-ref` = the same over windows where only the
reference's depth map is required (the other picture may be out of focus there: labelled so); `glint` = the window
centred on the reference's brightest pixel inside the shared field.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import detail as D  # noqa: E402


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def bring(img, M_ref_to_this, cy, cx, size):
    """The other picture's pixels on the reference grid for the window centred (cy, cx): dst(x) = src(M x)."""
    M = np.asarray(M_ref_to_this, np.float64)
    # translate so the window's top-left is the destination origin
    x0, y0 = cx - size / 2, cy - size / 2
    Mw = M.copy()
    Mw[:, 2] = M @ np.array([x0, y0, 1.0])
    chans = [cv2.warpAffine(np.ascontiguousarray(img[..., c]), Mw, (size, size),
                            flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
             for c in range(img.shape[2])]
    return np.stack(chans, -1)


def label(arr8, text):
    im = Image.fromarray(arr8)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 * len(text) + 8, 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(255, 255, 255))
    return np.asarray(im)


def main(cfg_path, out_dir):
    cfg = json.loads(pathlib.Path(cfg_path).read_text())
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    size = cfg.get('size', 384)
    ref = cfg['ref']
    rm = tifffile.imread(ref['master']).astype(np.float32)
    H, W = rm.shape[:2]
    others = cfg['others']
    om = [tifffile.imread(o['master']).astype(np.float32) for o in others]
    ok_ref, cell_ref = D.depth_ok(ref['depth'], ref['depth_json'], rm.shape[:2])[:2]
    ok_o = [(D.depth_ok(o['depth'], o['depth_json'], m.shape[:2])[:2] if o.get('depth') else None)
            for o, m in zip(others, om)]
    # whole-pixel placements where no similarity is given (same scale)
    for o, m in zip(others, om):
        if o.get('M_ref_to_this') is None:
            a = luma(rm)[::4, ::4]
            b = luma(m)[::4, ::4]
            (dx, dy), resp = cv2.phaseCorrelate(a.astype(np.float64), b.astype(np.float64))
            o['M_ref_to_this'] = [[1, 0, round(dx * 4)], [0, 1, round(dy * 4)]]
            o['placement'] = dict(dx=dx * 4, dy=dy * 4, response=resp)
    yl = luma(rm)
    lit = float(np.percentile(yl, 99))
    # candidate windows on a 64 px grid; high-band power of the reference master
    cand = []
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.rfftfreq(size)[None, :]
    fr = np.hypot(fy, fx)
    band = (fr >= 0.25) & (fr <= 0.45)
    win = np.hanning(size)[:, None] * np.hanning(size)[None, :]
    for cy in range(size // 2, H - size // 2, 64):
        for cx in range(size // 2, W - size // 2, 64):
            inside = True
            both = True
            for o, m, okd in zip(others, om, ok_o):
                M = np.asarray(o['M_ref_to_this'])
                for ddx, ddy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    px, py = M @ np.array([cx + ddx * size / 2, cy + ddy * size / 2, 1.0])
                    if not (0 <= px < m.shape[1] and 0 <= py < m.shape[0]):
                        inside = False
                if inside and okd is not None:
                    px, py = M @ np.array([cx, cy, 1.0])
                    s = abs(np.linalg.det(M[:, :2])) ** 0.5
                    if D.frac_ok(okd[0], okd[1], py, px, s * size / 2) < 0.5:
                        both = False
            if not inside:
                continue
            if D.frac_ok(ok_ref, cell_ref, cy, cx, size / 2) < 0.5:
                continue
            t = yl[cy - size // 2:cy + size // 2, cx - size // 2:cx + size // 2]
            mu = t.mean()
            # on the subject: a lit window, at most 10 % of it at ground level (the ground's noise is not detail)
            if mu <= 0 or np.median(t) < 0.15 * lit or (t < 0.05 * lit).mean() > 0.10:
                continue
            p = (np.abs(np.fft.rfft2((t / mu - 1) * win)) ** 2)[band].mean()
            cand.append((p, cy, cx, both))
    cand.sort(key=lambda c: -c[0])
    places = []

    def pick(kind, n, need_both):
        got = 0
        for p, cy, cx, both in cand:
            if need_both and not both:
                continue
            if any(np.hypot(cy - q['cy'], cx - q['cx']) < 1200 for q in places):
                continue
            places.append(dict(kind=kind, cy=cy, cx=cx, power=float(p), all_in_focus=bool(both)))
            got += 1
            if got >= n:
                break

    want = cfg.get('places', {'detail-both': 2, 'detail-ref': 1, 'glint': 1})
    pick('detail-both', want.get('detail-both', 0), True)
    pick('detail-ref', want.get('detail-ref', 0), False)
    if want.get('glint'):
        mask = np.zeros_like(yl, bool)
        for p, cy, cx, both in cand:
            mask[cy - 32:cy + 32, cx - 32:cx + 32] = True
        yy = np.where(mask, yl, -1)
        cy, cx = np.unravel_index(int(np.argmax(yy)), yy.shape)
        cy = int(np.clip(cy, size // 2, H - size // 2))
        cx = int(np.clip(cx, size // 2, W - size // 2))
        places.append(dict(kind='glint', cy=cy, cx=cx, power=None, all_in_focus=None))
    photos = [tifffile.imread(ref['photo'])] + [tifffile.imread(o['photo']) for o in others]
    record = dict(config=cfg, places=[])
    for q in places:
        cy, cx = q['cy'], q['cx']
        y0, x0 = cy - size // 2, cx - size // 2
        rpan = rm[y0:y0 + size, x0:x0 + size]
        opans = [bring(m, o['M_ref_to_this'], cy, cx, size) for o, m in zip(others, om)]
        rl = np.median(luma(rpan))
        gains = [float(rl / max(np.median(luma(p)), 1e-12)) for p in opans]
        top = float(np.percentile(luma(rpan), 99.5))
        k = 0.9 / max(top, 1e-12)
        lin = [rpan * k] + [p * g * k for p, g in zip(opans, gains)]
        labels = [ref['label']] + [o['label'] for o in others]
        strips = {}
        strips['lin'] = [label((srgb(p) * 255 + 0.5).astype(np.uint8), lab) for p, lab in zip(lin, labels)]
        ph_ref = photos[0][y0:y0 + size, x0:x0 + size]
        ph_o = [bring(ph.astype(np.float32), o['M_ref_to_this'], cy, cx, size) for ph, o in zip(photos[1:], others)]
        scale = 255.0 / 65535.0 if photos[0].dtype == np.uint16 else 1.0
        strips['photo'] = [label(np.clip(p.astype(np.float32) * scale + 0.5, 0, 255).astype(np.uint8), lab)
                           for p, lab in zip([ph_ref] + ph_o, labels)]
        names = {}
        for kind, panels in strips.items():
            sep = np.full((size, 4, 3), 255, np.uint8)
            row = panels[0]
            for p in panels[1:]:
                row = np.concatenate([row, sep, p], 1)
            name = '%s-%s-%s-x%d-y%d-%dpx.png' % (cfg['name'], q['kind'], kind, x0, y0, size)
            Image.fromarray(row).save(out / name)
            names[kind] = name
        record['places'].append(dict(q, origin_ref=[int(x0), int(y0)], size=size, level_gains=gains,
                                     white_luma=top, files=names))
        print(q['kind'], 'origin', (x0, y0), 'gains', [round(g, 3) for g in gains], names, flush=True)
    for o in others:
        o.pop('_m', None)
    (out / ('%s-crops.json' % cfg['name'])).write_text(json.dumps(record, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
