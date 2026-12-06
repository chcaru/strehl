"""Signal and noise of a merge from its two half-stacks (STREHL_HALVES_DUMP), arm against arm.

  python halves.py <reference arm dir> <arm dir> ... [--out result.json]

Each arm dir holds even-<p>.f32 / odd-<p>.f32 and halves.json (merge_cmd's dump: the merge's planes
before restoration and colour). A luma proxy is the mean of all planes. Over 128 px tiles, per ring of
spatial frequency (cycles per plane px):

  noise  = power of (even - odd) / 2   -- the noise of the mean of the two halves
  signal = Re(E conj(O))               -- cross power, which independent noise does not enter

Tiles are classed once, on the reference arm: 'subject' where the mean level is over 3 % of the
level's 99.5th percentile, 'ground' under 0.3 %, 'dim' between (shadowed legs, setae against the
ground), all away from the frame edge. Reported per class
and ring: median over tiles of noise and signal for the reference, and for every other arm the ratio
of sums (arm / reference) with a 200-sample bootstrap error over tiles.

What can fool it: the halves fold N/2 frames each, so a gate whose behaviour depends on N acts on
them at half the depth of the full render; and a change that moves detail between the halves
(different frames winning) reads as lower cross power though the full render keeps the detail.
Control: an arm against itself reads 1.000 everywhere.
"""
import json
import pathlib
import sys

import numpy as np

T = 128
EDGES = np.array([0.0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5])


def load(d):
    d = pathlib.Path(d)
    meta = json.loads((d / 'halves.json').read_text())
    w, h, n = meta['width'], meta['height'], meta['planes']
    halves = []
    for name in ('even', 'odd'):
        acc = np.zeros((h, w), np.float64)
        for p in range(n):
            acc += np.fromfile(d / f'{name}-{p}.f32', np.float32).reshape(h, w)
        halves.append((acc / n).astype(np.float32))
    return halves


def tiles(img):
    h, w = img.shape
    ny, nx = h // T, w // T
    return img[:ny * T, :nx * T].reshape(ny, T, nx, T).transpose(0, 2, 1, 3).reshape(ny * nx, T, T), ny, nx


def spectra(e, o):
    te, ny, nx = tiles(e)
    to, _, _ = tiles(o)
    win = np.hanning(T)[:, None] * np.hanning(T)[None, :]
    level = te.mean((1, 2))
    fe = np.fft.rfft2((te - te.mean((1, 2), keepdims=True)) * win)
    fo = np.fft.rfft2((to - to.mean((1, 2), keepdims=True)) * win)
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.rfftfreq(T)[None, :]
    r = np.hypot(fy, fx)
    ring = np.digitize(r, EDGES) - 1
    noise = np.abs((fe - fo) / 2) ** 2
    cross = np.real(fe * np.conj(fo))
    nb = len(EDGES) - 1
    N = np.stack([noise[:, ring == k].sum(1) for k in range(nb)], 1)
    S = np.stack([cross[:, ring == k].sum(1) for k in range(nb)], 1)
    return level, N, S, ny, nx


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--out')]
    out = next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--out=')), None)
    ref = args[0]
    e, o = load(ref)
    level, N0, S0, ny, nx = spectra(e, o)
    top = np.percentile(level, 99.5)
    iy, ix = np.divmod(np.arange(len(level)), nx)
    inner = (iy > 0) & (iy < ny - 1) & (ix > 0) & (ix < nx - 1)
    classes = {'subject': inner & (level > 0.03 * top), 'dim': inner & (level >= 0.003 * top) & (level <= 0.03 * top),
               'ground': inner & (level < 0.003 * top)}
    rng = np.random.default_rng(3)
    res = {'reference': ref, 'rings': [[float(a), float(b)] for a, b in zip(EDGES[:-1], EDGES[1:])],
           'tiles': {k: int(v.sum()) for k, v in classes.items()}, 'arms': {}}
    print('tiles', res['tiles'])
    for c, m in classes.items():
        print(c, 'reference noise (median)', np.round(np.median(N0[m], 0), 1).tolist())
        print(c, 'reference signal (median)', np.round(np.median(S0[m], 0), 1).tolist())
    for arm in [ref] + args[1:]:
        e, o = load(arm)
        _, N, S, _, _ = spectra(e, o)
        res['arms'][arm] = {}
        for c, m in classes.items():
            idx = np.nonzero(m)[0]
            rn = N[idx].sum(0) / N0[idx].sum(0)
            rs = S[idx].sum(0) / S0[idx].sum(0)
            bn, bs = [], []
            for _ in range(200):
                pick = idx[rng.integers(0, len(idx), len(idx))]
                bn.append(N[pick].sum(0) / N0[pick].sum(0))
                bs.append(S[pick].sum(0) / S0[pick].sum(0))
            res['arms'][arm][c] = {'noise_ratio': np.round(rn, 3).tolist(), 'noise_err': np.round(np.std(bn, 0), 3).tolist(),
                                   'signal_ratio': np.round(rs, 3).tolist(), 'signal_err': np.round(np.std(bs, 0), 3).tolist()}
            print(pathlib.Path(arm).name, c, 'noise', res['arms'][arm][c]['noise_ratio'], '+-', res['arms'][arm][c]['noise_err'])
            print(pathlib.Path(arm).name, c, 'signal', res['arms'][arm][c]['signal_ratio'], '+-', res['arms'][arm][c]['signal_err'])
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1))


main()
