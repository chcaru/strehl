"""Where the faint grey discs come from: the light around compact glints in the renders against the
single frames at the glint's own focus, as a share of the body level, by radius.

  python halo.py <crops dir> <warpmap.txt> <regions.json> <out.json> <png dir> <tag> <ratio-shutter|-> \
                 <label>=<master.tiff> [<label>=<master.tiff> ...]

Grids and frames as veil-gate.py (registered quad luma, 2 master px per quad). Each master is
binned to the same quads (Rec. 709 luminance of the linear master) and placed on the grid by one
phase-correlation offset per region, measured against the long frame at the region's median surface
plane (glints compressed above the 97th percentile) and checked to read about zero after the move.

Glints as disc-origin.py (veil-model.py's finder: once at their own focus, in focus at their own
surface within 3 planes, no other glint within 8 quads, the annulus unclipped in the long frame).
Per glint and image, the disc D = mean of the annulus 3-6 quads (6-12 px) minus the gaps' floor
there (veil-gate.py's floor; for the long frame, of the 3 planes around the glint's focus), over the
image's body level (tile median) and over the glint's core energy (the 3 x 3 quads above the 9 x 9
median; the short frame's for the long frame, whose core clips). Images: each render; the long frame
at the glint's own focus. A render whose disc exceeds the in-focus frame's draws light the frame
does not have; one that matches it draws the frame's light. Both normalisations are reported: the
master is restored and twice the frame's resolution, so its gaps are darker; neither is exact.

Witness panels (native, one display transform, as the GS3 lane's witness-pair.py): luminance of
each master; the frames put on the first master's scale by matching body medians (the short frame
also by the ratio); white at the first master's 99.5th percentile in the crop; sRGB curve. RAW
panels are quads replicated 2 x 2.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve()
spec = importlib.util.spec_from_file_location('vm', HERE.with_name('veil-model.py'))
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)
vg = vm.vg
wm = vg.wm
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)


def squash(a):
    cap = max(float(np.percentile(a, 97)), 1e-9)
    return np.where(a > cap, cap * (1 + np.log(np.maximum(a, cap) / cap)), a)


def phase_shift(a, b):
    """Shift d (rows, cols) with a(x) ~ b(x - d), sub-quad by a parabola on the peak."""
    a = squash(a) - squash(a).mean()
    b = squash(b) - squash(b).mean()
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    F = np.fft.fft2(a * w) * np.conj(np.fft.fft2(b * w))
    c = np.real(np.fft.ifft2(F / np.maximum(np.abs(F), 1e-12)))
    i, j = np.unravel_index(np.argmax(c), c.shape)
    n0, n1 = c.shape

    def sub(cm, c0, cp):
        d = cm - 2 * c0 + cp
        return 0.0 if d == 0 else 0.5 * (cm - cp) / d

    di = i + sub(c[(i - 1) % n0, j], c[i, j], c[(i + 1) % n0, j])
    dj = j + sub(c[i, (j - 1) % n1], c[i, j], c[i, (j + 1) % n1])
    if di > n0 / 2:
        di -= n0
    if dj > n1 / 2:
        dj -= n1
    return di, dj


def master_quads(path, region, off):
    M = tifffile.memmap(path)
    n = region['size'] // 2
    pad = 8
    y0, x0 = region['y'] - 2 * pad, region['x'] - 2 * pad
    a = np.asarray(M[y0:y0 + 2 * (n + 2 * pad), x0:x0 + 2 * (n + 2 * pad), :3]).astype(np.float32) @ LW
    q = a.reshape(n + 2 * pad, 2, n + 2 * pad, 2).mean((1, 3))
    u, v = np.mgrid[0:n, 0:n].astype(np.float64)
    return ndimage.map_coordinates(q, [u + pad - off[0], v + pad - off[1]], order=1, mode='nearest')


def master_native(path, region, off, x, y, size):
    """Native master luminance crop at grid quad (y, x) origin, shifted by the region's offset."""
    M = tifffile.memmap(path)
    my = region['y'] + 2 * y - int(round(2 * off[0]))
    mx = region['x'] + 2 * x - int(round(2 * off[1]))
    return np.asarray(M[my:my + size, mx:mx + size, :3]).astype(np.float32) @ LW, (mx, my)


def disp(a, scale):
    v = np.clip(a * scale, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def main():
    d = pathlib.Path(sys.argv[1])
    warp = wm.load(sys.argv[2])
    regions = json.loads(pathlib.Path(sys.argv[3]).read_text())
    outp, pngdir, tag = pathlib.Path(sys.argv[4]), pathlib.Path(sys.argv[5]), sys.argv[6]
    hl_shutter = None if sys.argv[7] == '-' else int(sys.argv[7])
    masters = [a.split('=', 1) for a in sys.argv[8:] if '=' in a]
    only = None
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1].split(',')
    pngdir.mkdir(parents=True, exist_ok=True)
    res = {}
    for region in regions:
        if only and region['name'] not in only:
            continue
        (L, LC, lp, lf), (Hs, HC, hp, hf) = vg.load_region(d, region, warp, hl_shutter)
        R, _ = vg.exposure_ratio(L, LC, lp, Hs, HC, hp)
        s_tile, _ = vg.surface_planes(L, LC)
        K, n, _ = L.shape
        T = vg.TILE
        S = np.kron(s_tile, np.ones((T, T))).astype(int)
        body = np.array([[np.median(L[s_tile[i, j], i * T:(i + 1) * T, j * T:(j + 1) * T])
                          for j in range(n // T)] for i in range(n // T)])
        B = np.kron(body, np.ones((T, T)))
        smed = int(np.median(s_tile))
        # one offset per region for all masters (they share the geometry), from the first
        mq0 = master_quads(masters[0][1], region, (0.0, 0.0))
        d0 = phase_shift(mq0, L[smed])
        best = None
        for sgn in (-1, 1):  # the sign that makes the check read about zero
            o = (sgn * d0[0], sgn * d0[1])
            c = phase_shift(master_quads(masters[0][1], region, o), L[smed])
            if best is None or np.hypot(*c) < np.hypot(*best[1]):
                best = (o, c)
        off, chk = best
        imgs = {lab: master_quads(p, region, off) for lab, p in masters}
        mbody = {lab: np.kron(np.array([[np.median(im[i * T:(i + 1) * T, j * T:(j + 1) * T])
                                          for j in range(n // T)] for i in range(n // T)]), np.ones((T, T)))
                 for lab, im in imgs.items()}
        G = Hs * R
        # glints as disc-origin.py: found once at their own focus, in focus at their own surface,
        # no other glint within 8 quads, annulus unclipped in the long frame
        hs_planes = np.array([lp[int(np.argmin(np.abs(lp - p)))] for p in hp])
        d2 = G[2:] - 2 * G[1:-1] + G[:-2]
        far = np.abs(hs_planes[1:-1, None, None] - lp[S][None]) > 40
        sigG = np.sqrt(np.nanmedian(np.where(far, d2 ** 2, np.nan), 0) / 0.4549 / 6)
        sigG = np.where(np.isfinite(sigG), sigG, np.nanmedian(sigG))
        gl = vm.find_glints(G, B, sigG, hp, lp)
        pts = np.array([(g[1], g[2]) for g in gl]) if gl else np.zeros((0, 2))
        yy, xx = np.mgrid[-6:7, -6:7]
        rr = np.hypot(yy, xx)
        ann = (rr >= 3) & (rr <= 6)
        mfloor = {lab: vg.floor(im[None])[0] for lab, im in imgs.items()}
        lfloor = {}
        D = {k: [] for k in list(imgs) + ['long frame at own focus']}
        DE = {k: [] for k in D}  # disc over the glint's core energy (3 x 3 above the 9 x 9 median)
        for k, y, x, e in gl:
            if y < 8 or x < 8 or y >= n - 8 or x >= n - 8 or abs(k - S[y, x]) > 3:
                continue
            dist = np.hypot(pts[:, 0] - y, pts[:, 1] - x)
            if ((dist > 0) & (dist < 8)).any():
                continue
            win = (slice(y - 6, y + 7), slice(x - 6, x + 7))
            if LC[k][win][ann].any():
                continue
            if k not in lfloor:
                lfloor[k] = vg.floor(L[k - 1:k + 2].mean(0, keepdims=True))[0]
            dl = float(L[k][win][ann].mean() - lfloor[k][y, x])
            D['long frame at own focus'].append(dl / B[y, x])
            DE['long frame at own focus'].append(1000 * dl / e)
            for lab, im in imgs.items():
                dm = float(im[win][ann].mean() - mfloor[lab][y, x])
                D[lab].append(dm / mbody[lab][y, x])
                em = float((im[y - 1:y + 2, x - 1:x + 2] - np.median(im[y - 4:y + 5, x - 4:x + 5])).sum())
                DE[lab].append(1000 * dm / em if em > 0 else np.nan)
        out = {'offset_quads': [round(off[0], 2), round(off[1], 2)],
               'offset_check_quads': [round(chk[0], 2), round(chk[1], 2)],
               'exposure_ratio': round(R, 2), 'isolated_in_focus_glints': len(D['long frame at own focus']),
               'median_surface_plane': int(lp[smed]),
               'disc_6_12px_over_body': {lab: vg.summ(np.ones(len(v), bool), np.array(v)) for lab, v in D.items()}}
        out['disc_over_core_energy_x1000'] = {lab: vg.summ(np.isfinite(np.array(v)), np.array(v))
                                              for lab, v in DE.items()}
        fe = np.array(DE['long frame at own focus'])
        for lab in imgs:
            v = np.array(DE[lab])
            ok = np.isfinite(v) & (fe > 0)
            out.setdefault('render_over_frame_by_core_energy', {})[lab] = (
                round(float(np.median(v[ok]) / np.median(fe[ok])), 3) if ok.sum() >= 5 else None)
        fr = np.array(D['long frame at own focus'])
        for lab in imgs:
            v = np.array(D[lab])
            ok = np.abs(fr) > 0.05
            out.setdefault('render_over_frame_median', {})[lab] = (
                round(float(np.median(v[ok] / fr[ok])), 3) if ok.sum() >= 5 else None)
        res[region['name']] = out
        print(region['name'], json.dumps(out), flush=True)
        # witness strip: 200 master px around the region's centre, native
        size = 200
        cy = cx = n // 2 - size // 4
        scale = None
        panels = []
        ref_lab = masters[0][0]
        for lab, p in masters:
            a, (mx, my) = master_native(p, region, off, cx, cy, size)
            if scale is None:
                scale = 1.0 / float(np.percentile(a, 99.5))
                mref_body = float(np.median(a))
            k_m = mref_body / max(float(np.median(a)), 1e-9) if lab != ref_lab else 1.0
            panels.append((lab, disp(a * k_m, scale)))
        sl = (slice(cy, cy + size // 2), slice(cx, cx + size // 2))
        lb = L[smed][sl]
        k_long = mref_body / max(float(np.median(lb)), 1e-9)
        up = lambda a: np.repeat(np.repeat(a, 2, 0), 2, 1)  # noqa: E731
        panels.append((f'long plane {int(lp[smed])} (surface)', disp(up(lb) * k_long, scale)))
        jg = int(np.argmin(np.abs(hp - lp[smed])))
        panels.append((f'short plane {int(hp[jg])} x{R:.0f}', disp(up(G[jg][sl]) * k_long, scale)))
        W = size * len(panels) + 4 * (len(panels) - 1)
        img = Image.new('L', (W, size + 14), 0)
        for i, (label, pimg) in enumerate(panels):
            img.paste(Image.fromarray(pimg), (i * (size + 4), 14))
            ImageDraw.Draw(img).text((i * (size + 4) + 2, 1), label, fill=255)
        name = f'{tag}-{region["name"]}-x{mx}-y{my}-{size}px.png'
        img.save(pngdir / name)
        out['witness'] = {'png': name, 'master_origin': [mx, my], 'size': size,
                          'white_linear': round(1 / scale, 6), 'long_to_master': k_long}
    outp.write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
