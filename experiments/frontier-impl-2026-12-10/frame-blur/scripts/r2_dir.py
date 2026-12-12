"""Lane frame-blur, round 2: the smear's exact direction and length, from pairs of RAWs (smeared, sharp reference).

  python r2_dir.py <codec exe> <pairs.json> <out.jsonl>

Each pair: a smeared frame and a sharp frame of the same scene at the same focus (its group's sharpest member, or a
still frame of the same series). Both restored by the archive tool into scratch, read by the reviewer's
`green_plane` (one green lattice, half resolution). Witness tiles: the 16 of the reviewer's 256 px grid where the
reference has the most power in 0.05-0.35 cycles per lattice pixel and neither frame has a clipped site. Per tile the
Hann-windowed power over the tile's mean squared; R(f) = the smeared frame's summed over tiles over the reference's.

Fit, over 0.04 < |f| < 0.30 cycles per lattice pixel (where the scene dominates the noise), weighted by the
reference's power: R(f) = g * K(L (f . u))^2 with u = (cos t, sin t), K the transfer of a uniform motion (sinc) or of
a sine vibration (Bessel J0), by grid search: t from 0 to 180 degrees in 2 degree steps and L from 0 to 8 lattice pixels
in 0.1 steps, then 0.1 degree and 0.02 px steps around the best; g by least squares. Angle 90 = along the sensor's y (rows), 0 = along x. L is reported in
photosites (2 x lattice pixels). The angle's spread is read from the fit's curvature (the angles within 1 % of the
best residual).
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
from scipy.special import j0

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'reviews' / 'restore-gear'))
import frames  # noqa: E402

TMP = pathlib.Path('C:/strehl-scratch/impl/frame-blur/tmp')
T = 256
f1 = np.fft.fftfreq(T)
FX, FY = np.meshgrid(f1, f1)
FR = np.hypot(FX, FY)
H = np.outer(np.hanning(T), np.hanning(T))
FIT = (FR > 0.04) & (FR < 0.30)
SEL = (FR >= 0.05) & (FR < 0.35)


def plane(codec, path):
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(out.stderr[-300:])
        arw = next(pathlib.Path(td).glob('*.ARW'))
        import rawpy
        with rawpy.imread(str(arw)) as r:
            white = float(r.white_level)
            black = float(np.mean(r.black_level_per_channel))
        g = frames.green_plane(arw)
        arw.unlink()
    return g, 0.98 * (white - black)


def spectra(g, top):
    h, w = g.shape
    out = []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            t = g[y:y + T, x:x + T]
            m = max(float(t.mean()), 1.0)
            p = np.abs(np.fft.fft2((t - t.mean()) * H)) ** 2 / m ** 2
            out.append((p, bool((t >= top).any())))
    return out


def grid(fx, fy, r, w, kind, ang, Ls):
    res = np.full((len(ang), len(Ls)), np.inf)
    for i, a in enumerate(np.radians(ang)):
        proj = fx * np.cos(a) + fy * np.sin(a)
        for j, L in enumerate(Ls):
            k = np.sinc(L * proj) ** 2 if kind == 'box' else j0(np.pi * L * proj) ** 2
            g = float((w * k * r).sum() / max((w * k * k).sum(), 1e-30))
            res[i, j] = float((w * (r - g * k) ** 2).sum())
    return res


def fit(R, W):
    """Coarse grid (2 degrees, 0.1 lattice px), then fine around the best (0.1 degree, 0.02 px)."""
    fx, fy, r, w = FX[FIT], FY[FIT], R[FIT], W[FIT]
    best = {}
    for kind in ('box', 'sine'):
        ang = np.arange(0, 180, 2.0)
        Ls = np.arange(0, 8.0001, 0.1)
        res = grid(fx, fy, r, w, kind, ang, Ls)
        i, j = np.unravel_index(np.argmin(res), res.shape)
        none = float(res[:, 0].min())
        ang2 = np.arange(ang[i] - 3, ang[i] + 3.0001, 0.1)
        Ls2 = np.arange(max(0.0, Ls[j] - 0.3), Ls[j] + 0.3001, 0.02)
        res2 = grid(fx, fy, r, w, kind, ang2, Ls2)
        i2, j2 = np.unravel_index(np.argmin(res2), res2.shape)
        near = ang2[res2.min(1) <= res2[i2, j2] * 1.01]
        best[kind] = dict(angle=float(ang2[i2] % 180), length_px=float(2 * Ls2[j2]), resid=float(res2[i2, j2]),
                          angle_range=[float(near.min()), float(near.max())], resid_no_smear=none)
    return best


def main():
    codec, pairs, outp = sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text()), sys.argv[3]
    TMP.mkdir(parents=True, exist_ok=True)
    with open(outp, 'w') as out:
        for pr in pairs:
            gs, top = plane(codec, pr['smeared'])
            gr, _ = plane(codec, pr['ref'])
            ss, sr = spectra(gs, top), spectra(gr, top)
            strength = np.array([p[SEL].sum() for p, _ in sr])
            ok = np.array([not (a[1] or b[1]) for a, b in zip(ss, sr)])
            idx = np.where(ok)[0]
            idx = idx[np.argsort(-strength[idx])][:16]
            Ps = sum(ss[i][0] for i in idx)
            Pr = sum(sr[i][0] for i in idx)
            R = Ps / np.maximum(Pr, 1e-30)
            b = fit(R, Pr)
            row = dict(label=pr['label'], smeared=pr['smeared'], ref=pr['ref'], tiles=len(idx), **{
                k + '_' + kk: v for k, d in b.items() for kk, v in d.items()})
            out.write(json.dumps(row) + '\n')
            out.flush()
            print('%-40s box: angle %.2f [%.2f, %.2f] length %.2f px | sine: angle %.2f length %.2f px' % (
                pr['label'], b['box']['angle'], *b['box']['angle_range'], b['box']['length_px'], b['sine']['angle'],
                b['sine']['length_px']), flush=True)


if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    os.environ.setdefault('OMP_NUM_THREADS', '4')
    main()
