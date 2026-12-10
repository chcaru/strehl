"""Optics lane, part 3: two apertures compared as finished pictures (the product stack twice).

  python product_pair.py <out.json> <crop folder> <ref>=<dump.json>=<off master>=<restored master> <arm>=<dump.json>=<off master>=<restored master>

Each aperture was rendered twice from the same capture: defaults with STREHL_OPTICAL_RESTORE_DUMP,
and STREHL_OPTICAL_RESTORE=off. Per aperture, green:

  * from the dump, on the restoration's usable in-focus tiles: the merged picture's signal and
    noise spectra (the engine's own half-stack measurement) and the reference frames' signal,
    summed into 0.02 rings;
  * from the two masters, on the same tiles (512 px of the master each): the restoration's power
    gain by ring, the median over tiles of restored / unrestored ring power (delivered.py's
    method: one filter a channel, so the ratio is its gain on signal and noise alike);
  * restored signal = merged signal x gain, restored noise = merged noise x gain, by ring.

Then arm over reference by ring: merged signal, merged signal-to-noise, the gain each restoration
applied, restored signal, restored noise; and the restored noise summed over 0.30-0.50 cycles/px.
Tiles: those of the same origin usable in both dumps when there are at least 8, else each dump's
own (said in the output).

How it is fooled. A linear filter does not change a ring's signal-to-noise, so "restored signal"
and "restored noise" only say how each picture was rendered; the merged signal-to-noise ratio is
the information. The dump's noise is measured on half-stacks of the fold, not on the restored
picture: the noise gate and the glint carry act after it. The two stacks were captured about 20
minutes apart; the tiles hold the same patch only as far as the subject and the framing held still. Ground
tiles (the 40 darkest 512-px tiles of each restored master) give the restored noise where there
is no subject, in the master's own linear units.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import delivered as dv  # noqa: E402

T = dv.T


def rings_from_dump(v, centres):
    """72 bins of 0.01 -> the 24 rings of 0.02 from 0.02 to 0.50."""
    v = np.asarray(v, float)
    out = np.zeros(24)
    for r in range(24):
        m = (centres >= dv.EDGES[r]) & (centres < dv.EDGES[r + 1])
        out[r] = v[m].sum()
    return out


def abs_ring_power(t):
    F = np.abs(np.fft.fft2((t - t.mean()) * dv.WIN)) ** 2
    return np.array([F[(dv.RING == r) & ~dv.AXIS].mean() for r in range(24)])


def main():
    out, crops = sys.argv[1], pathlib.Path(sys.argv[2])
    specs = [s.split('=', 3) for s in sys.argv[3:5]]
    D = {lab: json.load(open(dump)) for lab, dump, _, _ in specs}
    tiles = {lab: {(t['x0'] * 2, t['y0'] * 2): t for t in D[lab]['tile_records'] if not t['hot']} for lab in D}
    (ra, _, _, _), (rb, _, _, _) = specs
    both = sorted(set(tiles[ra]) & set(tiles[rb]))
    shared = len(both) >= 8
    print('usable tiles: %s %d, %s %d, same origin in both %d -> %s' % (
        ra, len(tiles[ra]), rb, len(tiles[rb]), len(both), 'the shared tiles' if shared else "each dump's own tiles (NOT the same tiles)"))
    R = {}
    keep = {}
    for lab, _, off_path, on_path in specs:
        c = np.array(D[lab]['centres'])
        use = both if shared else sorted(tiles[lab])
        sig = np.mean([rings_from_dump(tiles[lab][k]['channels'][1]['out_signal'], c) for k in use], 0)
        noi = np.mean([rings_from_dump(tiles[lab][k]['channels'][1]['out_noise'], c) for k in use], 0)
        ref = np.mean([rings_from_dump(tiles[lab][k]['channels'][1]['ref_signal'], c) for k in use], 0)
        off = dv.green(off_path)
        Hh, Ww = off.shape
        use_px = [(x, y) for (x, y) in use if x + T <= Ww and y + T <= Hh]
        p_off = {k: dv.ring_power(off[k[1]:k[1] + T, k[0]:k[0] + T]) for k in use_px}
        grid = [(x, y) for y in range(0, Hh - T, T) for x in range(0, Ww - T, T)]
        means = [float(off[y:y + T, x:x + T].mean()) for x, y in grid]
        dark = [grid[i] for i in np.argsort(means)[:40]]
        level = float(np.median([v[1] for v in p_off.values()]))
        del off
        on = dv.green(on_path)
        gain = np.median(np.array([dv.ring_power(on[y:y + T, x:x + T])[0] / p_off[(x, y)][0] for (x, y) in use_px]), 0)
        ground = np.median(np.array([abs_ring_power(on[y:y + T, x:x + T]) for (x, y) in dark]), 0)
        ground_level = float(np.median([on[y:y + T, x:x + T].mean() for (x, y) in dark]))
        keep[lab] = (on, use_px)
        R[lab] = dict(signal=sig, noise=noi, ref=ref, gain=gain, ground=ground, level=level, ground_level=ground_level, tiles=len(use_px))
        print('%s: %d tiles read, median tile level %.5g (linear master), ground level %.5g' % (lab, len(use_px), level, ground_level), flush=True)
    a, b = R[ra], R[rb]
    cz = dv.CENT
    print('--- green, %s over %s by ring' % (rb, ra))
    print('   f    merged signal  ref signal  merged S/N   | amplitude gain %s  %s |  restored signal  restored noise  ground noise | S/N %s  %s' % (ra, rb, ra, rb))
    for r in range(24):
        if not 0.08 < cz[r] < 0.46:
            continue
        sn_a, sn_b = a['signal'][r] / a['noise'][r], b['signal'][r] / b['noise'][r]
        print('  %.2f     %5.2f        %5.2f       %5.2f      |     %5.2f       %5.2f   |      %5.2f           %5.2f          %5.2f     | %7.1f %7.1f' % (
            cz[r], b['signal'][r] / a['signal'][r], b['ref'][r] / a['ref'][r], sn_b / sn_a, np.sqrt(a['gain'][r]), np.sqrt(b['gain'][r]),
            b['signal'][r] * b['gain'][r] / (a['signal'][r] * a['gain'][r]), b['noise'][r] * b['gain'][r] / (a['noise'][r] * a['gain'][r]),
            b['ground'][r] / a['ground'][r], sn_a, sn_b))
    hi = cz > 0.30
    for name, f in (('unrestored (merged) noise', lambda x: x['noise'][hi].sum()), ('restored noise', lambda x: (x['noise'] * x['gain'])[hi].sum()),
                    ('restored ground noise (master units)', lambda x: x['ground'][hi].sum())):
        print('%s in 0.30-0.50, %s over %s: %.2f' % (name, rb, ra, f(b) / f(a)))
    for lab in (ra, rb):
        x = R[lab]
        print('%s: restored over unrestored noise power in 0.30-0.50 on the usable tiles x%.2f' % (lab, (x['noise'] * x['gain'])[hi].sum() / x['noise'][hi].sum()))
    json.dump({'centres': cz.tolist(), 'shared': shared, 'arms': {lab: {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in R[lab].items()} for lab in R}},
              open(out, 'w'))
    # crops: the shared tile with the most restored fine detail in the reference, 400 px at its centre
    on_a, use_a = keep[ra]
    if use_a:
        best = max(use_a, key=lambda k: dv.ring_power(on_a[k[1]:k[1] + T, k[0]:k[0] + T])[0][10:16].sum())
        x0, y0 = best[0] + (T - 400) // 2, best[1] + (T - 400) // 2
        white = float(np.quantile(on_a[y0:y0 + 400, x0:x0 + 400], 0.995))
        crops.mkdir(parents=True, exist_ok=True)
        import imageio.v3 as iio
        for lab in keep:
            v = np.clip(keep[lab][0][y0:y0 + 400, x0:x0 + 400] / white, 0, 1)
            srgb = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
            iio.imwrite(crops / ('product-%s-restored-x%d-y%d.png' % (lab, x0, y0)), (srgb * 255 + 0.5).astype(np.uint8))
        print('crops at x %d y %d, 400 px, green of the restored linear master / %.5g, sRGB curve, both alike' % (x0, y0, white))


if __name__ == '__main__':
    main()
