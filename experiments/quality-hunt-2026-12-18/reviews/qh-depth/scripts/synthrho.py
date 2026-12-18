"""Does the views' measured parallax follow the lens's true disc growth, or the shear the method
applies? An exact-model stack made with a TRUE rho (0.40 or 0.62), views synthesised with the APPLIED
rho 0.51 (as if the disc fit were wrong by 20 %), one kernel at zc 11.4, u +-0.7; the lane's estimator.

usage: python synthrho.py <out.txt>
"""
import sys
import numpy as np
sys.path.insert(0, r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\reviews\qh-depth\scripts")
sys.path.insert(0, r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\scripts")
import synthtest as st
from lfview import synth, disc_spec
from lftest import blockshift

n, K, k0 = 640, 64, 32.0
T = st.texture(n)
strip = 20
zs = np.arange(0, n, strip) * 31.0 / n
fy = np.fft.fftfreq(n)[:, None]; fx = np.fft.fftfreq(n)[None, :]
g0 = np.exp(-2 * (np.pi * 0.5) ** 2 * (fx * fx + fy * fy))
layers = []
for j in range(len(zs)):
    m = np.zeros((n, n), np.float32); m[j * strip:(j + 1) * strip] = 1
    layers.append(np.fft.fft2(T * m))
dep = np.repeat(zs, strip)[:, None] * np.ones((1, n)); con = np.full((n, n), 100.0)
lines = []
for rho_true in (0.40, 0.62):
    cube = np.zeros((K, n, n, 1), np.float32)
    for k in range(K):
        acc = np.zeros((n, n), complex)
        for L, z in zip(layers, zs):
            acc += L * disc_spec(rho_true * abs(k - z), fy, fx)
        cube[k, :, :, 0] = np.real(np.fft.ifft2(acc * g0))
    for rho_app in (0.51, rho_true):
        Lv = synth(cube, rho_app, k0, (-0.7, 0), 1e-3, 11.4)[0][..., 0]
        Rv = synth(cube, rho_app, k0, (0.7, 0), 1e-3, 11.4)[0][..., 0]
        r = blockshift(Lv, Rv, dep, con)
        A = np.stack([r[:, 0] - k0, np.ones(len(r))], 1)
        sl = abs(np.linalg.lstsq(A, r[:, 1], rcond=None)[0][0])
        lines.append(f"true rho {rho_true}, applied rho {rho_app}: slope {sl:.3f}; 2 u rho_true = {1.4 * rho_true:.3f}, "
                     f"2 u rho_applied = {1.4 * rho_app:.3f}")
        print(lines[-1], flush=True)
open(sys.argv[1], "w").write("\n".join(lines) + "\n")
