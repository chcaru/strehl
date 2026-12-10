"""Optics lane, parts 1, 3 and 4: restore real single-group crops of the R1 sweeps with two system
models and compare apertures at a matched rendition.

  python crops_restore.py <reduced root> <r1-transfer.json> <r1-model.json> <out.json> [<png dir>]

For each aperture arm and each 512-px PLA crop (the two assembled greens a, b of one four-shot
group, independent noise): take the group of best B2 focus, and filter a and b with
G = min(T / H, 8) x taper, for

  model "engine":   H = MTF_diff(f / fc_fit) sinc sinc, fc_fit the engine's fit_cutoff on that arm
                    (r1_model.py's emulation), taper 0.85..1 fc_fit;
  model "measured": H = Q(f) sinc sinc, Q the arm's measured lens transfer by ring (r1_model.py),
                    to zero at the physical cutoff, taper 0.85..1 of the physical cutoff;

and target T = Gaussian sigma 0.70 px (the engine's "natural") or the perfect-lens family
MTF_diff(f / fc)^g. Then, ring by ring, the restored signal (cross-spectrum of a', b') and noise
(auto minus cross) of each arm.

What it tests. The three crops show the same object in every arm. If a model's H is right, every
arm restores to the same signal spectrum (object x T^2) wherever it has signal; if H is wrong by a
factor k the arm comes out at k^2. So "arms agree after restoration" tests the model, and the noise
left at the matched rendition is the aperture comparison in the form the picture shows it. It is
not independent of the measured table (the crops are 12 of the 416 tiles that made it): it tests
the code path from table to pixels, and the engine model's disagreement.

Controls: f/5.6 repeat against f/5.6 first (must agree under either model); a null filter (G = 1)
must return the input ratios of section 3.2.
"""
import json
import pathlib
import sys

import numpy as np

T = 512
EDGES = np.round(np.arange(0.02, 0.5001, 0.02), 4)
CENT = 0.5 * (EDGES[:-1] + EDGES[1:])
ARMS = ['f56a', 'f63', 'f71', 'f8', 'f11', 'f56b']
TRUE_N = {'f56a': 5.657, 'f56b': 5.657, 'f63': 6.35, 'f71': 7.127, 'f8': 8.0, 'f11': 11.314}
CROPS = ('pla1', 'pla2', 'pla3')

fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
FR = np.hypot(fy, fx)
WIN = np.outer(np.hanning(T), np.hanning(T))
RING = np.digitize(FR, EDGES) - 1          # -1 below 0.02, 24 above 0.5
AXIS = (np.abs(fy * T) <= 1.5) | (np.abs(fx * T) <= 1.5)


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def rings(a, b):
    """Cross and auto power per ring of two crops, contrast units, axis bins excluded."""
    A = np.fft.fft2((a / a.mean() - 1) * WIN)
    B = np.fft.fft2((b / b.mean() - 1) * WIN)
    cr = (A * np.conj(B)).real / (WIN ** 2).sum()
    au = 0.5 * (np.abs(A) ** 2 + np.abs(B) ** 2) / (WIN ** 2).sum()
    out_c, out_a = np.zeros(24), np.zeros(24)
    for r in range(24):
        m = (RING == r) & ~AXIS
        out_c[r], out_a[r] = cr[m].sum(), au[m].sum()
    return out_c, out_a


def taper(fc):
    u = np.clip((FR - 0.85 * fc) / (0.15 * fc), 0, 1)
    return np.where(FR < fc, 0.5 * (1 + np.cos(np.pi * u)), 0.0)


def q_radial(table, fc_phys):
    """The measured lens transfer as a radial function: 1 at 0, the trusted rings, 0 at the cutoff."""
    f = [0.0] + [float(c) for c, v in zip(CENT, table) if v is not None and np.isfinite(v)] + [fc_phys]
    v = [1.0] + [float(v) for v in table if v is not None and np.isfinite(v)] + [0.0]
    keep = [i for i in range(len(f)) if i == 0 or f[i] > f[i - 1]]
    return np.interp(FR, np.array(f)[keep], np.array(v)[keep], right=0.0)


def apply(img, G):
    pad = 64
    p = np.pad(img, pad, mode='reflect')
    n = p.shape[0]
    gy = np.fft.fftfreq(n)[:, None]
    gx = np.fft.fftfreq(n)[None, :]
    # the gain is radial apart from the sinc, sampled on the padded grid by nearest frequency
    iy = np.round(gy * T).astype(int) % T
    ix = np.round(gx * T).astype(int) % T
    Gp = G[iy, ix]
    return np.real(np.fft.ifft2(np.fft.fft2(p) * Gp))[pad:-pad, pad:-pad]


def main():
    root, tr_path, model_path, out = sys.argv[1:5]
    png = pathlib.Path(sys.argv[5]) if len(sys.argv) > 5 else None
    TR = json.load(open(tr_path))
    MD = json.load(open(model_path))
    fc56 = MD['fc11'] * 11.314 / 5.657
    sinc2 = np.sinc(fx) * np.sinc(fy)
    crops = {}
    for lab in ARMS:
        d = pathlib.Path(root) / lab
        best = {}
        for f in sorted(d.glob('[0-9]*.npz')):
            z = np.load(f)
            for c in CROPS:
                a, b = z['crop_%s_a' % c].astype(float), z['crop_%s_b' % c].astype(float)
                cr, _ = rings(a, b)
                b2 = cr[(CENT > 0.15) & (CENT < 0.30)].sum()
                if c not in best or b2 > best[c][0]:
                    best[c] = (b2, f.name, a, b)
        crops[lab] = best
        print(lab, {c: best[c][1] for c in CROPS}, flush=True)
    res = {'centres': CENT.tolist(), 'arms': {}}
    targets = {
        'gauss0.70': lambda fc: np.exp(-2 * np.pi ** 2 * 0.70 ** 2 * FR ** 2),
        'perfect^0.5': lambda fc: mtf_diff(FR / fc) ** 0.5,
        'perfect^1': lambda fc: mtf_diff(FR / fc),
    }
    table = {}
    for tname, tf in targets.items():
        for model in ('null', 'engine', 'measured'):
            for lab in ARMS:
                fc_phys = fc56 * 5.657 / TRUE_N[lab]
                key = 'f56a' if lab == 'f56b' else lab
                fc_fit = MD['enginefit_' + lab]['fc'] if ('enginefit_' + lab) in MD else MD['enginefit_' + key]['fc']
                # every arm is restored to the SAME target: the one of f/8 (the comparison's reference)
                Tg = tf(fc56 * 5.657 / 8.0)
                if model == 'null':
                    G = np.ones_like(FR)
                elif model == 'engine':
                    H = mtf_diff(FR / fc_fit) * sinc2
                    G = np.minimum(Tg / np.maximum(H, 1e-6), 8.0) * taper(fc_fit)
                else:
                    H = q_radial(MD['transfer'][lab], fc_phys) * sinc2
                    G = np.minimum(Tg / np.maximum(H, 1e-6), 8.0) * taper(fc_phys)
                S, N = np.zeros(24), np.zeros(24)
                for c in CROPS:
                    _, _, a, b = crops[lab][c]
                    ar, br = apply(a, G), apply(b, G)
                    cr, au = rings(ar, br)
                    S += cr
                    N += au - cr
                    if png is not None and model != 'null' and c == 'pla2':
                        save(png / ('r1-%s-%s-%s-%s.png' % (c, lab, model, tname.replace('^', ''))), 0.5 * (ar + br), 0.5 * (a + b).mean())
                    if png is not None and model == 'null' and tname == 'gauss0.70' and c == 'pla2':
                        save(png / ('r1-%s-%s-unrestored.png' % (c, lab)), 0.5 * (a + b), 0.5 * (a + b).mean())
                table[(tname, model, lab)] = (S, N)
                res['arms']['%s|%s|%s' % (tname, model, lab)] = dict(signal=S.tolist(), noise=N.tolist())
    for tname in targets:
        for model in ('null', 'engine', 'measured'):
            print('--- target %s, model %s: restored signal power against f/8 (same crops), then noise power against f/8' % (tname, model))
            print('   f     ' + '  '.join('%-14s' % l for l in ARMS if l != 'f8'))
            S8, N8 = table[(tname, model, 'f8')]
            for r in range(24):
                if not 0.06 < CENT[r] < 0.42:
                    continue
                row = '  %.2f  ' % CENT[r]
                for lab in ARMS:
                    if lab == 'f8':
                        continue
                    S, N = table[(tname, model, lab)]
                    row += '%5.2f  %6.2f   ' % (S[r] / S8[r] if S8[r] > 0 else np.nan, N[r] / N8[r] if N8[r] > 0 else np.nan)
                print(row)
    json.dump(res, open(out, 'w'))


def save(path, img, mean):
    from PIL import Image
    c = img[56:456, 56:456]
    v = np.clip(c / (4.0 * mean), 0, 1) ** (1 / 2.2)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((v * 255 + 0.5).astype(np.uint8)).save(path)


if __name__ == '__main__':
    main()
