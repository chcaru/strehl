"""Lane gate-windows, item 3: the witness master (A) against the windows-first master (B) of one stack, where groups
change fate and where they do not.

  python masters-gw.py <A master.tiff> <B master.tiff> <A result.depth.json> <counts.json> <out.json>

Tiles of 256 px on a 256 px grid, level (mean green) 5 to 60 % of A's 99.9th percentile, no value over 0.9 of A's
maximum. A tile "changes" when at least a quarter of its depth cells (the render's depth map, A's) have their in-focus
frame (rounded fractional index) among the groups that change fate (`counts.py`); "unchanged" when none does.

Per tile and channel (R, G, B), ring power of the mean-removed, Hann-windowed tile in the audit's bands 0.06-0.15,
0.15-0.30 and 0.30-0.50 cycles/px. Flat tiles: the quarter of all kept tiles with the least 0.15-0.30 power over
level^2 (ranked on A+B).

Read first, noise: the flat tiles, B over A per ring (median, bootstrap 95 % interval). Out of focus every plane is
folded there, so the flat tiles carry every group's noise, changed or not.
Detail at matched transfer: per arm, channel and ring, the flat tiles' power fitted as a + b * level (shot and read
noise); a tile's detail = its power less that fit; B over A, median over the class's tiles whose A detail is at least
three times its noise. Unchanged tiles are the control for the changed ones: the windows also change the residuals
of groups both estimators assemble.
Colour: the fringe, per textured tile the 0.15-0.50 power of red and of blue less green scaled to their means
(chroma detail), over level^2; B over A. And red's shift less green's between the masters (phase correlation,
1/100 px), rms over tiles: a fringe the rebuild moved shows as red moving against green.
How each can be fooled: structure on flat tiles reads as noise in both arms (the ratio cancels it only if the same);
a sharper picture raises chroma detail too (fringe and real colour are not separated); a rigid shift between masters
does not change ring power; few changed tiles make the median noisy (counts are reported).
"""
import json
import sys

import numpy as np
import tifffile

T = 256
RINGS = [(0.06, 0.15), (0.15, 0.30), (0.30, 0.50)]


def ring_masks():
    f = np.fft.fftfreq(T)
    r = np.hypot(*np.meshgrid(f, f, indexing='ij'))
    return [(r >= lo) & (r < hi) for lo, hi in RINGS], (r >= 0.15) & (r < 0.50)


MASKS, CHROMA = ring_masks()
HANN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)


def power(t, mask):
    t = t - t.mean()
    s = np.abs(np.fft.fft2(t * HANN)) ** 2
    return float(s[mask].sum())


def tile_stats(img, y, x):
    t = np.asarray(img[y:y + T, x:x + T, :3], np.float32)
    rings = [[power(t[..., c], m) for m in MASKS] for c in range(3)]
    m = t.reshape(-1, 3).mean(0)
    g = t[..., 1] / max(m[1], 1e-9)
    chroma = [power(t[..., c] / max(m[c], 1e-9) - g, CHROMA) for c in (0, 2)]
    return np.array(rings), m, chroma


def main(a_p, b_p, depth_p, counts_p, out_p):
    A = tifffile.memmap(a_p)
    B = tifffile.memmap(b_p)
    assert A.shape == B.shape, (A.shape, B.shape)
    H, W = A.shape[:2]
    dj = json.load(open(depth_p, encoding='utf-8'))
    dimg = tifffile.imread(str(__import__('pathlib').Path(depth_p).with_name(dj['image'])))
    focus, contrast = dimg[0], dimg[1]
    cell = dj['cell_plane_px'] * dj['plane_px_sensor_px']
    oy, ox = dj['analysis_origin_plane_px'][1] * dj['plane_px_sensor_px'], dj['analysis_origin_plane_px'][0] * dj['plane_px_sensor_px']
    counts = json.load(open(counts_p, encoding='utf-8'))
    changed = {r['frame'] for r in counts['changed']}
    g = np.asarray(A[::8, ::8, 1], np.float32)
    top = float(np.percentile(g, 99.9))
    amax = float(g.max())
    rows = []
    for y in range(0, H - T + 1, T):
        for x in range(0, W - T + 1, T):
            cy0, cx0 = (y - oy) // cell, (x - ox) // cell
            cy1, cx1 = (y + T - oy) // cell, (x + T - ox) // cell
            if cy0 < 0 or cx0 < 0 or cy1 > focus.shape[0] or cx1 > focus.shape[1]:
                continue
            fz = np.rint(focus[cy0:cy1, cx0:cx1]).astype(int).ravel()
            share = float(np.mean([f in changed for f in fz])) if fz.size else 0.0
            cls = 'changed' if share >= 0.25 else ('unchanged' if share == 0.0 else 'mixed')
            if cls == 'mixed':
                continue
            ta = np.asarray(A[y:y + T, x:x + T, 1], np.float32)
            lv = float(ta.mean())
            if not (0.05 * top <= lv <= 0.60 * top) or float(ta.max()) > 0.9 * amax:
                continue
            ra, ma, ca = tile_stats(A, y, x)
            rb, mb, cb = tile_stats(B, y, x)
            rows.append({'y': y, 'x': x, 'cls': cls, 'level': lv, 'ra': ra, 'rb': rb, 'ca': ca, 'cb': cb,
                         'rank': (ra[1, 1] + rb[1, 1]) / (2 * lv * lv)})
    out = {'master_shape': list(A.shape), 'changed_frames': sorted(changed), 'tiles_kept': len(rows)}
    rows.sort(key=lambda r: r['rank'])
    q = max(len(rows) // 4, 4)
    flat = rows[:q]
    rng = np.random.default_rng(0)

    def med_ci(v):
        v = np.array(v, float)
        if not len(v):
            return None
        bs = [np.median(rng.choice(v, len(v))) for _ in range(400)]
        return {'median': float(np.median(v)), 'ci95': [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], 'n': int(len(v))}

    # Noise first: the flat tiles (the quarter of all kept tiles with the least 0.15-0.30 power over level^2).
    out['noise_flat_B_over_A'] = {str(RINGS[k]): [med_ci([r['rb'][c, k] / r['ra'][c, k] for r in flat]) for c in range(3)]
                                  for k in range(3)}
    out['noise_flat_by_class'] = {cls: sum(1 for r in flat if r['cls'] == cls) for cls in ('changed', 'unchanged')}
    fits = {}
    for key in ('ra', 'rb'):
        lv = np.array([r['level'] for r in flat])
        Am = np.vstack([np.ones_like(lv), lv]).T
        for c in range(3):
            for k in range(3):
                fits[key, c, k] = np.linalg.lstsq(Am, np.array([r[key][c, k] for r in flat]), rcond=None)[0]
    det = {}
    for cls in ('unchanged', 'changed'):
        rs = [r for r in rows if r['cls'] == cls]
        d = {}
        for k in range(3):
            vals = []
            for c in range(3):
                ratios = []
                for r in rs:
                    na = fits['ra', c, k][0] + fits['ra', c, k][1] * r['level']
                    nb = fits['rb', c, k][0] + fits['rb', c, k][1] * r['level']
                    da, db = r['ra'][c, k] - na, r['rb'][c, k] - nb
                    if da >= 3 * max(na, 1e-30):
                        ratios.append(db / da)
                vals.append(med_ci(ratios))
            d[str(RINGS[k])] = vals
        tex = [r for r in rs if r['ra'][1, 1] - (fits['ra', 1, 1][0] + fits['ra', 1, 1][1] * r['level'])
               >= 3 * max(fits['ra', 1, 1][0] + fits['ra', 1, 1][1] * r['level'], 1e-30)]
        det[cls] = {'tiles': len(rs), 'detail_B_over_A_rgb': d,
                    'chroma_fringe_B_over_A_red_blue': [med_ci([r['cb'][i] / r['ca'][i] for r in tex]) for i in (0, 1)]}
    out['by_class'] = det
    # Red against green between the masters, on the changed textured tiles (or all textured if none).
    try:
        from skimage.registration import phase_cross_correlation
        tex_all = sorted([r for r in rows if r['cls'] == 'changed'], key=lambda r: -r['rank'])[:40]
        sh = []
        for r in tex_all:
            y, x = r['y'], r['x']
            ta = np.asarray(A[y:y + T, x:x + T, :3], np.float32)
            tb = np.asarray(B[y:y + T, x:x + T, :3], np.float32)
            s = []
            for c in (0, 1):
                a_, b_ = ta[..., c] - ta[..., c].mean(), tb[..., c] - tb[..., c].mean()
                d, _, _ = phase_cross_correlation(a_ * HANN, b_ * HANN, upsample_factor=100, normalization=None)
                s.append(d[::-1])
            sh.append(np.array(s[0]) - np.array(s[1]))
        sh = np.array(sh)
        out['red_less_green_shift_changed_tiles'] = {'n': int(len(sh)), 'rms_px': float(np.sqrt((sh ** 2).sum(1).mean())) if len(sh) else None,
                                                    'mean_px': sh.mean(0).tolist() if len(sh) else None}
    except ImportError:
        out['red_less_green_shift_changed_tiles'] = 'skimage missing'
    with open(out_p, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    def fmt(m):
        return None if m is None else '%.3f [%.3f, %.3f] n%d' % (m['median'], m['ci95'][0], m['ci95'][1], m['n'])
    print('tiles kept', len(rows), 'flat by class', out['noise_flat_by_class'])
    for k, v in out['noise_flat_B_over_A'].items():
        print('  noise flat', k, [fmt(m) for m in v])
    for cls, v in det.items():
        print(' ', cls, 'tiles', v['tiles'])
        for k, x in v['detail_B_over_A_rgb'].items():
            print('    detail', k, [fmt(m) for m in x])
        print('    chroma fringe R,B', [fmt(m) for m in v['chroma_fringe_B_over_A_red_blue']])
    print('red-green', out['red_less_green_shift_changed_tiles'])


if __name__ == '__main__':
    main(*sys.argv[1:6])
