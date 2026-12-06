"""Survey 2, A15: does the restoration's one diffraction cutoff hold by direction and over the field?

  python a15-cutoff-split.py <dump.json> [<dump.json> ...] [--null 200]

Each dump is a render's STREHL_OPTICAL_RESTORE_DUMP (tile_records carry, per tile, its position and
its reference frames' signal spectrum radially and in four direction sectors: 0, 45, 90 and 135
degrees, `SpectrumSum::sector_terms`). The estimator is a port of strehl-core's
`fit_cutoff_joint` (one green cutoff, channels tied by nominal wavelength, own slope and amplitude
per channel, cube-root domain, 0.20-0.49 cycles/px); the port must reproduce the render's own fit
on the summed spectrum (printed first) before any split is read.

Splits, each fitted on the mean of its tiles' spectra:
  * direction: sector 0 against 90 (horizontal against vertical frequencies), 45 against 135.
    Pairs share the photosite and resampling responses, so the model's radial approximation of
    them cancels inside a pair; across pairs it does not, so 0/90 is not compared with 45/135;
  * astigmatism: per tile, the sector nearest its direction from the frame centre (radial) against
    the perpendicular one (tangential), tiles beyond 0.3 of the half-diagonal only;
  * field: tiles in thirds of distance from the centre, radially.
Null for every split: the same tiles split at random into two groups of the same sizes, refitted
--null times; a split's difference counts only outside the null's central 95 %.
"""
import json
import math
import sys

import numpy as np

WL = (0.600, 0.535, 0.465)


def mtf(s):
    s = np.clip(s, 0, 1)
    return (2 / math.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def sinc(x):
    return np.sinc(x)


def joint(centres, signals):
    """Port of strehl-core fit_cutoff_joint -> (fc_g, summed relative residual)."""
    fit = (centres > 0.20) & (centres < 0.49)
    f = centres[fit]
    cubes = [np.cbrt(np.maximum(np.asarray(s)[fit], 0)) for s in signals]
    alphas = 0.1 * np.arange(41)
    slope = f[None, :] ** (-alphas[:, None])                    # (41, n)
    best = (math.inf, 0.0)
    for a in range(126):
        fg = 0.40 + 0.004 * a
        total = 0.0
        for c, cube in enumerate(cubes):
            fc = fg * WL[1] / WL[c]
            base = (mtf(f / fc) * sinc(f)) ** 2
            m = np.cbrt(slope * base[None, :])
            mm = np.maximum((m * m).sum(1), 1e-30)
            k = (m * cube[None, :]).sum(1) / mm
            power = max(float((cube * cube).sum()), 1e-300)
            r = ((cube[None, :] - k[:, None] * m) ** 2).sum(1) / power
            total += float(r.min())
        if total < best[0]:
            best = (total, fg)
    return best[1], best[0]


def fit_mean(tiles, key, sector=None):
    sig = []
    for c in range(3):
        if sector is None:
            rows = [t['channels'][c][key] for t in tiles]
        else:
            rows = [t['channels'][c][key][s] for t, s in zip(tiles, sector)]
        sig.append(np.mean(np.array(rows, dtype=np.float64), 0))
    return sig


def main():
    paths = [a for a in sys.argv[1:] if a.endswith('.json')]
    nnull = int(sys.argv[sys.argv.index('--null') + 1]) if '--null' in sys.argv else 200
    rng = np.random.default_rng(15)
    for path in paths:
        d = json.load(open(path))
        centres = np.array(d['centres'])
        tiles = [t for t in d['tile_records'] if not t['hot']]
        print(f'== {path}: {len(tiles)} tiles used ({len(d["tile_records"])} recorded)')
        summed = [np.array(d['channels'][c]['ref_signal']) for c in range(3)]
        print('  port on the render\'s summed spectrum: green %.3f (residual %.4f)' % joint(centres, summed))
        print('  port on the mean of tile spectra:      green %.3f (residual %.4f)' % joint(centres, fit_mean(tiles, 'ref_signal')))
        xs = np.array([t['x0'] for t in tiles], float)
        ys = np.array([t['y0'] for t in tiles], float)
        # Tile origins are plane px of the analysis domain, a tile 128 plane px (the merge's TILE / 2);
        # the frame's centre is taken as the middle of the plane (4752 x 3168 on the A7CR), which the
        # in-focus tiles need not span.
        cx, cy = 4752 / 2, 3168 / 2
        dx, dy = xs + 64 - cx, ys + 64 - cy
        rad = np.hypot(dx, dy) / math.hypot(cx, cy)
        ang = np.degrees(np.arctan2(dy, dx)) % 180
        radial = (np.round(ang / 45).astype(int)) % 4
        tangential = (radial + 2) % 4

        def null(n_a, idx):
            diffs = []
            for _ in range(nnull):
                p = rng.permutation(idx)
                a, b = [tiles[i] for i in p[:n_a]], [tiles[i] for i in p[n_a:]]
                diffs.append(joint(centres, fit_mean(a, 'ref_signal'))[0] - joint(centres, fit_mean(b, 'ref_signal'))[0])
            return np.percentile(diffs, [2.5, 97.5])

        out = {}
        # direction: whole-tile-set sector fits
        sec = {s: joint(centres, fit_mean(tiles, 'ref_signal_sectors', [s] * len(tiles)))[0] for s in range(4)}
        print('  by direction sector: 0 deg %.3f, 45 %.3f, 90 %.3f, 135 %.3f' % (sec[0], sec[1], sec[2], sec[3]))
        # a direction null: the same sector fitted on random halves of the tiles (tile sampling noise)
        for s_a, s_b in ((0, 2), (1, 3)):
            diffs = []
            for _ in range(nnull // 2):
                p = rng.permutation(len(tiles))
                half = [tiles[i] for i in p[:len(tiles) // 2]]
                rest = [tiles[i] for i in p[len(tiles) // 2:]]
                diffs.append(joint(centres, fit_mean(half, 'ref_signal_sectors', [s_a] * len(half)))[0]
                             - joint(centres, fit_mean(rest, 'ref_signal_sectors', [s_a] * len(rest)))[0])
            lo, hi = np.percentile(diffs, [2.5, 97.5])
            print('    %d - %d deg: %+.3f; one sector on random halves of the tiles differs %+.3f to %+.3f'
                  % (45 * s_a, 45 * s_b, sec[s_a] - sec[s_b], lo, hi))
        # astigmatism
        far = rad > 0.3
        tf = [t for t, k in zip(tiles, far) if k]
        if len(tf) >= 16:
            r_fit = joint(centres, fit_mean(tf, 'ref_signal_sectors', radial[far]))[0]
            t_fit = joint(centres, fit_mean(tf, 'ref_signal_sectors', tangential[far]))[0]
            diffs = []
            for _ in range(nnull // 2):
                flip = rng.random(len(tf)) < 0.5
                a_s = np.where(flip, tangential[far], radial[far])
                b_s = np.where(flip, radial[far], tangential[far])
                diffs.append(joint(centres, fit_mean(tf, 'ref_signal_sectors', a_s))[0]
                             - joint(centres, fit_mean(tf, 'ref_signal_sectors', b_s))[0])
            lo, hi = np.percentile(diffs, [2.5, 97.5])
            print('  astigmatism (%d tiles past 0.3 of the half-diagonal): radial %.3f, tangential %.3f, '
                  'difference %+.3f; radial/tangential swapped per tile at random %+.3f to %+.3f'
                  % (len(tf), r_fit, t_fit, r_fit - t_fit, lo, hi))
        # field thirds
        edges = np.percentile(rad, [0, 33.3, 66.7, 100])
        groups = [np.nonzero((rad >= edges[i]) & (rad <= edges[i + 1]))[0] for i in range(3)]
        fits = []
        for i, g in enumerate(groups):
            fg = joint(centres, fit_mean([tiles[j] for j in g], 'ref_signal'))[0]
            fits.append(fg)
            print('  field third %d (radius %.2f-%.2f of the half-diagonal, %d tiles): green %.3f'
                  % (i + 1, edges[i], edges[i + 1], len(g), fg))
        idx = np.concatenate([groups[0], groups[2]])
        lo, hi = null(len(groups[0]), idx)
        print('    inner - outer third %+.3f; the same tiles split at random %+.3f to %+.3f'
              % (fits[0] - fits[2], lo, hi))


main()
