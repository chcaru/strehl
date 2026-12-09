"""Review of the audit's gather-kernel figure (row 5): 2-D, power-weighted, signal-weighted.

  python kernel2d.py [capture/results/<subject>.json ...]

The merge lane's kernel-mtf.py / derived.py average the 1-D response |h_phi(f)| over phi and over f
uniform in a band, for a pattern along one axis. Here, per band of the shared unit (radial cy/px, axis
bins excluded as in bands.py):
  * 2-D separable response with independent phases in x and y: |h_px(fx)| |h_py(fy)|;
  * averaged over the band's FFT bins of a 256 tile (so uniform over area, as a tile's power is), as
    RMS over phases (the power a tile keeps) and as mean amplitude;
  * optionally weighted by a measured signal spectrum (the capture lane's fine-band profile of
    cross power, 0.02 cy/px rings), so the figure is the share of the *detail actually present* kept.
Kernels as in strehl-core align.rs: Catmull-Rom a = -0.5; Lanczos-2/3 normalised to unit sum.
"""
import json
import sys

import numpy as np

T = 256
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}


def catmull(phi):
    t = np.array([-1, 0, 1, 2], float)
    d = np.abs(t - phi)
    w = np.where(d < 1, 1.5 * d ** 3 - 2.5 * d ** 2 + 1,
                 np.where(d < 2, -0.5 * d ** 3 + 2.5 * d ** 2 - 4 * d + 2, 0))
    return t, w


def lanczos(a):
    def k(phi):
        t = np.arange(-a + 1, a + 1, dtype=float)
        x = t - phi
        w = np.sinc(x) * np.sinc(x / a)
        return t, w / w.sum()
    return k


def resp1(kern, f, phis):
    """|h_phi(f)| for every phase (rows) and frequency (cols)."""
    out = np.zeros((len(phis), len(f)))
    for i, p in enumerate(phis):
        t, w = kern(p)
        out[i] = np.abs((w[None, :] * np.exp(-2j * np.pi * f[:, None] * (t[None, :] - p))).sum(1))
    return out


phis = (np.arange(64) + 0.5) / 64
f1 = np.fft.fftfreq(T)
fy, fx = f1[:, None], f1[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / T) | (np.abs(fx) < 1.5 / T)

# optional measured signal spectrum (cross power per 0.02 ring), median over the subject's tiles
prof = None
edges = np.round(np.arange(0.02, 0.5001, 0.02), 4)
if len(sys.argv) > 1:
    profs = []
    for p in sys.argv[1:]:
        d = json.load(open(p))
        profs.append((p, d))
results = {}
for name, kern in [('catmull-rom', catmull), ('lanczos2', lanczos(2)), ('lanczos3', lanczos(3))]:
    H = resp1(kern, np.abs(f1), phis)            # (phase, |f| bins along one axis)
    idx = np.arange(T)
    # E over independent phases of |hx|^2 |hy|^2 = E|hx|^2 E|hy|^2 ; amplitude E|hx| E|hy|
    p2 = (H ** 2).mean(0)
    p1 = H.mean(0)
    P2 = p2[:, None] * p2[None, :]
    P1 = p1[:, None] * p1[None, :]
    row = {}
    for b, (lo, hi) in BANDS.items():
        m = (fr >= lo) & (fr < hi) & ~axis
        row[b] = dict(rms_amp=float(np.sqrt(P2[m].mean())), mean_amp=float(P1[m].mean()))
        # 1-D x-only band mean, the audit's figure, for reference
        f = np.linspace(lo, hi, 201)
        row[b]['audit_1d_mean'] = float(resp1(kern, f, phis).mean())
    # signal-weighted B3 with a falling spectrum: power ~ f^-2 times a diffraction-like cutoff fc
    for fc in (0.45, 0.6, 0.8):
        v = np.clip(fr / fc, 0, 1)
        mtf = 2 / np.pi * (np.arccos(v) - v * np.sqrt(1 - v * v))
        S = np.where(fr > 0, fr ** -2.0, 0) * mtf ** 2
        m = (fr >= 0.30) & (fr < 0.50) & ~axis
        row['B3_signal_fc%.2f' % fc] = float(np.sqrt((S[m] * P2[m]).sum() / max(S[m].sum(), 1e-30)))
    results[name] = row
for k, v in results.items():
    print(k)
    for b, r in v.items():
        print('   ', b, r if isinstance(r, float) else {kk: round(vv, 3) for kk, vv in r.items()})
json.dump(results, open(__import__('pathlib').Path(__file__).with_name('results') / 'kernel2d.json', 'w'), indent=1)
