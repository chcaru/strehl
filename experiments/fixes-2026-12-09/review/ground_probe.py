"""Review lane, phase 2: does STREHL_GROUND_REGION=robust key dark subject parts?

  python ground_probe.py <master.tiff> <before-dump> <after-dump> <out.json> <label> [<crop dir>]

Dumps: finish-fix.rs `dump` (disp8.u8, meta.json) of the same master and recipe (the saved recipe
with its backdrop removed): before = no key, after = `seed` under STREHL_GROUND_REGION=robust.

Independent of the lane's census (whose "ground" is any dark area 48 px from code 26, so a dark
subject part counts as ground there, and whose detail zones start at code 26):
1. The robust region is recomputed here from the master (quad luma, 16-quad blocks, block median and
   p95, floor scan p5..p25 over positive floors, dark 2x, flat 1.5x, 4-connected pockets >= 0.2 %,
   largest >= 4 %) and its share is checked against the tool's seeded share.
2. Keyed = pixels whose largest 8-bit channel falls by >= 1 code. Keyed pixels are split into those
   whose 4-connected keyed component (on a 4x-decimated grid) touches the region (grown one block)
   and DETACHED islands that do not: islands are where a dark subject part would be blacked.
3. Every keyed pixel's BEFORE code (largest channel) is tallied: >= 4 and >= 8 codes are light a
   viewer can see on a black ground.
4. Texture: the before view's local DoG (sigma 1 - 3 px) rms over 16 px of each keyed pixel, against
   the same over the region's interior (the ground's own noise texture); "textured" = over 3x.
Crops (optional): native 256 px before | after | before x8 | after x8 at the largest islands and the
keyed pixels with the brightest before codes.
Control: a planted dark disc (code 6, textured) far from the region is flagged as an island with
code >= 4 and textured (asserted on a synthetic pair).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

BLOCK = 16  # quads


def robust_region(lum_q):
    qh, qw = lum_q.shape
    bh, bw = qh // BLOCK, qw // BLOCK
    b = lum_q[:bh * BLOCK, :bw * BLOCK].reshape(bh, BLOCK, bw, BLOCK).transpose(0, 2, 1, 3).reshape(bh, bw, -1)
    med = np.median(b, -1)
    # the engine's percentile: k = round(p * (n-1)), select
    srt = np.sort(b, -1)
    p95 = srt[..., int(round(0.95 * (BLOCK * BLOCK - 1)))]
    med = srt[..., int(round(0.50 * (BLOCK * BLOCK - 1)))]
    meds = np.sort(med.ravel())
    n = bw * bh
    for pct in [5, 10, 15, 20, 25]:
        floor = meds[int(round(pct / 100 * (len(meds) - 1)))]
        if not floor > 0:
            continue
        cand = (med > 0) & (med <= 2 * floor) & (p95 <= 1.5 * med)
        lab, k = ndi.label(cand)
        sizes = np.bincount(lab.ravel())[1:] if k else np.array([0])
        if sizes.max() < 0.04 * n:
            continue
        keep = np.zeros(k + 1, bool)
        keep[1:] = sizes >= 0.002 * n
        reg = keep[lab]
        return reg, float(reg.mean()), pct, float(floor)
    return None, 0.0, None, None


def analyse(before, after, region_px, crop_dir=None, label=''):
    H, W = before.shape[:2]
    mb, ma = before.max(-1).astype(np.int16), after.max(-1).astype(np.int16)
    keyed = (mb - ma) >= 1
    # components on a 4x grid
    k4 = keyed[::4, ::4]
    lab, nlab = ndi.label(k4)
    reg4 = ndi.binary_dilation(region_px[::4, ::4], iterations=8)  # one block (32 px)
    touch = np.zeros(nlab + 1, bool)
    touch[np.unique(lab[reg4 & k4])] = True
    touch[0] = False
    det4 = k4 & ~touch[lab]
    det = np.kron(det4, np.ones((4, 4), bool))[:H, :W] & keyed
    y = (0.2126 * before[..., 0] + 0.7152 * before[..., 1] + 0.0722 * before[..., 2]).astype(np.float32)
    dog = ndi.gaussian_filter(y, 1) - ndi.gaussian_filter(y, 3)
    tex = np.sqrt(np.maximum(ndi.uniform_filter(dog * dog, 16), 0))  # rounding can go under 0
    inner = ndi.binary_erosion(region_px[::4, ::4], iterations=16)
    inner = np.kron(inner, np.ones((4, 4), bool))[:H, :W]
    ground_tex = float(np.median(tex[inner])) if inner.any() else float('nan')
    rec = {'keyed_frac': float(keyed.mean()), 'detached_frac_of_keyed': float(det.sum() / max(keyed.sum(), 1)),
           'ground_tex_rms_codes': ground_tex}
    for name, m in [('keyed', keyed), ('detached', det)]:
        c = mb[m]
        t = tex[m]
        rec[name] = {'px': int(m.sum()),
                     'before_code_ge4': float((c >= 4).mean()) if c.size else 0.0,
                     'before_code_ge8': float((c >= 8).mean()) if c.size else 0.0,
                     'before_code_p99': float(np.percentile(c, 99)) if c.size else None,
                     'before_code_max': int(c.max()) if c.size else None,
                     'textured_3x': float((t > 3 * ground_tex).mean()) if c.size else 0.0,
                     'textured_3x_and_ge4': float(((t > 3 * ground_tex) & (c >= 4)).mean()) if c.size else 0.0}
    # largest islands (4x grid)
    dl, nd = ndi.label(det4)
    islands = []
    if nd:
        sizes = np.bincount(dl.ravel())[1:]
        for i in np.argsort(sizes)[::-1][:5]:
            ys, xs = np.nonzero(dl == i + 1)
            cy, cx = int(ys.mean() * 4), int(xs.mean() * 4)
            sel = det[max(0, cy - 64):cy + 64, max(0, cx - 64):cx + 64]
            cc = mb[max(0, cy - 64):cy + 64, max(0, cx - 64):cx + 64][sel]
            islands.append({'px': int(sizes[i] * 16), 'centre': [cx, cy],
                            'before_code_p99_near': float(np.percentile(cc, 99)) if cc.size else None})
    rec['islands'] = islands
    # brightest keyed: the keyed pixel with the highest before code, smoothed over 9 px
    bright = ndi.uniform_filter(np.where(keyed, mb, 0).astype(np.float32), 9)
    iy, ix = np.unravel_index(np.argmax(bright), bright.shape)
    rec['brightest_keyed'] = {'centre': [int(ix), int(iy)], 'mean_before_code_9px': float(bright[iy, ix])}
    if crop_dir:
        from PIL import Image
        crop_dir = pathlib.Path(crop_dir)
        crop_dir.mkdir(parents=True, exist_ok=True)
        spots = [('island%d' % j, s['centre']) for j, s in enumerate(islands[:3])]
        spots.append(('brightest', rec['brightest_keyed']['centre']))
        for name, (cx, cy) in spots:
            x0, y0 = int(np.clip(cx - 128, 0, W - 256)), int(np.clip(cy - 128, 0, H - 256))
            b = before[y0:y0 + 256, x0:x0 + 256]
            a = after[y0:y0 + 256, x0:x0 + 256]
            gap = np.full((256, 4, 3), 255, np.uint8)
            row = np.concatenate([b, gap, a, gap, np.clip(b.astype(np.int32) * 8, 0, 255).astype(np.uint8), gap,
                                  np.clip(a.astype(np.int32) * 8, 0, 255).astype(np.uint8)], 1)
            fn = crop_dir / f'{label}-{name}-x{x0}-y{y0}-before-after-x8.png'
            Image.fromarray(row).save(fn)
            rec.setdefault('crops', []).append(str(fn))
    return rec


def control():
    # ground (code 2, keyed to 0) over the frame; a bright ring (code 100, not keyed) encloses a dark
    # textured disc (code ~6) that the key also blacks: the disc must read as a detached island with
    # code >= 4 and texture over 3x the ground's.
    H, W = 768, 768
    rng = np.random.default_rng(1)
    before = (2 + rng.integers(0, 2, (H, W)))[..., None].repeat(3, -1).astype(np.uint8)
    yy, xx = np.mgrid[:H, :W]
    r2 = (yy - 500) ** 2 + (xx - 500) ** 2
    ring, disc = (r2 < 120 ** 2) & (r2 >= 60 ** 2), r2 < 60 ** 2
    before[ring] = 100
    before[disc] = (6 + rng.integers(-4, 5, disc.sum()))[:, None].astype(np.uint8)
    after = before.copy()
    after[~ring] = 0
    region = (r2 >= 140 ** 2)
    r = analyse(before, after, region)
    assert r['detached']['px'] >= disc.sum() * 0.8, r
    assert r['detached']['before_code_ge4'] > 0.5 and r['detached']['textured_3x'] > 0.5, r
    return r


if __name__ == '__main__':
    control()
    master, bdir, adir, out, label = sys.argv[1:6]
    crops = sys.argv[6] if len(sys.argv) > 6 else None
    m = tifffile.memmap(master)
    H, W = m.shape[:2]
    lum = np.empty((H // 2, W // 2), np.float32)
    for y0 in range(0, H // 2, 256):
        blk = np.asarray(m[2 * y0:2 * min(y0 + 256, H // 2)], np.float32)
        l = 0.2126 * blk[..., 0] + 0.7152 * blk[..., 1] + 0.0722 * blk[..., 2]
        lum[y0:y0 + l.shape[0] // 2] = l[:, :W // 2 * 2].reshape(l.shape[0] // 2, 2, W // 2, 2).mean((1, 3))
    reg, share, pct, floor = robust_region(lum)
    ma = json.loads((pathlib.Path(adir) / 'meta.json').read_text())
    w, h = ma['width'], ma['height']
    before = np.fromfile(pathlib.Path(bdir) / 'disp8.u8', np.uint8).reshape(h, w, 3)
    after = np.fromfile(pathlib.Path(adir) / 'disp8.u8', np.uint8).reshape(h, w, 3)
    rec = {'label': label, 'tool_seeded': ma.get('seeded'), 'py_region_share': share, 'py_floor_pct': pct,
           'py_floor': floor}
    if reg is None:
        region_px = np.zeros((h, w), bool)
    else:
        region_px = np.kron(reg, np.ones((2 * BLOCK, 2 * BLOCK), bool))
        pad = np.zeros((h, w), bool)
        pad[:region_px.shape[0], :region_px.shape[1]] = region_px[:h, :w]
        region_px = pad
    rec.update(analyse(before, after, region_px, crops, label))
    print(json.dumps(rec), flush=True)
    p = pathlib.Path(out)
    allr = json.loads(p.read_text()) if p.exists() else {}
    allr[label] = rec
    p.write_text(json.dumps(allr, indent=1))
