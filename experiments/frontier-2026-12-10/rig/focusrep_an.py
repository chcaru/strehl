"""Focus repeatability from the subject's own slope.

The head's surface crosses the plane of focus at an angle (about 1.3 focus units a photosite), so the sharp
strip of a frame moves sideways when the focus position changes. Tag focus-repeat revisits 56500 from below,
from above and from far, and holds two frames 6 units either side of it as the calibration.

For every frame: fine-detail energy of one green lattice (difference of two box blurs, squared, summed) in
cells of CELL x CELL photosites. The sharp strip's place along each row band of cells is where the energy
profile across x peaks. Between a frame and the reference (the first 56500 frame) the profile's shift is read
by cross-correlating log energy across x per row band. The strip's movement per focus unit is the subject's
slope in that band and is calibrated per band on the night's fine sweep (56300..56700, step 100); a frame's
focus error is the slope-weighted mean over bands, in focus units.

Controls: (1) the frames commanded 6 units either side must read -6 and +6; (2) image translation does
not move the reading by more than its own size (a 0.3 px drift is 0.4 units): the frame-to-frame translation
is measured too (phase correlation of the half-resolution green) and reported beside it.

    python focusrep_an.py [out.json]
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure as M  # noqa: E402

REG = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')
CELL = 4           # green-lattice samples a cell (8 photosites)
BAND = 48          # cells a row band (384 photosites)


def energy(g):
    d = ndimage.uniform_filter(g, 3) - ndimage.uniform_filter(g, 9)
    e = d * d
    h, w = e.shape[0] // CELL * CELL, e.shape[1] // CELL * CELL
    return e[:h, :w].reshape(h // CELL, CELL, w // CELL, CELL).mean((1, 3))


def shift_1d(a, b, span=40):
    """Shift of profile b against a (cells; positive: b's structure sits at larger x), parabola at the peak."""
    a = a - a.mean()
    b = b - b.mean()
    best = []
    for s in range(-span, span + 1):
        if s >= 0:
            x, y = a[:len(a) - s], b[s:]
        else:
            x, y = a[-s:], b[:len(b) + s]
        best.append(float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-30)))
    best = np.array(best)
    i = int(best.argmax())
    if 0 < i < len(best) - 1:
        y0, y1, y2 = best[i - 1], best[i], best[i + 1]
        den = y0 - 2 * y1 + y2
        frac = 0.5 * (y0 - y2) / den if den != 0 else 0.0
    else:
        frac = 0.0
    return (i - span + frac), float(best.max())


def translation(a, b):
    """Whole-frame translation of b against a in green-lattice samples (phase correlation, centre crop)."""
    n = 1024
    h, w = a.shape
    ys, xs = (h - n) // 2, int(w * 0.72) - n // 2      # the head: right of centre
    xs = max(0, min(w - n, xs))
    wa = a[ys:ys + n, xs:xs + n]
    wb = b[ys:ys + n, xs:xs + n]
    win = np.outer(np.hanning(n), np.hanning(n))
    fa = np.fft.rfft2((wa - wa.mean()) * win)
    fb = np.fft.rfft2((wb - wb.mean()) * win)
    c = fa * np.conj(fb)
    r = np.fft.irfft2(c / (np.abs(c) + 1e-9), s=(n, n))
    iy, ix = np.unravel_index(int(r.argmax()), r.shape)

    def sub(v, i, m):
        y0, y1, y2 = v[(i - 1) % m], v[i], v[(i + 1) % m]
        den = y0 - 2 * y1 + y2
        return 0.5 * (y0 - y2) / den if den != 0 else 0.0
    dy = iy + sub(r[:, ix], iy, n)
    dx = ix + sub(r[iy, :], ix, n)
    if dy > n / 2:
        dy -= n
    if dx > n / 2:
        dx -= n
    return -dx, -dy


def frames_of(tag):
    """-> list of (folder, frame name, position) in capture order, over every run registered under the tag."""
    reg = json.loads(REG.read_text())['captures']
    rows = [r for r in reg if r['tag'] == tag]
    assert rows, 'no capture registered under ' + tag
    out = []
    for r in rows:
        names = sorted(p.name[:-len('.straw')] if p.name.endswith('.straw') else p.name
                       for p in pathlib.Path(r['folder']).iterdir() if '.ARW' in p.name)
        assert len(names) == len(r['positions']), (r['folder'], len(names), len(r['positions']))
        out += [(r['folder'], n, q) for n, q in zip(names, r['positions'])]
    return out


def green(folder, name):
    return M.load(folder, name)['cfa'].astype(np.float32)[0::2, 1::2] - 512.0


def band_shifts(e_ref, e):
    nb = e_ref.shape[0] // BAND
    sh, cc = [], []
    for b in range(nb):
        pa = np.log(e_ref[b * BAND:(b + 1) * BAND].mean(0) + 1.0)
        pb = np.log(e[b * BAND:(b + 1) * BAND].mean(0) + 1.0)
        s, c = shift_1d(pa, pb)
        sh.append(s * CELL * 2)     # photosites
        cc.append(c)
    return np.array(sh), np.array(cc)


def calibrate():
    """px of strip movement per focus unit, per row band, from the night's fine sweep (single RAWs, step 100)
    around 56500. The slope is the subject's (how steeply the surface crosses the plane of focus in that
    band), so it holds for later frames of the same framing."""
    fr_ = {q: (f, n) for f, n, q in frames_of('fine')}
    want = [56300, 56400, 56500, 56600, 56700]
    en = [energy(green(*fr_[p])) for p in want]
    sh = np.array([band_shifts(en[2], e)[0] for e in en])            # frames x bands
    x = np.array(want, float) - 56500
    slope = (x[:, None] * sh).sum(0) / (x * x).sum()
    resid = sh - x[:, None] * slope[None, :]
    return slope, np.sqrt((resid ** 2).mean(0))


def main():
    slope, res = calibrate()
    print('px a focus unit by row band:', ' '.join('%.3f' % v for v in slope))
    print('fit residual px by row band:', ' '.join('%.1f' % v for v in res))
    use = np.abs(slope) > 0.25
    print('bands used:', int(use.sum()), 'of', len(slope))
    frames = frames_of('focus-repeat')
    positions = [q for _, _, q in frames]
    greens, en = [], []
    for folder, nm, q in frames:
        g = green(folder, nm)
        greens.append(g)
        en.append(energy(g))
        print('read', pathlib.Path(folder).name, nm, q, 'median green %.0f' % float(np.median(g)), flush=True)
    ref = 0
    lvl = [float(np.median(g)) for g in greens]
    out = []
    for i, (pos, e) in enumerate(zip(positions, en)):
        sh, cc = band_shifts(en[ref], e)
        keep = use & (cc > 0.6)
        units = sh[keep] / slope[keep]
        w = slope[keep] ** 2
        est = float((units * w).sum() / w.sum()) if keep.any() else float('nan')
        se = float(np.sqrt((w * (units - est) ** 2).sum() / w.sum() / max(1, keep.sum() - 1))) if keep.sum() > 1 else float('nan')
        tx, ty = translation(greens[ref], greens[i])
        out.append({'index': i, 'position': pos, 'previous': positions[i - 1] if i else None,
                    'focus_units': est, 'se_units': se, 'bands_used': int(keep.sum()),
                    'translation_px': [round(2 * tx, 3), round(2 * ty, 3)], 'level_ratio': round(lvl[i] / lvl[ref], 4)})
    print('%3s %6s %9s %8s %6s %10s %18s %7s' % ('i', 'pos', 'from', 'units', 'se', 'commanded', 'translation px', 'level'))
    for o in out:
        print('%3d %6d %9s %8.2f %6.2f %10d %18s %7.4f' % (
            o['index'], o['position'], o['previous'], o['focus_units'], o['se_units'], o['position'] - 56500,
            o['translation_px'], o['level_ratio']))
    rep = [o['focus_units'] for o in out if o['position'] == 56500]
    print('56500 revisited %d times: rms %.2f units about the first, spread (sd) %.2f, range %.2f..%.2f' % (
        len(rep), float(np.sqrt(np.mean(np.square(rep)))), float(np.std(rep)), min(rep), max(rep)))
    if len(sys.argv) > 1:
        pathlib.Path(sys.argv[1]).write_text(json.dumps(
            {'px_per_unit_by_band': slope.tolist(), 'fit_residual_px': res.tolist(), 'frames': out}, indent=1) + '\n')


if __name__ == '__main__':
    main()
