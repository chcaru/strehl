"""Focus repeatability from the subject's own slope (second version: the ratio gauge).

The head's surface crosses the plane of focus at an angle, so the sharp strip of a frame moves sideways when
the focus position changes. Tag focus-repeat revisits 56500 after travelling below, above and far, and holds
two frames 6 units either side of it as the planted control.

Gauge. Fine-detail energy E(x) of one green lattice in cells of 8 photosites, averaged over a row band (384
photosites). Between a frame and the reference (the first 56500 frame, same exposure) the log ratio
R(x) = log E(x) - log E_ref(x) cancels the scene's texture and keeps the difference of the two focus
envelopes. For a Gaussian envelope of width w whose centre moved by s px, R is a straight line in x with
slope s / w^2, whatever the size of s. The slope is fitted per row band over cells well above the noise
floor, weighted by the reference's energy, and converted to lens focus units with a per-band constant from
the night's fine sweep (56400 and 56600 against 56500, same ISO and shutter).

The first version cross-correlated the profiles; the scene's own texture pinned its peak, and the planted
+-6 unit frames read +-1 (control failed). It is not used.

A whole-image translation t (px) moves the envelope with the scene and reads as focus. It is measured (phase
correlation) and removed with a per-band constant found by planting a 2 px translation on the reference.

Controls: (1) the frames commanded 6 units either side must read -6 and +6; (2) the planted translation must
be read back as 2 px; (3) linearity on the sweep: +-200 against +-100.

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


def profiles(e):
    nb = e.shape[0] // BAND
    return np.stack([e[b * BAND:(b + 1) * BAND].mean(0) for b in range(nb)])     # bands, cells


def ratio_slopes(p_ref, p):
    """Per band: slope of log(E / E_ref) against x (per photosite), over cells where both exceed 4x the band's
    noise floor (its 10th percentile), weighted by the reference energy. -> slopes, cells used."""
    out, used = [], []
    x = (np.arange(p_ref.shape[1]) + 0.5) * CELL * 2
    for a, b in zip(p_ref, p):
        floor = np.percentile(a, 10)
        k = (a > 4 * floor) & (b > 4 * floor)
        if k.sum() < 40:
            out.append(np.nan)
            used.append(int(k.sum()))
            continue
        r = np.log(b[k] - floor) - np.log(a[k] - floor)
        w = a[k]
        xm = (w * x[k]).sum() / w.sum()
        rm = (w * r).sum() / w.sum()
        out.append(float((w * (x[k] - xm) * (r - rm)).sum() / (w * (x[k] - xm) ** 2).sum()))
        used.append(int(k.sum()))
    return np.array(out), np.array(used)


def translation(a, b):
    """Whole-frame translation of b against a in photosites (x, y): phase correlation of a 1024-sample window of
    the green lattice over the head. Positive x: b's content sits at larger x."""
    n = 1024
    h, w = a.shape
    ys, xs = (h - n) // 2, max(0, min(w - n, int(w * 0.72) - n // 2))
    wa, wb = a[ys:ys + n, xs:xs + n], b[ys:ys + n, xs:xs + n]
    win = np.outer(np.hanning(n), np.hanning(n))
    fa = np.fft.rfft2((wa - wa.mean()) * win)
    fb = np.fft.rfft2((wb - wb.mean()) * win)
    c = np.conj(fa) * fb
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
    return 2 * dx, 2 * dy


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


def planted_translation(g):
    """What 1 px of translation does to the gauge, per band (R slope per px), and what the phase correlation
    reads for a planted 2 px."""
    rolled = np.roll(g, 1, axis=1)                                     # content moves to larger x by 2 px
    s, _ = ratio_slopes(profiles(energy(g)), profiles(energy(rolled)))
    return s / 2.0, translation(g, rolled)[0]


def calibrate():
    """Per row band: slope of R per focus unit (k), from the fine sweep's +-100 frames about 56500, with each
    frame's own translation against 56500 removed first; the +-200 frames give the linearity check."""
    fr_ = {q: (f, n) for f, n, q in frames_of('fine')}
    want = [56300, 56400, 56500, 56600, 56700]
    gs = [green(*fr_[p]) for p in want]
    ps = [profiles(energy(g)) for g in gs]
    per_px, read = planted_translation(gs[2])
    tx = np.array([translation(gs[2], g)[0] for g in gs])
    sl = np.array([ratio_slopes(ps[2], p)[0] for p in ps]) - tx[:, None] * per_px[None, :]   # frames, bands
    x = np.array(want, float) - 56500
    k1 = (sl[1] * x[1] + sl[3] * x[3]) / (x[1] ** 2 + x[3] ** 2)
    lin = (sl[0] / x[0] + sl[4] / x[4]) / 2 / k1
    return k1, lin, tx, read


def main():
    k, lin, tx_sweep, read = calibrate()
    print('R slope per focus unit by row band (x1e6):', ' '.join('%.1f' % (v * 1e6) for v in k))
    print('linearity, +-200 over +-100 (1 = linear):', ' '.join('%.2f' % v for v in lin))
    print('translation of the sweep frames against 56500, px x:', ' '.join('%.2f' % v for v in tx_sweep))
    print('control: planted 2 px translation read as %.2f px' % read)
    use = (np.abs(k) > 0.5 * np.nanmax(np.abs(k))) & (np.abs(lin - 1) < 0.25)
    print('bands used:', int(use.sum()), 'of', len(k), np.flatnonzero(use).tolist())
    frames = frames_of('focus-repeat')
    positions = [q for _, _, q in frames]
    gs = [green(f, n) for f, n, _ in frames]
    ps = [profiles(energy(g)) for g in gs]
    per_px, read0 = planted_translation(gs[0])
    print('focus units read per px of translation, by band:', ' '.join('%.2f' % v for v in per_px / k))
    out = []
    wts = np.where(use, np.abs(k), 0.0)
    for i, (pos, p, g) in enumerate(zip(positions, ps, gs)):
        s, n = ratio_slopes(ps[0], p)
        tx, ty = translation(gs[0], g)
        raw = s / k
        cor = (s - tx * per_px) / k
        ok = (wts > 0) & np.isfinite(cor)
        est = float((cor[ok] * wts[ok]).sum() / wts[ok].sum())
        est_raw = float((raw[ok] * wts[ok]).sum() / wts[ok].sum())
        se = float(np.sqrt((wts[ok] * (cor[ok] - est) ** 2).sum() / wts[ok].sum() / max(1, ok.sum() - 1)))
        out.append({'index': i, 'position': pos, 'previous': positions[i - 1] if i else None, 'focus_units': est,
                    'se_units': se, 'uncorrected_units': est_raw, 'translation_px': [round(tx, 3), round(ty, 3)],
                    'level_ratio': round(float(np.median(g)) / float(np.median(gs[0])), 4)})
    print('%3s %6s %9s %10s %8s %6s %12s %18s %7s' % ('i', 'pos', 'from', 'commanded', 'units', 'se', 'uncorrected', 'translation px', 'level'))
    for o in out:
        print('%3d %6d %9s %10d %8.2f %6.2f %12.2f %18s %7.4f' % (
            o['index'], o['position'], o['previous'], o['position'] - 56500, o['focus_units'], o['se_units'],
            o['uncorrected_units'], o['translation_px'], o['level_ratio']))
    rep = [o['focus_units'] for o in out if o['position'] == 56500]
    print('56500 revisited %d times: sd %.2f units, range %.2f..%.2f' % (len(rep), float(np.std(rep)), min(rep), max(rep)))
    if len(sys.argv) > 1:
        pathlib.Path(sys.argv[1]).write_text(json.dumps(
            {'r_slope_per_unit_by_band': k.tolist(), 'linearity': lin.tolist(), 'bands_used': np.flatnonzero(use).tolist(),
             'r_slope_per_px_translation': per_px.tolist(), 'planted_translation_read_px': read0, 'frames': out},
            indent=1) + '\n')


if __name__ == '__main__':
    main()
