"""Register twin planes: the same focus position photographed in several passes over time.

  python twin-register.py <series.jsonl> <scratch folder> <out.json> [reference label]

For every position, each later pass's frame is registered against the reference pass's frame at
the same focus position (so both frames carry the same blur everywhere). Per 512 px tile the
shift comes from the phase of the cross-power spectrum (0.02 to 0.20 cycles/px, as shifts.py of
the 2026-11-28 survey); a similarity (shift, scale, rotation about the frame centre) is fitted
to the tiles by iterated reweighting; what is left per tile is the non-rigid residue.

Controls, run on the first pair before anything is reported:
  * a planted similarity (scale +150 ppm, rotation +80 urad, shift (0.40, -0.25) px) applied to
    the reference frame must read back;
  * the reference against itself with fresh noise is not available (one frame per visit), so
    the noise floor is taken from the tile scatter after the fit and reported beside each fit.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import raws

T = 512


def luma(path):
    d = raws.load(path)
    k = np.array([1, 2, 1], np.float32) / 4
    a = ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest')
    return ndimage.convolve1d(a, k, axis=1, mode='nearest')


WIN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
FY = np.fft.fftfreq(T)[:, None] * np.ones((1, T))
FX = np.fft.fftfreq(T)[None, :] * np.ones((T, 1))
R = np.hypot(FY, FX)
BAND = (R > 0.02) & (R < 0.20)


def tile_shift(a, b):
    """Shift (dy, dx) such that a(x) ~ b(x - d): how far a's content sits from b's, in px."""
    fa = np.fft.fft2((a - a.mean()) * WIN)
    fb = np.fft.fft2((b - b.mean()) * WIN)
    c = fa * np.conj(fb)
    w = np.abs(c)[BAND]
    corr = np.fft.ifft2(c / (np.abs(c) + 1e-6)).real
    py, px = np.unravel_index(np.argmax(corr), corr.shape)
    py = py - T if py > T // 2 else py
    px = px - T if px > T // 2 else px
    ph = np.angle(c)[BAND]
    resid = np.angle(np.exp(1j * (ph + 2 * np.pi * (FY[BAND] * py + FX[BAND] * px))))
    A = -np.stack([FY[BAND], FX[BAND]], 1) * 2 * np.pi
    sol, *_ = np.linalg.lstsq(A * w[:, None], resid * w, rcond=None)
    return py + sol[0], px + sol[1]


def pick_tiles(ref, count=140):
    h, w = ref.shape
    hp = np.abs(ndimage.gaussian_filter(ref, 1.5) - ndimage.gaussian_filter(ref, 4))
    cand = []
    for y in range(T // 2, h - T - T // 2, T // 2):
        for x in range(T // 2, w - T - T // 2, T // 2):
            cand.append((float(hp[y:y + T, x:x + T].mean()), y, x))
    cand.sort(reverse=True)
    floor = np.median([c[0] for c in cand])
    return [(y, x) for e, y, x in cand[:count] if e > 2.5 * floor]


def fit_similarity(pts, d, shape):
    """pts (n,2) tile centres (y,x); d (n,2) shifts (dy,dx). -> dict with shift, scale, rotation, residual."""
    cy, cx = shape[0] / 2, shape[1] / 2
    y, x = pts[:, 0] - cy, pts[:, 1] - cx
    n = len(pts)
    # dy = ty + s*y + r*x ; dx = tx + s*x - r*y
    A = np.zeros((2 * n, 4))
    A[:n, 0] = 1; A[:n, 2] = y; A[:n, 3] = x
    A[n:, 1] = 1; A[n:, 2] = x; A[n:, 3] = -y
    b = np.concatenate([d[:, 0], d[:, 1]])
    wt = np.ones(2 * n)
    for _ in range(8):
        sol, *_ = np.linalg.lstsq(A * wt[:, None], b * wt, rcond=None)
        res = b - A @ sol
        s = 1.4826 * np.median(np.abs(res)) + 1e-4
        wt = 1 / np.maximum(1, np.abs(res) / (2.5 * s))
    res2 = np.stack([res[:n], res[n:]], 1)
    return {'ty': sol[0], 'tx': sol[1], 'scale_ppm': sol[2] * 1e6, 'rot_urad': sol[3] * 1e6,
            'resid_rms': float(np.sqrt((res2 ** 2).mean())),
            'resid_mad': float(1.4826 * np.median(np.abs(res2))),
            'corner_px_from_scale': float(abs(sol[2]) * np.hypot(cy, cx)),
            'corner_px_from_rot': float(abs(sol[3]) * np.hypot(cy, cx))}, res2


def measure(ref, img, tiles):
    return np.array([tile_shift(img[y:y + T, x:x + T], ref[y:y + T, x:x + T]) for y, x in tiles])


def plant(ref, scale, rot, ty, tx):
    h, w = ref.shape
    cy, cx = h / 2, w / 2
    # output(p) = ref(q), q = c + M^-1 (p - c - t): content moves by t + s*(p-c) + r*perp
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    y, x = yy - cy - ty, xx - cx - tx
    qy = cy + (1 - scale) * y - rot * x
    qx = cx + (1 - scale) * x + rot * y
    return ndimage.map_coordinates(ref, [qy, qx], order=3, mode='nearest')


def main():
    series = [json.loads(l) for l in open(sys.argv[1])]
    scratch = pathlib.Path(sys.argv[2])
    out = pathlib.Path(sys.argv[3])
    ref_label = sys.argv[4] if len(sys.argv) > 4 else 'twin-p1'
    passes = [r for r in series if r.get('label', '').startswith('twin-p') and 'positions' in r]
    refrec = next(r for r in passes if r['label'] == ref_label)
    result = {'reference': ref_label, 'positions': refrec['positions'], 'passes': [], 'control': None}
    if out.exists():
        result = json.loads(out.read_text())
    done = {p['label'] for p in result['passes']}

    def frames(rec):
        dst = scratch / rec['label']
        src = pathlib.Path(rec['folder'])
        return [raws.restore(f, dst) if not (dst / f.name[:-6]).exists() else dst / f.name[:-6]
                for f in sorted(src.glob('*.straw'))]

    ref_paths = frames(refrec)
    refs, tilesets = {}, {}

    def ref(k):
        if k not in refs:
            refs.clear()  # one reference in memory at a time
            refs[k] = luma(ref_paths[k])
            tilesets[k] = pick_tiles(refs[k])
        return refs[k], tilesets[k]

    todo = [r for r in passes if r['label'] != ref_label and r['label'] not in done]
    if result['control'] is None:
        r0, t0 = ref(4)
        planted = plant(r0, 150e-6, 80e-6, 0.40, -0.25)
        d = measure(r0, planted, t0)
        fit, _ = fit_similarity(np.array([(y + T / 2, x + T / 2) for y, x in t0]), d, r0.shape)
        result['control'] = {'planted': {'scale_ppm': 150, 'rot_urad': 80, 'ty': 0.40, 'tx': -0.25},
                             'read': fit, 'tiles': len(t0)}
        print('control', json.dumps(result['control']), flush=True)
        del planted
    # position-major order keeps one reference luminance in memory
    per_pass = {r['label']: {'label': r['label'], 'began_unix': r['began_unix'], 'fits': [None] * len(refrec['positions'])}
                for r in todo}
    paths = {r['label']: frames(r) for r in todo}
    for k in range(len(refrec['positions'])):
        r0, t0 = ref(k)
        pts = np.array([(y + T / 2, x + T / 2) for y, x in t0])
        level0 = float(np.mean([r0[y:y + T, x:x + T].mean() for y, x in t0]))
        for r in todo:
            img = luma(paths[r['label']][k])
            d = measure(r0, img, t0)
            fit, res = fit_similarity(pts, d, r0.shape)
            fit['tiles'] = len(t0)
            fit['flux_ratio'] = float(np.mean([img[y:y + T, x:x + T].mean() for y, x in t0]) / level0)
            fit['worst_tile_px'] = float(np.abs(res).max())
            fit['residuals'] = [[int(y), int(x), round(float(a), 4), round(float(b), 4)]
                                for (y, x), (a, b) in zip(t0, res)]
            per_pass[r['label']]['fits'][k] = fit
            print(r['label'], refrec['positions'][k], {q: round(v, 3) for q, v in fit.items()
                                                       if q not in ('residuals',)}, flush=True)
    result['passes'].extend(per_pass[r['label']] for r in todo)
    result['reference_began_unix'] = refrec['began_unix']
    out.write_text(json.dumps(result))


if __name__ == '__main__':
    main()
