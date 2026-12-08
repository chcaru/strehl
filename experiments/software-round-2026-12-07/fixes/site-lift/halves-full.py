"""Noise and detail of a twelve-plane merge at photosite resolution, from its two half-stacks,
arm against arm (adapted from experiments/opportunities-impl-2026-12-05/analysis/halves.py).

  python halves-full.py <reference arm dir> <arm dir> ... [--out=result.json]

Each arm dir holds the STREHL_HALVES_DUMP of a four-shot (twelve-plane) render: even-<p>.f32,
odd-<p>.f32 and halves.json. The site lift acts between a colour's four site planes, above the
quad Nyquist, so the planes are put back on the photosite lattice first: colour c's slots
SITE_LIFT_SLOTS[c] = (0,0), (1,0), (0,1), (1,1) (`strehl-core` pyramid.rs) fill img[sy::2, sx::2].
Measured on green and on a luma proxy (mean of the three colours), over 128-photosite tiles, per
ring of cycles per photosite (0.35-0.42 is the band the spec's texture crops lost 7 and 13 % in):

  noise  = power of (even - odd) / 2   -- the noise of the mean of the halves
  signal = Re(E conj(O))               -- cross power, which independent noise does not enter

Tiles are classed once, on the reference arm, as halves.py does ('subject' over 3 % of the level's
99.5th percentile, 'dim' 0.3-3 %, 'ground' under 0.3 %), plus 'smooth': subject tiles whose
reference cross power over 0.1-0.5 cycles/photosite, relative to their noise there, is in the
lowest quarter (flat body), and 'textured', those in the highest quarter. Reported per class and ring: arm / reference ratio of sums over the
tiles, with a 200-sample bootstrap error over tiles.

What can fool it: a change that moves detail between the halves (different frames winning) reads
as lower cross power though the full render keeps it; a spectrum cannot tell a removed period-2
alternation (the defect the lift exists for, which both halves share) from removed detail; and the
halves fold N/2 frames, so what depends on N acts at half depth. Control: the reference against
itself reads 1.000.
"""
import json
import pathlib
import sys

import numpy as np

T = 128
EDGES = np.array([0.0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.35, 0.42, 0.5])
SLOTS = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]]
SITES = [(0, 0), (1, 0), (0, 1), (1, 1)]


def load(d):
    d = pathlib.Path(d)
    meta = json.loads((d / 'halves.json').read_text())
    w, h, n = meta['width'], meta['height'], meta['planes']
    assert n == 12, f'{d}: {n} planes, a twelve-plane dump is needed'
    out = {}
    for name in ('even', 'odd'):
        colours = []
        for c in range(3):
            img = np.zeros((2 * h, 2 * w), np.float32)
            for slot, (sx, sy) in zip(SLOTS[c], SITES):
                img[sy::2, sx::2] = np.fromfile(d / f'{name}-{slot}.f32', np.float32).reshape(h, w)
            colours.append(img)
        out[name] = {'green': colours[1], 'luma': (colours[0] + colours[1] + colours[2]) / 3}
    return out


def tiles(img):
    h, w = img.shape
    ny, nx = h // T, w // T
    return img[:ny * T, :nx * T].reshape(ny, T, nx, T).transpose(0, 2, 1, 3).reshape(ny * nx, T, T), ny, nx


def spectra(e, o):
    te, ny, nx = tiles(e)
    to, _, _ = tiles(o)
    win = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)
    level = te.mean((1, 2))
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.rfftfreq(T)[None, :]
    ring = np.digitize(np.hypot(fy, fx), EDGES) - 1
    nb = len(EDGES) - 1
    N = np.zeros((len(te), nb))
    S = np.zeros((len(te), nb))
    for i0 in range(0, len(te), 256):
        sl = slice(i0, i0 + 256)
        fe = np.fft.rfft2((te[sl] - te[sl].mean((1, 2), keepdims=True)) * win)
        fo = np.fft.rfft2((to[sl] - to[sl].mean((1, 2), keepdims=True)) * win)
        noise = np.abs((fe - fo) / 2) ** 2
        cross = np.real(fe * np.conj(fo))
        for k in range(nb):
            N[sl, k] = noise[:, ring == k].sum(1)
            S[sl, k] = cross[:, ring == k].sum(1)
    return level, N, S, ny, nx


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--out=')]
    out = next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--out=')), None)
    ref = args[0]
    R = load(ref)
    res = {'reference': ref, 'rings_cycles_per_photosite': [[float(a), float(b)] for a, b in zip(EDGES[:-1], EDGES[1:])],
           'tile': T, 'channels': {}}
    rng = np.random.default_rng(3)
    ref_spec = {ch: spectra(R['even'][ch], R['odd'][ch]) for ch in ('green', 'luma')}
    level, N0, S0, ny, nx = ref_spec['luma']
    top = np.percentile(level, 99.5)
    iy, ix = np.divmod(np.arange(len(level)), nx)
    inner = (iy > 0) & (iy < ny - 1) & (ix > 0) & (ix < nx - 1)
    subject = inner & (level > 0.03 * top)
    snr = S0[:, 3:].sum(1) / np.maximum(N0[:, 3:].sum(1), 1e-30)
    smooth = subject & (snr <= np.percentile(snr[subject], 25))
    textured = subject & (snr >= np.percentile(snr[subject], 75))
    classes = {'subject': subject, 'smooth': smooth, 'textured': textured,
               'dim': inner & (level >= 0.003 * top) & (level <= 0.03 * top), 'ground': inner & (level < 0.003 * top)}
    res['tiles'] = {k: int(v.sum()) for k, v in classes.items()}
    print('tiles', res['tiles'])
    del R
    arms = [ref] + args[1:]
    for arm in arms:
        A = load(arm) if arm != ref else None
        for ch in ('green', 'luma'):
            _, N0c, S0c, _, _ = ref_spec[ch]
            if A is None:
                N, S = N0c, S0c
            else:
                _, N, S, _, _ = spectra(A['even'][ch], A['odd'][ch])
            for c, m in classes.items():
                idx = np.nonzero(m)[0]
                if len(idx) == 0:
                    continue
                rn = N[idx].sum(0) / N0c[idx].sum(0)
                rs = S[idx].sum(0) / S0c[idx].sum(0)
                bn, bs = [], []
                for _ in range(200):
                    pick = idx[rng.integers(0, len(idx), len(idx))]
                    bn.append(N[pick].sum(0) / N0c[pick].sum(0))
                    bs.append(S[pick].sum(0) / S0c[pick].sum(0))
                # Whole noise power (every ring) and above 0.1 cycles/photosite, arm / reference.
                tot = [float(N[idx].sum() / N0c[idx].sum()), float(N[idx][:, 3:].sum() / N0c[idx][:, 3:].sum())]
                r = {'noise_total_ratio': [round(t, 4) for t in tot],
                     'noise_ratio': np.round(rn, 4).tolist(), 'noise_err': np.round(np.std(bn, 0), 4).tolist(),
                     'signal_ratio': np.round(rs, 4).tolist(), 'signal_err': np.round(np.std(bs, 0), 4).tolist(),
                     'ref_noise_median': np.round(np.median(N0c[idx], 0), 3).tolist(),
                     'ref_signal_median': np.round(np.median(S0c[idx], 0), 3).tolist()}
                res['channels'].setdefault(ch, {}).setdefault(arm, {})[c] = r
                name = pathlib.Path(arm).name
                print(f'{name} {ch} {c} noise ', r['noise_ratio'], '+-', r['noise_err'],
                      'total (all rings, >= 0.1)', r['noise_total_ratio'])
                print(f'{name} {ch} {c} signal', r['signal_ratio'], '+-', r['signal_err'])
        del A
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1))


main()
