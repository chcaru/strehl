"""Score estimators of a half-stack picture against the other, independent half, on TEST tiles only.

  python score.py <out.json> --x X --y Y --est name=picture [name=picture ...] [--chan luma|r|g|b] [--clean C]

X: the picture the estimators were made from (or the baseline that stands for "do nothing": the fold-only
half for "denoise", the engine's restored half for "restore"). Y: the independent observation of the same
picture (the other half, same processing as X). Each estimator Z is a function of the X half only.
Pictures are .tiff masters or .npy (H, W, 3).

Per stratum of test tiles (ground; dark, mid, bright thirds of the subject tiles by the X tile mean) and per
band (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px; 256 px tiles, Hann, tile mean removed, axis bins out;
each tile in contrast units, i.e. divided by its X mean squared, then summed over the stratum):

  S    = cross(X, Y)                    the signal the halves share
  N    = |X - Y|^2 / 2                  one half's noise (plus half of whatever else the halves differ by)
  kept = cross(Z, Y) / cross(X, Y)      signal amplitude the estimator keeps (energy-weighted)
  risk = (|Z - Y|^2 - N) / N            UNBIASED estimate of MSE(Z, clean Y-half) / MSE(X, clean): Y's noise
                                        is independent of Z, so |Z - Y|^2 = |Z - S_Y|^2 + N_Y exactly.
                                        1 = no better than the input; 0 = perfect. It charges lost signal and
                                        invented structure alike.
  rho  = ((auto(Z) - kept^2 S) / kept^2) / N   what the output holds that is not the shared signal, at
                                        matched signal amplitude, over the input's noise. A linear filter
                                        reads about 1 in every ring by construction (the input itself reads
                                        (auto(X) - S) / N, which is 1 when the halves differ by noise alone).
Oracle linear bounds from the same spectra: wiener = sum_rings S N / (S + N) / sum N with one filter for the
stratum; wiener_tile = the same with a filter per tile and ring (S clamped at 0): the best a spatially
adaptive LINEAR filter with perfect knowledge of every tile's spectra could reach.
With --clean (synthetic control only) the true risk |Z - C|^2 / |X - C|^2 is printed beside the estimate.
"""
import argparse
import pathlib

import numpy as np

import lib


def read(path, chan):
    p = pathlib.Path(path)
    a = np.load(p, mmap_mode='r') if p.suffix == '.npy' else lib.load(p)
    if chan == 'luma':
        return np.asarray(a) @ lib.LUMA
    return np.ascontiguousarray(a[..., 'rgb'.index(chan)], dtype=np.float32)


def score(pics, tiles, clean=None):
    """pics: ordered dict with 'X', 'Y' and estimators. -> nested dict."""
    sp = lib.spectra(pics, tiles)
    level = sp['level']
    st = lib.strata(level)
    w = 1.0 / np.maximum(level, 1e-12) ** 2                     # contrast units per tile
    names = [k for k in pics if k not in ('X', 'Y', 'C')]
    setup = lib.spec_setup()
    ring_band = np.array([int(np.argmax([lo <= 0.5 * (a + b) < hi for lo, hi in lib.BANDS])) if any(
        lo <= 0.5 * (a + b) < hi for lo, hi in lib.BANDS) else -1 for a, b in zip(lib.RING_EDGES[:-1], lib.RING_EDGES[1:])])
    out = {'strata': {}, 'tiles': len(tiles)}
    for sname, idx in st.items():
        if len(idx) == 0:
            continue
        o = {'tiles': int(len(idx)), 'level': float(level[idx].mean())}
        for which, key in ((0, 'band'), (1, 'ring')):
            def tot(kind, a, b=None):
                v = lib.get(sp, kind, a, b, which)
                return (v[idx] * w[idx, None]).sum(0), v[idx] * w[idx, None]
            S, S_t = tot('cross', 'X', 'Y')
            D, D_t = tot('diff', 'X', 'Y')
            PX, _ = tot('auto', 'X')
            N, N_t = 0.5 * D, 0.5 * D_t
            row = {'S': S, 'N': N, 'snr': S / np.maximum(N, 1e-300)}
            if which == 1:
                # oracle linear bounds per band, from rings
                wg = np.where(S > 0, S * N / np.maximum(S + N, 1e-300), 0.0)
                St = np.maximum(S_t, 0.0)
                wt = (St * N_t / np.maximum(St + N_t, 1e-300)).sum(0)
                o['wiener'] = [float(wg[ring_band == b].sum() / N[ring_band == b].sum()) for b in range(3)]
                o['wiener_tile'] = [float(wt[ring_band == b].sum() / N[ring_band == b].sum()) for b in range(3)]
            for n in names:
                C, _ = tot('cross', n, 'Y')
                E, _ = tot('diff', n, 'Y')
                PZ, _ = tot('auto', n)
                kept = C / np.where(np.abs(S) > 0, S, np.nan)
                risk = (E - N) / np.maximum(N, 1e-300)
                rho = ((PZ - kept ** 2 * S) / np.maximum(kept ** 2, 1e-12)) / np.maximum(N, 1e-300)
                row[n] = {'kept': kept, 'risk': risk, 'rho': rho}
                if clean is not None:
                    Ec, _ = tot('diff', n, 'C')
                    Xc, _ = tot('diff', 'X', 'C')
                    row[n]['true_risk'] = Ec / np.maximum(Xc, 1e-300)
            o[key] = row
        out['strata'][sname] = o
    return out, names


def show(res, names):
    for sname, o in res['strata'].items():
        b = o['band']
        print('%-8s tiles %3d level %.4g | SNR B1/B2/B3 %.3g / %.3g / %.3g | oracle Wiener risk %.3f / %.3f / %.3f, per tile %.3f / %.3f / %.3f'
              % (sname, o['tiles'], o['level'], *b['snr'], *o['wiener'], *o['wiener_tile']))
        for n in names:
            e = b[n]
            extra = ''
            if 'true_risk' in e:
                extra = ' | TRUE risk %.3f / %.3f / %.3f' % tuple(e['true_risk'])
            print('   %-14s kept %.3f / %.3f / %.3f | risk %.3f / %.3f / %.3f | rho %.3f / %.3f / %.3f%s'
                  % (n, *e['kept'], *e['risk'], *e['rho'], extra))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--x', required=True)
    ap.add_argument('--y', required=True)
    ap.add_argument('--est', nargs='+', default=[])
    ap.add_argument('--chan', default='luma')
    ap.add_argument('--clean')
    ap.add_argument('--block', type=int)
    a = ap.parse_args()
    if a.block:
        lib.BLOCK = a.block
    pics = {'X': read(a.x, a.chan), 'Y': read(a.y, a.chan)}
    for e in a.est:
        k, v = e.split('=', 1)
        pics[k] = read(v, a.chan)
    if a.clean:
        pics['C'] = read(a.clean, a.chan)
    tiles = lib.test_tiles(pics['X'].shape)
    res, names = score(pics, tiles, pics.get('C'))
    show(res, names)
    lib.dump(a.out, res)


if __name__ == '__main__':
    main()
