"""The white paper's frames: light in lux, evenness, bands, steadiness. Reads frames, writes a table and one picture.

    python -X faulthandler -B paper-measure.py OUT_DIR BRACKET_FOLDER MAIN_FOLDER

Bands: the row means of the greens in a short frame over those of the repeats' mean (the paper's shade and texture cancel),
less a fourth-order curve, windowed, Fourier transformed. The line is the largest amplitude at 9 to 15 cycles over the frame
(120 Hz through a read-out near 0.1 s); the floor is the 95th percentile of the amplitudes at 18 to 60 cycles.
Inputs that must read: a planted 1 % wave (found) and one repeat over another (nothing found).
"""
import json
import os
import pathlib
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, zoom

os.environ.setdefault('JAV_BASE', 'C:/strehl-scratch/impl/qf-sternocera/measure')
pathlib.Path(os.environ['JAV_BASE']).mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paper  # noqa: E402

WHITE = 16383
GAIN, SAT_E, HSAT = 0.400, 37120.0, 0.78        # the proposal's constants (calc.py): DN per electron, saturation, lx s
F_WORK, T_LENS, T_POL, HALF = 15.1, 0.9, 0.47, 0.5       # HALF: the proposal's own further factor, not explained there


def load(path):
    """{colour: DN over black}, half-size planes."""
    img, black, pat, desc = paper.decode(path)
    out = {}
    for y in (0, 1):
        for x in (0, 1):
            c = desc[pat[y, x]]
            c += '2' if c + '1' in out else '1'
            out[c] = img[y::2, x::2].astype(np.float32) - np.float32(black[pat[y, x]])
    return out


def green(p):
    return (p['G1'] + p['G2']) / 2


def line(rows, ref):
    """(amplitude, cycles over the frame, floor) in parts of the level."""
    r = rows / ref
    y = np.linspace(-1, 1, len(r))
    r = r / np.polyval(np.polyfit(y, r, 4), y) - 1
    w = np.hanning(len(r))
    n = 8 * len(r)
    a = np.abs(np.fft.rfft(r * w, n)) * 2 / w.sum()
    k = np.arange(len(a)) * len(r) / n
    near = (k >= 9) & (k <= 15)
    i = np.argmax(np.where(near, a, 0))
    return float(a[i]), float(k[i]), float(np.percentile(a[(k >= 18) & (k <= 60)], 95))


def main(out, bracket, main_):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fr = [(c, p) for c, p in paper.frames(main_)]
    code = fr[0][0]
    t = paper.OPTIONS[code]
    t_true = 2 ** (round(3 * np.log2(t)) / 3)       # the camera's times are thirds of a stop
    same = [p for c, p in fr if c == code]
    P = [load(p) for p in same]
    res = {'time_s': t, 'true_time_s': t_true, 'full_dn': WHITE - 512}
    ref = {c: np.mean([p[c] for p in P[:3]], axis=0) for c in P[0]}
    h, w = ref['G1'].shape
    mid = (slice(int(.45 * h), int(.55 * h)), slice(int(.45 * w), int(.55 * w)))

    res['levels'] = {c: {'mean': float(v.mean()), 'middle': float(v[mid].mean()),
                         'share_pinned': float((v >= WHITE - 514).mean())} for c, v in ref.items()}
    # steadiness: whole-frame green and blue against the first
    res['against_first_percent'] = {c: [round(100 * (float(p[c].mean() / P[0][c].mean()) - 1), 3) for p in P] for c in P[0]}
    # the gain from pairs of repeats, in the middle: variance of the difference over twice the level
    a, b = P[0]['G1'][mid], P[1]['G1'][mid]
    b = b * (a.mean() / b.mean())
    res['gain_from_pair_dn_per_e'] = float(((a - b).var() / 2 - 1.334 ** 2) / a.mean())

    # evenness on the greens, low-passed at 128 photosites
    g = gaussian_filter((ref['G1'] + ref['G2']) / 2, 64, mode='nearest')
    y, x = np.unravel_index(g.argmax(), g.shape)
    y0, x0 = np.unravel_index(g.argmin(), g.shape)
    s = h // 20
    corners = [float(g[a_, b_].mean()) for a_ in (slice(0, s), slice(-s, None)) for b_ in (slice(0, s), slice(-s, None))]
    res['evenness'] = {
        'brightest_over_darkest': float(g.max() / g.min()), 'brightest_at_xy': [int(2 * x), int(2 * y)],
        'darkest_at_xy': [int(2 * x0), int(2 * y0)], 'centre_over_corner_mean': float(g[mid].mean() / np.mean(corners)),
        'corners_over_centre_tl_tr_bl_br': [round(c / float(g[mid].mean()), 3) for c in corners],
        'p5_p95_over_median': [round(float(v / np.median(g)), 3) for v in np.percentile(g, (5, 95))],
        'edges_over_centre_l_r_t_b': [round(float(v.mean() / g[mid].mean()), 3) for v in (g[:, :s], g[:, -s:], g[:s], g[-s:])]}
    res['colour_map_red_over_blue_range'] = [round(float(v), 3) for v in np.percentile(
        gaussian_filter(ref['R1'], 64) / gaussian_filter(ref['B1'], 64), (1, 50, 99))]

    # bands
    rr = green(ref).mean(axis=1)
    bands = {}
    for c, p in fr[3:-1]:
        v = green(load(p))
        amp, cyc, floor = line(v.mean(axis=1), rr)
        bands['1/%d' % round(1 / {65596: 1 / 60, 65786: 1 / 250, 66536: 1 / 1000}[c])] = {
            'amplitude_percent': round(100 * amp, 3), 'cycles': round(cyc, 2), 'floor_percent': round(100 * floor, 3),
            'level_dn': round(float(v.mean()), 2)}
    one = line(green(P[0]).mean(axis=1), green(P[1]).mean(axis=1))
    bands['null, repeat 1 over repeat 2'] = {'amplitude_percent': round(100 * one[0], 3), 'floor_percent': round(100 * one[2], 3)}
    n = np.arange(h)
    planted = line(green(P[0]).mean(axis=1) * (1 + 0.01 * np.sin(2 * np.pi * 12.5 * n / h)), green(P[1]).mean(axis=1))
    bands['1 percent planted on repeat 1 at 12.5 cycles'] = {'amplitude_percent': round(100 * planted[0], 3), 'cycles': round(planted[1], 2)}
    # one ripple seen through each opening time: |sin(pi f t) / (pi f t)| at 120 Hz, the time a power of two
    bands['ripple_of_the_light_percent'] = {k: round(bands[k]['amplitude_percent'] / abs(float(np.sinc(120 * t_))), 2)
                                            for k, t_ in (('1/60', 1 / 64), ('1/250', 1 / 256), ('1/1000', 1 / 1024))}
    res['bands'] = bands

    # the bracket: is the camera linear in time here?
    res['bracket_green_dn_per_s'] = [[paper.OPTIONS[c], round(float(np.median(green(load(p)))) /
                                      2 ** (round(3 * np.log2(paper.OPTIONS[c])) / 3), 2)] for c, p in paper.frames(bracket)]

    # light at the subject, as the proposal does it (green, the frame's middle and its mean)
    lux = {}
    for where, dn in (('middle', float(green(ref)[mid].mean())), ('mean', float(green(ref).mean()))):
        rate = dn / GAIN / t_true
        lux[where] = {'green_e_per_s': round(rate)}
        for R in (0.75, 0.85, 0.95):
            for name, k in (('as the proposal', T_LENS * T_POL * HALF), ('polariser counted once', T_LENS * T_POL),
                            ('no polariser on the lens', T_LENS)):
                lux[where]['R %.2f, %s' % (R, name)] = round(rate / SAT_E * HSAT * 4 * F_WORK ** 2 / (R * k))
    res['lux'] = lux
    (out / 'paper.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    m = zoom(g, 1 / 8, order=1) / g[mid].mean()
    fig, ax = plt.subplots(figsize=(7.2, 4.9), dpi=130)
    im = ax.imshow(m, cmap='gray', extent=(0, 2 * w, 2 * h, 0))
    cs = ax.contour(np.linspace(0, 2 * w, m.shape[1]), np.linspace(0, 2 * h, m.shape[0]), m, 8, colors='#c04010', linewidths=0.8)
    ax.clabel(cs, fmt='%.2f', fontsize=7)
    ax.plot(2 * x, 2 * y, '+', color='#c04010', ms=11)
    ax.set_title('White paper, green light, smoothed. 1.00 is the middle; + is the brightest place', fontsize=9)
    ax.tick_params(labelsize=7)
    fig.colorbar(im, ax=ax, shrink=0.8).ax.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(out / 'paper-evenness.png')


if __name__ == '__main__':
    main(*sys.argv[1:])
