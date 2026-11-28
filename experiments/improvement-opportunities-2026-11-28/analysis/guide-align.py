"""Place planes of a stack against one stopped-down guide frame, and compare with the
engine's own placements (the test of opportunity N3).

  python guide-align.py <capture folder> <guide.ARW> <warpmap.txt> <out.json> [every]

For every `every`-th plane (default 8): member 1 of the plane's last complete base group is
restored to scratch and its green half-resolution plane (the engine's "plane px") is
registered against the guide frame's. Registration: both images band-passed to structure of
about 30 to 100 plane px at quarter scale (the guide resolves it everywhere; a wide-open
plane keeps it, blurred, away from its focus), phase correlation in a 10 x 7 grid of tiles,
then one similarity (scale, rotation, shift) fitted to the tile displacements with outlier
rejection, iterated three times with the plane resampled by the running estimate. The engine's scale and rotation for the same plane are read
from the warp map's comment columns (reference -> frame). Both are reported relative to
the plane nearest the engine's reference, so the comparison does not depend on either
convention for the shift.

Controls: (1) the guide registered against a copy of itself scaled by +2,000 ppm, rotated
by +1.0 mrad and shifted by (3.3, -2.1) px must read those values back; (2) the tile
residual rms after the fit is reported per plane (what one similarity leaves).
"""
import json
import pathlib
import re
import sys
import tempfile

import numpy as np
from scipy import ndimage

import raws

run = pathlib.Path(sys.argv[1])
guide_path, warp_path, out_path = sys.argv[2], sys.argv[3], sys.argv[4]
every = int(sys.argv[5]) if len(sys.argv) > 5 else 8
Q = 4            # working scale: quarter of the plane
GRID = (7, 10)   # tiles down, across
TS = 96          # tile size at quarter scale (384 plane px)


def green_plane(path):
    p = raws.planes(raws.load(path))
    return (p['G1'] + p['G2']) * 0.5


def prepare(g):
    small = ndimage.zoom(ndimage.gaussian_filter(g, Q * 0.5), 1 / Q, order=1)
    band = ndimage.gaussian_filter(small, 2.0) - ndimage.gaussian_filter(small, 7.0)
    return band.astype(np.float32)


def sharpness(g):
    """Where a wide-open plane is in focus: local energy of its fine detail, at quarter scale."""
    fine = ndimage.gaussian_filter(g, 0.8) - ndimage.gaussian_filter(g, 2.0)
    return ndimage.zoom(ndimage.gaussian_filter(fine ** 2, Q * 2.0), 1 / Q, order=1).astype(np.float32)


def tile_shift(a, b):
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa = np.fft.fft2((a - a.mean()) * win)
    fb = np.fft.fft2((b - b.mean()) * win)
    c = fa * np.conj(fb)
    r = np.fft.ifft2(c / (np.abs(c) + 1e-9 * np.abs(c).max() + 1e-12)).real
    r = ndimage.gaussian_filter(r, 0.8, mode='wrap')
    y, x = np.unravel_index(np.argmax(r), r.shape)
    peak = r[y, x]

    def sub(v, i):
        n = len(v)
        l, m, h = v[(i - 1) % n], v[i], v[(i + 1) % n]
        d = (l - h) / (2 * (l - 2 * m + h) - 1e-12)
        return ((i + d + n / 2) % n) - n / 2
    return sub(r[:, x], y), sub(r[y, :], x), float(peak / (np.abs(r).mean() + 1e-12))


def similarity(ref, mov, sharp=None, top=None):
    """Similarity taking `ref` coordinates to `mov` (plane px about the centre): scale-1,
    rotation, shift, and the tile residual rms. With `sharp` (the plane's own in-focus energy)
    only the `top` sharpest tiles vote: out-of-focus content of a wide-open frame does not sit
    where a similarity puts it (the pupil is vignetted off axis)."""
    h, w = ref.shape
    ys = np.linspace(TS // 2 + 4, h - TS // 2 - 4, GRID[0]).astype(int)
    xs = np.linspace(TS // 2 + 4, w - TS // 2 - 4, GRID[1]).astype(int)
    pts, disp, wt = [], [], []
    for cy in ys:
        for cx in xs:
            a = ref[cy - TS // 2:cy + TS // 2, cx - TS // 2:cx + TS // 2]
            b = mov[cy - TS // 2:cy + TS // 2, cx - TS // 2:cx + TS // 2]
            if a.std() < 1e-3 or b.std() < 1e-3:
                continue
            dy, dx, q = tile_shift(b, a)
            pts.append(((cx - w / 2) * Q, (cy - h / 2) * Q))
            disp.append((dx * Q, dy * Q))
            wt.append(q * min(a.std(), b.std()) if sharp is None else
                      float(sharp[cy - TS // 2:cy + TS // 2, cx - TS // 2:cx + TS // 2].mean()))
    pts, disp, wt = np.array(pts), np.array(disp), np.array(wt)
    floor = np.percentile(wt, 30) if sharp is None else np.sort(wt)[-min(top, len(wt))]
    keep = wt >= floor
    for _ in range(3):
        x, y = pts[keep, 0], pts[keep, 1]
        u, v = disp[keep, 0], disp[keep, 1]
        # u = g x - t y + tx ; v = t x + g y + ty
        A = np.zeros((2 * len(x), 4))
        A[0::2, 0], A[0::2, 1], A[0::2, 2] = x, -y, 1
        A[1::2, 0], A[1::2, 1], A[1::2, 3] = y, x, 1
        rhs = np.empty(2 * len(x))
        rhs[0::2], rhs[1::2] = u, v
        sol, *_ = np.linalg.lstsq(A, rhs, rcond=None)
        g, t, tx, ty = sol
        ru = disp[:, 0] - (g * pts[:, 0] - t * pts[:, 1] + tx)
        rv = disp[:, 1] - (t * pts[:, 0] + g * pts[:, 1] + ty)
        res = np.hypot(ru, rv)
        keep = (wt >= floor) & (res < max(1.0, 2.5 * np.median(res[keep])))
    return {'g_ppm': float(g * 1e6), 'rot_mrad': float(t * 1e3), 'tx': float(tx), 'ty': float(ty),
            'tiles': int(keep.sum()), 'residual_rms_px': float(np.sqrt(np.mean(res[keep] ** 2)))}


def refined(ref, mov, rounds=3, sharp=None, top=None):
    """`similarity` iterated: the moving image is resampled by the current estimate and the
    remainder measured, so the tiles compare like with like (removes most of the bias a
    scale difference inside a tile gives the first pass)."""
    h, w = ref.shape
    centre = np.array([h / 2, w / 2])
    g = t = tx = ty = 0.0
    fit = None
    for _ in range(rounds):
        A = np.array([[1 + g, t], [-t, 1 + g]])
        offset = centre - A @ centre + np.array([ty / Q, tx / Q])
        moved = bool(g or t or tx or ty)
        warped = ndimage.affine_transform(mov, A, offset=offset, order=1, mode='nearest') if moved else mov
        ws = None if sharp is None else (ndimage.affine_transform(sharp, A, offset=offset, order=1, mode='nearest') if moved else sharp)
        fit = similarity(ref, warped, ws, top)
        g += fit['g_ppm'] * 1e-6
        t += fit['rot_mrad'] * 1e-3
        tx += fit['tx']
        ty += fit['ty']
    return {'g_ppm': g * 1e6, 'rot_mrad': t * 1e3, 'tx': tx, 'ty': ty, 'tiles': fit['tiles'],
            'residual_rms_px': fit['residual_rms_px']}


def planes_of(run):
    last = {}
    for line in open(run / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e.get('event') != 'capture_buffered':
            continue
        d = e['data']
        r = d.get('response') or {}
        if not r.get('group_complete', True) or d.get('tier') not in (None, 'base', 0):
            continue
        files = sorted(r['files'], key=lambda f: f['member_index'])
        last[d['ordinal']] = {'ordinal': d['ordinal'], 'target': d['target'], 'file': files[0]['name']}
    return [last[k] for k in sorted(last)]


def engine_rows(path):
    rows, ref = {}, None
    for line in open(path):
        if line.startswith('reference '):
            ref = int(line.split()[1])
        m = re.match(r'(\d+) placed .*# g=([-+0-9.e]+) rot=([-+0-9.e]+) dx=([-+0-9.e]+) dy=([-+0-9.e]+)', line)
        if m:
            rows[int(m.group(1))] = {'g_ppm': float(m.group(2)) * 1e6, 'rot_mrad': float(m.group(3)) * 1e3}
    return rows, ref


guide = green_plane(guide_path)
gb = prepare(guide)
# Control 1: a planted similarity on the guide itself.
h, w = guide.shape
s, th = 1 + 2000e-6, 1.0e-3
c, sn = np.cos(th) * s, np.sin(th) * s
# output(y, x) = input(M^-1 (p - centre - shift) + centre): build the affine for ndimage.
M = np.array([[c, sn], [-sn, c]])  # (y, x) ordering of a rotation by th with scale
Minv = np.linalg.inv(M)
centre = np.array([h / 2, w / 2])
shift = np.array([-2.1, 3.3])
planted = ndimage.affine_transform(guide, Minv, offset=centre - Minv @ (centre + shift), order=1, mode='nearest')
control = refined(gb, prepare(planted))
del planted

engine, ref = engine_rows(warp_path)
planes = planes_of(run)
rows = []
with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/opps-2026-11-28') as tmp:
    picks = list(range(0, len(planes), every))
    if ref is not None and ref not in picks and ref < len(planes):
        picks.append(ref)
    for i in sorted(picks):
        p = planes[i]
        arw = raws.restore(run / (p['file'] + '.straw'), tmp)
        g = green_plane(arw)
        arw.unlink()
        band = prepare(g)
        fit = refined(gb, band)
        sharp_fit = refined(gb, band, sharp=sharpness(g), top=18)
        row = {'index': i, 'ordinal': p['ordinal'], 'focus': p['target'], 'guide': fit, 'guide_sharp_tiles': sharp_fit,
               'engine': engine.get(i)}
        rows.append(row)
        print(i, p['target'], 'all tiles g %+8.1f ppm rot %+6.3f mrad res %5.2f px (%d) | sharp tiles g %+8.1f rot %+6.3f res %5.2f (%d) | engine' % (
            fit['g_ppm'], fit['rot_mrad'], fit['residual_rms_px'], fit['tiles'],
            sharp_fit['g_ppm'], sharp_fit['rot_mrad'], sharp_fit['residual_rms_px'], sharp_fit['tiles']), engine.get(i), flush=True)
base = next((r for r in rows if r['index'] == ref), rows[len(rows) // 2])
for r in rows:
    r['guide_rel'] = {'g_ppm': r['guide']['g_ppm'] - base['guide']['g_ppm'], 'rot_mrad': r['guide']['rot_mrad'] - base['guide']['rot_mrad']}
    r['guide_sharp_rel'] = {'g_ppm': r['guide_sharp_tiles']['g_ppm'] - base['guide_sharp_tiles']['g_ppm'],
                            'rot_mrad': r['guide_sharp_tiles']['rot_mrad'] - base['guide_sharp_tiles']['rot_mrad']}
    if r['engine'] and base['engine']:
        r['engine_rel'] = {'g_ppm': r['engine']['g_ppm'] - base['engine']['g_ppm'], 'rot_mrad': r['engine']['rot_mrad'] - base['engine']['rot_mrad']}
pathlib.Path(out_path).write_text(json.dumps({'control_planted': {'g_ppm': 2000, 'rot_mrad': 1.0, 'tx': 3.3, 'ty': -2.1},
                                              'control_read': control, 'reference_index': ref, 'rows': rows}, indent=1))
print('control', json.dumps(control))
