"""Where is the subject in focus? A quick per-tile focus map from a single-shot through-focus run.

  python focus.py <capture folder> <out prefix> [--workers 8] [--min-level DN]

Per frame (measure.load + measure.greens: rawpy, raw_image_visible copied inside the context): the
cross power of the two green lattices in B1 (0.06-0.15 cycles/px; measure.Contrast, 256 px tiles, no
glint mask), the tile level and its clipped share. Per tile: the frame of largest power (argmax) and,
where five or more samples sit at or above a quarter of the peak, the parabola fit of the log power
(measure.fit_curves). A coarse tool for choosing positions, not a measurement.

Writes <prefix>.json (positions, per-tile argmax position, fit z0, peak power, level, clipped share)
and <prefix>-map.png (the sharpest frame at 1/8 size, tiles tinted by their best position) and
<prefix>-frames.png (a 1/16-size contact sheet). Prints a coarse map and suggested centres.
"""
import argparse
import json
import multiprocessing as mp
import pathlib

import numpy as np

import measure as M


def one(args):
    folder, name = args
    d = M.load(folder, name)
    g, delta = M.greens(d)
    con = M.Contrast(g.shape[1:], delta)
    c, lv = con.powers(g)
    clip = d['clip']
    H, W = clip.shape
    T = 2 * M.TC
    ny, nx = c.shape[:2]
    cf = clip[:ny * T, :nx * T].reshape(ny, T, nx, T).mean((1, 3))
    cfa = d['cfa']
    small = cfa[:H // 8 * 8, :W // 8 * 8].reshape(H // 8, 8, W // 8, 8).mean((1, 3))
    return name, (c[..., 2] + c[..., 3]), lv, cf, small, d['raw_max']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('out')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--min-level', type=float, default=20.0)
    a = ap.parse_args()
    fr = M.frames_of(a.folder)
    z = np.array([f[0] for f in fr], float)
    with mp.Pool(a.workers) as pool:
        res = pool.map(one, [(a.folder, f[1]) for f in fr])
    P = np.array([r[1] for r in res])            # F, ny, nx
    L = np.array([r[2] for r in res])
    CF = np.array([r[3] for r in res])
    F, ny, nx = P.shape
    fit = M.fit_curves(z, P.reshape(F, -1)) if F >= 5 else None
    am = z[np.argmax(P, 0)]
    peak = P.max(0)
    lvl = L.mean(0)
    ok = (lvl > a.min_level) & (peak > 0)
    # textured tiles: peak power in the top half of the frame's tiles that pass the level
    thr = np.percentile(peak[ok], 50) if ok.any() else 0
    tex = ok & (peak >= thr)
    out = {'folder': a.folder, 'positions': z.tolist(), 'argmax': am.tolist(), 'peak': peak.tolist(), 'level': lvl.tolist(),
           'clip_max': CF.max(0).tolist(), 'raw_max': [r[5] for r in res],
           'frame_level_median': [float(np.median(r[2])) for r in res]}
    if fit is not None:
        z0 = np.where(fit['valid'], fit['z0'], np.nan).reshape(ny, nx)
        out['z0'] = np.where(np.isfinite(z0), z0, -1).tolist()
        out['fwhm'] = np.where(fit['valid'], fit['fwhm'], np.nan).reshape(ny, nx).tolist()
    print('positions', z.min(), '..', z.max(), 'frames', F)
    print('frame median level DN', [round(v, 1) for v in out['frame_level_median']])
    print('raw max', out['raw_max'])
    tot = (P * tex[None]).sum((1, 2))
    print('textured tiles', int(tex.sum()), 'summed B1 per frame (peak at %d):' % z[np.argmax(tot)])
    for zi, t in zip(z, tot):
        print('  %6d %s' % (zi, '#' * int(60 * t / max(tot.max(), 1e-30))))
    zt = am[tex]
    if len(zt):
        print('argmax over textured tiles: p10 %.0f p25 %.0f p50 %.0f p75 %.0f p90 %.0f' % tuple(np.percentile(zt, [10, 25, 50, 75, 90])))
    # coarse map: 2x2 tile blocks, letter = index of argmax frame (a = first), '.' = dark/untextured
    print('map (rows top->bottom; letter = frame index of best focus, a=%d step %s; . untextured):' % (z[0], np.diff(z)[:1]))
    letters = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    idx = np.argmax(P, 0)
    for j in range(ny):
        print('  ' + ''.join(letters[idx[j, i] % len(letters)] if tex[j, i] else ('-' if ok[j, i] else '.') for i in range(nx)))
    pathlib.Path(a.out + '.json').write_text(json.dumps(out))
    try:
        from PIL import Image
        best = int(np.argmax(tot))
        s = res[best][4]
        v = np.clip(s / np.percentile(s, 99.5), 0, 1) ** 0.45
        rgb = np.stack([v, v, v], -1)
        T8 = 2 * M.TC // 8
        span = max(z.max() - z.min(), 1)
        for j in range(ny):
            for i in range(nx):
                if tex[j, i]:
                    f = (am[j, i] - z.min()) / span
                    tint = np.array([f, 0.3, 1 - f])
                    blk = rgb[j * T8:(j + 1) * T8, i * T8:(i + 1) * T8]
                    blk[:] = 0.75 * blk + 0.25 * tint
        Image.fromarray((rgb * 255).astype(np.uint8)).save(a.out + '-map.png')
        # contact sheet
        k = int(np.ceil(np.sqrt(F)))
        sm = [r[4][::2, ::2] for r in res]
        h, w = sm[0].shape
        sheet = np.zeros((k * h, k * w), np.float32)
        top = np.percentile(np.stack(sm), 99.5)
        for n, im in enumerate(sm):
            sheet[(n // k) * h:(n // k + 1) * h, (n % k) * w:(n % k + 1) * w] = np.clip(im / top, 0, 1) ** 0.45
        Image.fromarray((sheet * 255).astype(np.uint8)).save(a.out + '-frames.png')
        Image.fromarray((v * 255).astype(np.uint8)).save(a.out + '-best.png')
    except Exception as e:  # noqa: BLE001
        print('png failed', e)


if __name__ == '__main__':
    main()
