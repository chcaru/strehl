"""Lane hold-picture: the fold-free reading of the three captures (H held, F furnace, D the morning's dense stack at
the same twenty positions, held and settled).

  python ffa.py <out.json>

Units (the audit's measure_stack reductions; 256 px tiles on the sensor grid; bands B1 0.06-0.15, B2 0.15-0.30,
B3 0.30-0.50 cycles per photosite):
  lat:  one member's two green lattices (one 1 s exposure). Cross = signal; auto - cross = noise. Sees blur inside one
        exposure only. B3 is above the lattice's Nyquist (aliases) and is not read.
  pair: the two assembled greens of a group (all four members). Cross = signal; sees blur inside the exposures and the
        members' misplacement against each other that the audit's registration leaves.
Tiles: no clipping in any group of any capture; the held stack's through-focus peak (lat B1) inside the span (not the
first or last plane) and over 8 x one plane's noise. Chosen on H, the reference, before any ratio is read.
Readings, X over H, pooled over tiles with a 95 % bootstrap over tiles:
  summed signal: sum over planes of the cross power (the light is the same, so no noise normalisation is needed);
  peak height: the through-focus maximum per tile (a Gaussian through the three planes round it);
  peak position: per tile, X's peak minus H's (focus units): focus creep or the subject's movement in depth;
  level: median of tile levels, X over H (the lamp);
  noise: auto - cross on the same tiles, summed over planes (the light and the sensor);
  members: rms of the audit's global member residuals (photosites), per capture.
Nulls: D over H (another held capture, same positions, about 40 to 60 minutes earlier: the capture-to-capture spread,
with its own drift); H's odd planes over its even planes (summed signal only).
"""
import json
import pathlib
import sys

import numpy as np

M = pathlib.Path('C:/strehl-scratch/impl/hold-picture/m')
POS = list(range(59624, 60005, 20))


def load(tag):
    parts = [M / tag] if (M / tag).exists() else sorted(M.glob(tag + '.*'))
    rows = []
    for d in parts:
        G = json.loads((d / 'groups.json').read_text())
        for gi, g in enumerate(G):
            f = d / ('%04d.npz' % gi)
            if f.exists() and g['target'] in POS and g['tier'] == 'base' and g['members'] == 4:
                rows.append((g['target'], g, np.load(f)))
    rows.sort(key=lambda r: r[0])
    assert [r[0] for r in rows] == POS, (tag, [r[0] for r in rows])
    x = dict(pos=np.array([r[0] for r in rows], float), at=np.array([r[1]['at'] for r in rows], float) / 1000.0)
    for k in ('lat', 'pair'):
        S = np.stack([r[2][k + '_cross'] for r in rows])
        A = np.stack([r[2][k + '_auto'] for r in rows])
        x[k + '_S'], x[k + '_N'] = S, A - S
    x['L'] = np.stack([r[2]['lat_level'] for r in rows])
    x['C'] = np.stack([r[2]['clip_frac'] for r in rows])
    x['res'] = np.stack([r[2]['res_global'] for r in rows])          # planes, 3 members, 2 colours, (y, x)
    x['luma_shift'] = np.stack([r[2]['luma_shift'] for r in rows])
    x['offsets'] = np.stack([r[2]['offsets'] for r in rows])
    return x


def gpeak(z, s):
    i = int(np.nanargmax(s))
    if i == 0 or i == len(s) - 1 or np.any(s[i - 1:i + 2] <= 0):
        return np.nan, np.nan
    y0, y1, y2 = np.log(s[i - 1:i + 2])
    h = (z[i + 1] - z[i - 1]) / 2.0
    den = y0 - 2 * y1 + y2
    if den >= 0:
        return np.nan, np.nan
    dz = 0.5 * (y0 - y2) / den * h
    return z[i] + dz, float(np.exp(y1 - 0.25 * (y0 - y2) * dz / h))


def pooled(a, b, boot=1000, seed=1):
    """sum b / sum a over tiles, with a 95 % bootstrap over tiles."""
    rng = np.random.default_rng(seed)
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    r = float(b.sum() / a.sum())
    j = rng.integers(0, len(a), (boot, len(a)))
    bs = b[j].sum(1) / a[j].sum(1)
    return [r, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int(len(a))]


def med(v, boot=1000, seed=1):
    v = v[np.isfinite(v)]
    rng = np.random.default_rng(seed)
    j = rng.integers(0, len(v), (boot, len(v)))
    b = np.median(v[j], 1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), int(len(v))]


def f3(v):
    return '%.3f [%.3f, %.3f] n=%d' % tuple(v)


def main(out):
    X = {t: load(t) for t in ('H', 'F', 'D')}
    H = X['H']
    noclip = np.all([X[t]['C'].max(0) == 0 for t in X], 0)
    k0 = 0
    S = H['lat_S'][..., k0]
    peak_i = np.nanargmax(S, 0)
    snr = np.nanmax(S, 0) / np.nanmedian(H['lat_N'][..., k0], 0)
    sel = noclip & (peak_i > 0) & (peak_i < len(POS) - 1) & (snr > 8)
    print('tiles: %d of %d (no clipping %d; interior peak and snr > 8 on H)' % (sel.sum(), sel.size, noclip.sum()))
    res = dict(tiles=int(sel.sum()), of=int(sel.size), readings={})
    # controls. Flat ROI: on the darkest tenth of tiles (the ground) the signal measure must read near zero against
    # the noise, where a gradient-energy measure (auto) reads the noise. Wrong plane: H against itself with its
    # positions moved by one step must read a peak shift of +20 units and a height of 1.
    lvH = np.nanmedian(H['L'], 0)
    flat = noclip & (lvH <= np.percentile(lvH, 10))
    ctl = {}
    for unit, k in (('lat', 0), ('lat', 1), ('pair', 0), ('pair', 1), ('pair', 2)):
        s = H[unit + '_S'][..., k].sum(0)[flat]
        n = H[unit + '_N'][..., k].sum(0)[flat]
        ctl['flat_%s_B%d_signal_over_noise' % (unit, k + 1)] = med(s / n)
        s2 = H[unit + '_S'][..., k].sum(0)[sel]
        n2 = H[unit + '_N'][..., k].sum(0)[sel]
        ctl['textured_%s_B%d_signal_over_noise' % (unit, k + 1)] = med(s2 / n2)
    zs, zw = [], []
    for y, xx in zip(*np.nonzero(sel)):
        z0, h0 = gpeak(H['pos'], H['lat_S'][:, y, xx, 0])
        z1, h1 = gpeak(H['pos'] + 20.0, H['lat_S'][:, y, xx, 0])
        zs.append(z1 - z0)
        zw.append(h1 / h0)
    ctl['wrong_plane_peak_shift_units'] = med(np.array(zs))
    ctl['wrong_plane_peak_height'] = med(np.array(zw))
    res['controls'] = ctl
    print('controls (flat tiles n=%d)' % flat.sum())
    for key, v in ctl.items():
        print('   %-38s %s' % (key, f3(v)))
    odd, even = np.arange(0, 20, 2), np.arange(1, 20, 2)
    for unit, bands in (('lat', (0, 1)), ('pair', (0, 1, 2))):
        for k in bands:
            name = '%s_B%d' % (unit, k + 1)
            d = {}
            sH = H[unit + '_S'][..., k].sum(0)[sel]
            for t in ('F', 'D'):
                d['summed_signal_%s_over_H' % t] = pooled(sH, X[t][unit + '_S'][..., k].sum(0)[sel])
                d['noise_%s_over_H' % t] = pooled(H[unit + '_N'][..., k].sum(0)[sel], X[t][unit + '_N'][..., k].sum(0)[sel])
            for t in ('H', 'F'):
                d['summed_signal_%s_odd_over_even' % t] = pooled(X[t][unit + '_S'][even, ..., k].sum(0)[sel],
                                                                  X[t][unit + '_S'][odd, ..., k].sum(0)[sel])
            pk = {}
            for t in ('H', 'F', 'D'):
                s = X[t][unit + '_S'][..., k]
                zz, hh = np.full(sel.shape, np.nan), np.full(sel.shape, np.nan)
                for y, xx in zip(*np.nonzero(sel)):
                    zz[y, xx], hh[y, xx] = gpeak(X[t]['pos'], s[:, y, xx])
                pk[t] = (zz[sel], hh[sel])
            for t in ('F', 'D'):
                d['peak_height_%s_over_H' % t] = pooled(pk['H'][1], pk[t][1])
                d['peak_shift_%s_minus_H_units' % t] = med(pk[t][0] - pk['H'][0])
            res['readings'][name] = d
            print(name)
            for key, v in d.items():
                print('   %-34s %s' % (key, f3(v)))
    # level and members
    lv = {}
    for t in ('F', 'D'):
        lv[t] = med((np.nanmedian(X[t]['L'], 0) / np.nanmedian(H['L'], 0))[sel])
    res['level_over_H'] = lv
    print('level over H: F %s; D %s' % (f3(lv['F']), f3(lv['D'])))
    mem = {}
    for t in ('H', 'F', 'D'):
        r = X[t]['res']
        mem[t] = dict(rms_y=float(np.sqrt(np.mean(r[..., 0] ** 2))), rms_x=float(np.sqrt(np.mean(r[..., 1] ** 2))),
                      per_plane_rms=[float(np.sqrt(np.mean(r[p] ** 2))) for p in range(len(POS))],
                      seconds=[float(v) for v in X[t]['at'] - X[t]['at'][0]])
        print('members %s: residual rms y %.3f x %.3f photosites; per plane %s' % (
            t, mem[t]['rms_y'], mem[t]['rms_x'], ' '.join('%.2f' % v for v in mem[t]['per_plane_rms'])))
    res['members'] = mem
    # per plane, signal X over H on the selected tiles (lat B1 and pair B2), in capture order
    pp = {}
    for t in ('F', 'D'):
        pp[t] = {}
        for unit, k in (('lat', 0), ('lat', 1), ('pair', 1)):
            a = H[unit + '_S'][..., k][:, sel]
            b = X[t][unit + '_S'][..., k][:, sel]
            pp[t]['%s_B%d' % (unit, k + 1)] = [float(b[p].sum() / a[p].sum()) for p in range(len(POS))]
        print('per plane %s over H, lat B1: %s' % (t, ' '.join('%.2f' % v for v in pp[t]['lat_B1'])))
        print('per plane %s over H, pair B2: %s' % (t, ' '.join('%.2f' % v for v in pp[t]['pair_B2'])))
    res['per_plane'] = pp
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
