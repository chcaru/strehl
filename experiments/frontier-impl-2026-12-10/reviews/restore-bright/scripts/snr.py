"""Reviewer of restore-bright: signal, noise and signal-to-noise on textured tiles from three same-session captures.

  python -I snr.py <X tag>:<r1 tag>:<r2 tag> [...]

Session 2 only (B5, B6, B7 captured back to back), so no session gap. Tiles: the pair lane's 'lit_texture' (66) and
'dark' classes (256 px, B5's grid). Each render's tile is cut at its geometry shift (rounded), divided per channel by its
exposure scale, registered to the B5 render's tile by phase correlation of green (upsample 20) and moved by the
remainder in the Fourier domain; a 12 px border is then dropped (232 px tiles, Hann window).

Per tile and ring, R, G, B summed: O(X) = sum |F_X|^2; C(X, Y) = sum Re F_X conj(F_Y).
  S_X = C(X, r1) C(X, r2) / C(r1, r2)     (signal power of X: noise-free when X, r1, r2 are independent captures)
  N_X = O(X) - S_X                         (noise power of X)
r1 and r2 must be other captures than X and each other. Reported per X: medians over tiles of S, N and S / N; and
for each pair of X listed, B over A: sqrt(S_B / S_A) (transfer), N_B / N_A, and (S_B / N_B) / (S_A / N_A), with 95 %
bootstrap over tiles. A linear filter scales S and N alike, so S / N is the same at any transfer: B7-rb against B7 is
the control (near 1 if the restoration acts as a linear filter on these tiles).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import fourier_shift
from skimage.registration import phase_cross_correlation

sys.path.insert(0, 'C:/strehl-scratch/impl/review-restore/scripts')
from thin import geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
TILES = pathlib.Path('C:/strehl-scratch/impl/wt/review-restore/experiments/frontier-impl-2026-12-10/pair/results/tiles.json')
T = 256
B = 12
N = T - 2 * B
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
f1 = np.fft.fftfreq(N)
FR = np.hypot(f1[:, None], f1[None, :])
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
HANN = np.hanning(N)[:, None] * np.hanning(N)[None, :]


def tiles_of(tag, tiles, ref_tiles=None):
    m = tifffile.imread(str(SCR / 'out' / tag / 'master.tiff'), maxworkers=4)
    g = geom(tag)
    out = []
    for i, t in enumerate(tiles):
        sy, sx = shift_at(g, t['y'] + T / 2, t['x'] + T / 2)
        y, x = t['y'] + int(round(sy)), t['x'] + int(round(sx))
        a = m[y:y + T, x:x + T, :3].astype(np.float64) / np.array(g['scale'])
        if ref_tiles is not None:
            s, _, _ = phase_cross_correlation(ref_tiles[i][..., 1], a[..., 1], upsample_factor=20, normalization=None)
            a = np.stack([np.fft.ifft2(fourier_shift(np.fft.fft2(a[..., c]), s)).real for c in range(3)], -1)
        out.append(a)
    return out


def spectra(a):
    a = a[B:-B, B:-B]
    return [np.fft.fft2((a[..., c] - a[..., c].mean()) * HANN) for c in range(3)]


def ring(x):
    return np.array([x[mk].sum() for mk in MASKS])


def main(*specs):
    tl = json.loads(TILES.read_text())['tiles']
    sel = [t for t in tl if t['lit_texture'] or t['dark']]
    cls = np.array([t['lit_texture'] for t in sel])
    base = tiles_of('B5', sel)
    cache = {}
    def get(tag):
        if tag not in cache:
            cache[tag] = [spectra(a) for a in (base if tag == 'B5' else tiles_of(tag, sel, base))]
        return cache[tag]
    res = {}
    for spec in specs:
        x, r1, r2 = spec.split(':')
        fx, f1_, f2_ = get(x), get(r1), get(r2)
        S, Nn, O = [], [], []
        for a, b, c in zip(fx, f1_, f2_):
            o = sum(ring(np.abs(u) ** 2) for u in a)
            cx1 = sum(ring((u * np.conj(v)).real) for u, v in zip(a, b))
            cx2 = sum(ring((u * np.conj(v)).real) for u, v in zip(a, c))
            c12 = sum(ring((u * np.conj(v)).real) for u, v in zip(b, c))
            s = cx1 * cx2 / c12
            S.append(s)
            Nn.append(o - s)
            O.append(o)
        res[x] = dict(S=np.array(S), N=np.array(Nn), O=np.array(O))
        print('%s (refs %s, %s): textured median S %s | N %s | S/N %s' % (
            x, r1, r2, ' '.join('%.3g' % v for v in np.median(res[x]['S'][cls], 0)),
            ' '.join('%.3g' % v for v in np.median(res[x]['N'][cls], 0)),
            ' '.join('%.2f' % v for v in np.median(res[x]['S'][cls] / res[x]['N'][cls], 0))))
    tags = [s.split(':')[0] for s in specs]
    rng = np.random.default_rng(1)
    def stat(v):
        boot = [np.median(v[rng.integers(0, len(v), len(v))]) for _ in range(2000)]
        return '%.3f [%.3f, %.3f]' % (np.median(v), np.percentile(boot, 2.5), np.percentile(boot, 97.5))
    for i in range(len(tags)):
        for j in range(i + 1, len(tags)):
            a, b = res[tags[i]], res[tags[j]]
            print('== %s over %s, textured tiles (n %d), rings 1-4' % (tags[j], tags[i], cls.sum()))
            for name, v in (('transfer sqrt(S_B/S_A)', np.sqrt(np.clip(b['S'] / a['S'], 0, None))),
                            ('noise N_B/N_A', b['N'] / a['N']),
                            ('S/N, B over A', (b['S'] / b['N']) / (a['S'] / a['N']))):
                print('  %-24s %s' % (name, ' | '.join(stat(v[cls, k]) for k in range(len(RINGS)))))
            v = b['N'] / a['N']
            print('  %-24s %s' % ('noise N_B/N_A, dark', ' | '.join(stat(v[~cls, k]) for k in range(len(RINGS)))))


if __name__ == '__main__':
    main(*sys.argv[1:])
